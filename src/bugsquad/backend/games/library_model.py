"""Qt list model that connects the game repository and runner to QML."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from PySide6.QtCore import (
    Property,
    QAbstractListModel,
    QByteArray,
    QModelIndex,
    QObject,
    QPersistentModelIndex,
    QRunnable,
    Qt,
    QThreadPool,
    QUrl,
    Signal,
    Slot,
)

from bugsquad.backend.games.epic import installed_epic_games
from bugsquad.backend.games.game_manager import GameManager
from bugsquad.backend.games.models import Game, RunningGame
from bugsquad.backend.games.steam import (
    download_steam_artwork,
    installed_steam_games,
)
from bugsquad.database.game_repository import GameRepository

_INVALID_INDEX = QModelIndex()


class _ArtworkFetchSignals(QObject):
    completed = Signal(str, str)


class _ArtworkFetchWorker(QRunnable):
    def __init__(self, game_id: str, app_id: str, cache_directory: Path) -> None:
        super().__init__()
        self.game_id = game_id
        self.app_id = app_id
        self.cache_directory = cache_directory
        self.signals = _ArtworkFetchSignals()

    def run(self) -> None:
        artwork_path = download_steam_artwork(self.app_id, self.cache_directory) or ""
        self.signals.completed.emit(self.game_id, artwork_path)


class GameLibraryModel(QAbstractListModel):
    """Searchable game list and QML actions for registration and launching."""

    library_changed = Signal()
    recent_game_changed = Signal()
    error_occurred = Signal(str)

    GameIdRole = int(Qt.ItemDataRole.UserRole) + 1
    NameRole = GameIdRole + 1
    ExecutablePathRole = GameIdRole + 2
    InstallDirectoryRole = GameIdRole + 3
    ArtworkPathRole = GameIdRole + 4
    CategoryRole = GameIdRole + 5
    FavoriteRole = GameIdRole + 6
    ExistsRole = GameIdRole + 7
    RunningRole = GameIdRole + 8
    ProcessIdRole = GameIdRole + 9
    ProcessNameRole = GameIdRole + 10
    CpuPercentRole = GameIdRole + 11
    MemoryBytesRole = GameIdRole + 12
    TotalPlaytimeRole = GameIdRole + 13
    ProfilesRole = GameIdRole + 14
    SteamAppIdRole = GameIdRole + 15
    EpicAppNameRole = GameIdRole + 16
    PlatformRole = GameIdRole + 17

    def __init__(
        self,
        repository: GameRepository,
        manager: GameManager,
        parent: Any = None,
    ) -> None:
        super().__init__(parent)
        self._repository = repository
        self._manager = manager
        self._search = ""
        self._category = ""
        self._games: list[Game] = []
        self._profiles: dict[str, list[dict[str, str]]] = {}
        self._processes: dict[str, RunningGame] = {}
        self._artwork_attempted: set[str] = set()
        self._artwork_workers: dict[str, _ArtworkFetchWorker] = {}
        self._manager.process_updated.connect(self._process_updated)
        self._manager.game_launched.connect(self._session_changed)
        self._manager.session_finished.connect(self._session_finished)
        self._manager.launch_failed.connect(self._launch_failed)
        self.refresh()

    def roleNames(self) -> dict[int, QByteArray]:
        return {
            self.GameIdRole: QByteArray(b"gameId"),
            self.NameRole: QByteArray(b"name"),
            self.ExecutablePathRole: QByteArray(b"executablePath"),
            self.InstallDirectoryRole: QByteArray(b"installDirectory"),
            self.ArtworkPathRole: QByteArray(b"artworkPath"),
            self.CategoryRole: QByteArray(b"category"),
            self.FavoriteRole: QByteArray(b"favorite"),
            self.ExistsRole: QByteArray(b"executableExists"),
            self.RunningRole: QByteArray(b"running"),
            self.ProcessIdRole: QByteArray(b"processId"),
            self.ProcessNameRole: QByteArray(b"processName"),
            self.CpuPercentRole: QByteArray(b"cpuPercent"),
            self.MemoryBytesRole: QByteArray(b"memoryBytes"),
            self.TotalPlaytimeRole: QByteArray(b"totalPlaytime"),
            self.ProfilesRole: QByteArray(b"profiles"),
            self.SteamAppIdRole: QByteArray(b"steamAppId"),
            self.EpicAppNameRole: QByteArray(b"epicAppName"),
            self.PlatformRole: QByteArray(b"platform"),
        }

    def rowCount(
        self, parent: QModelIndex | QPersistentModelIndex = _INVALID_INDEX
    ) -> int:
        return 0 if parent.isValid() else len(self._games)

    def data(
        self,
        index: QModelIndex | QPersistentModelIndex,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> Any:
        if not index.isValid() or not 0 <= index.row() < len(self._games):
            return None
        game = self._games[index.row()]
        running = self._processes.get(game.id)
        process = running.processes[0] if running and running.processes else None
        values: dict[int, Any] = {
            self.GameIdRole: game.id,
            self.NameRole: game.name,
            self.ExecutablePathRole: game.executable_path,
            self.InstallDirectoryRole: game.install_directory or "",
            self.ArtworkPathRole: game.artwork_path or "",
            self.CategoryRole: game.category or "Uncategorized",
            self.FavoriteRole: game.favorite,
            self.ExistsRole: bool(game.steam_app_id or game.epic_app_name)
            or Path(game.executable_path).is_file(),
            self.RunningRole: self._manager.process_manager.has_game(game.id),
            self.ProcessIdRole: process.process_id if process else 0,
            self.ProcessNameRole: process.process_name if process else "",
            self.CpuPercentRole: process.cpu_percent if process else None,
            self.MemoryBytesRole: process.memory_bytes if process else None,
            self.TotalPlaytimeRole: game.total_playtime,
            self.ProfilesRole: self._profiles.get(game.id, []),
            self.SteamAppIdRole: game.steam_app_id or "",
            self.EpicAppNameRole: game.epic_app_name or "",
            self.PlatformRole: "Steam"
            if game.steam_app_id
            else "Epic Games"
            if game.epic_app_name
            else "",
        }
        if role == Qt.ItemDataRole.DisplayRole:
            return game.name
        return values.get(role)

    @Property(int, notify=library_changed)
    def count(self) -> int:
        return len(self._games)

    @Property(int, notify=library_changed)
    def total_count(self) -> int:
        return len(self._repository.list_games())

    @Property(dict, notify=recent_game_changed)
    def recent_game(self) -> dict[str, Any]:
        """Return the most recently played game, with a newest-game fallback."""
        game = self._repository.most_recent_game()
        if game is None:
            return {}
        return {
            "gameId": game.id,
            "name": game.name,
            "artworkPath": game.artwork_path or "",
            "category": game.category or "Uncategorized",
            "lastPlayed": game.last_played or "",
            "hasBeenPlayed": game.last_played is not None,
            "totalPlaytime": game.total_playtime,
            "executableExists": bool(game.steam_app_id)
            or Path(game.executable_path).is_file(),
            "running": self._manager.process_manager.has_game(game.id),
        }

    @Property(list, notify=library_changed)
    def categories(self) -> list[str]:
        return ["All categories", *self._repository.list_categories()]

    @Slot(str)
    def set_search(self, search: str) -> None:
        if self._search != search:
            self._search = search
            self.refresh()

    @Slot(str)
    def set_category(self, category: str) -> None:
        normalized = "" if category == "All categories" else category
        if self._category != normalized:
            self._category = normalized
            self.refresh()

    @Slot(str, result=str)
    def local_path(self, url: str) -> str:
        """Convert a Qt file URL from QML's FileDialog to a filesystem path."""
        parsed_url = QUrl(url)
        return parsed_url.toLocalFile() if parsed_url.isLocalFile() else url

    @Slot()
    def refresh(self) -> None:
        try:
            games = self._repository.list_games(
                search=self._search, category=self._category or None
            )
            self.beginResetModel()
            self._games = games
            self._profiles = {
                game.id: [
                    {"id": profile.id, "name": profile.name}
                    for profile in self._repository.list_profiles(game.id)
                ]
                for game in games
            }
            self.endResetModel()
            self.library_changed.emit()
            self.recent_game_changed.emit()
            self._queue_missing_steam_artwork(games)
        except (sqlite3.Error, OSError, ValueError, TypeError) as error:
            self.error_occurred.emit(f"Could not load the game library: {error}")

    @Slot(str, str, str, str, result=str)
    def add_game(
        self, name: str, executable_path: str, category: str, artwork_path: str
    ) -> str:
        try:
            executable = Path(executable_path).expanduser()
            if not executable.is_file():
                raise ValueError("Select an existing executable file")
            artwork = artwork_path or None
            install_directory = str(executable.parent)
            game = self._repository.add_game(
                name=name,
                executable_path=str(executable.resolve()),
                install_directory=install_directory,
                artwork_path=artwork,
                category=category or None,
            )
            self.refresh()
            return game.id
        except (sqlite3.Error, OSError, ValueError) as error:
            self.error_occurred.emit(str(error))
            return ""

    @Slot(result=list)
    def steam_games(self) -> list[dict[str, str]]:
        """List installed Steam games that are not already in the launcher."""
        existing = {
            game.steam_app_id
            for game in self._repository.list_games()
            if game.steam_app_id
        }
        try:
            return [
                {
                    "appId": game.app_id,
                    "name": game.name,
                    "installDirectory": game.install_directory,
                }
                for game in installed_steam_games()
                if game.app_id not in existing
            ]
        except OSError as error:
            self.error_occurred.emit(f"Could not scan Steam libraries: {error}")
            return []

    @Slot(result=list)
    def epic_games(self) -> list[dict[str, str]]:
        """List installed Epic games not already registered in the library."""
        existing = {
            game.epic_app_name
            for game in self._repository.list_games()
            if game.epic_app_name
        }
        try:
            return [
                {
                    "appName": game.app_name,
                    "name": game.name,
                    "installDirectory": game.install_directory,
                }
                for game in installed_epic_games()
                if game.app_name not in existing
            ]
        except OSError as error:
            self.error_occurred.emit(f"Could not scan Epic Games manifests: {error}")
            return []

    def _queue_missing_steam_artwork(self, games: list[Game]) -> None:
        cache_directory = self._repository.database.path.parent / "steam-artwork"
        for game in games:
            if (
                not game.steam_app_id
                or game.artwork_path
                or game.id in self._artwork_attempted
            ):
                continue
            self._artwork_attempted.add(game.id)
            worker = _ArtworkFetchWorker(game.id, game.steam_app_id, cache_directory)
            worker.signals.completed.connect(self._steam_artwork_finished)
            self._artwork_workers[game.id] = worker
            QThreadPool.globalInstance().start(worker)

    @Slot(str, str)
    def _steam_artwork_finished(self, game_id: str, artwork_path: str) -> None:
        self._artwork_workers.pop(game_id, None)
        if not artwork_path:
            return
        try:
            if self._repository.update_game(game_id, artwork_path=artwork_path):
                self.refresh()
        except (sqlite3.Error, OSError, ValueError) as error:
            self.error_occurred.emit(f"Could not save Steam artwork: {error}")

    @Slot(str, result=str)
    def add_steam_game(self, app_id: str) -> str:
        """Import an installed Steam game into the launcher library."""
        try:
            selected = next(
                (game for game in installed_steam_games() if game.app_id == app_id),
                None,
            )
            if selected is None:
                raise ValueError("That installed Steam game could not be found")
            game = self._repository.add_game(
                name=selected.name,
                executable_path="",
                install_directory=selected.install_directory,
                category="Steam",
                steam_app_id=selected.app_id,
            )
            self.refresh()
            return game.id
        except (sqlite3.Error, OSError, ValueError) as error:
            self.error_occurred.emit(str(error))
            return ""

    @Slot(str, result=str)
    def add_epic_game(self, app_name: str) -> str:
        """Import an installed Epic game into the launcher library."""
        try:
            selected = next(
                (game for game in installed_epic_games() if game.app_name == app_name),
                None,
            )
            if selected is None:
                raise ValueError("That installed Epic game could not be found")
            game = self._repository.add_game(
                name=selected.name,
                executable_path=selected.executable_path,
                install_directory=selected.install_directory,
                category="Epic Games",
                epic_app_name=selected.app_name,
            )
            self.refresh()
            return game.id
        except (sqlite3.Error, OSError, ValueError) as error:
            self.error_occurred.emit(str(error))
            return ""

    @Slot(str, str, str, str, str)
    def update_game(
        self,
        game_id: str,
        name: str,
        executable_path: str,
        category: str,
        artwork_path: str,
    ) -> None:
        try:
            updates: dict[str, Any] = {
                "name": name,
                "category": category or None,
                "artwork_path": artwork_path or None,
                "clear_category": not category,
                "clear_artwork": not artwork_path,
            }
            if executable_path:
                path = Path(executable_path).expanduser()
                if not path.is_file():
                    raise ValueError("Select an existing executable file")
                updates["executable_path"] = str(path.resolve())
                updates["install_directory"] = str(path.resolve().parent)
            if self._repository.update_game(game_id, **updates) is None:
                raise ValueError("That game is no longer in the library")
            self.refresh()
        except (sqlite3.Error, OSError, ValueError) as error:
            self.error_occurred.emit(str(error))

    @Slot(str)
    def remove_game(self, game_id: str) -> None:
        try:
            if self._manager.process_manager.has_game(game_id):
                raise ValueError("Stop the running game before removing it")
            if not self._repository.remove_game(game_id):
                raise ValueError("That game is no longer in the library")
            self.refresh()
        except (sqlite3.Error, OSError, ValueError) as error:
            self.error_occurred.emit(str(error))

    @Slot(str)
    def toggle_favorite(self, game_id: str) -> None:
        try:
            game = self._repository.get_game(game_id)
            if game is None:
                raise ValueError("That game is no longer in the library")
            self._repository.update_game(game_id, favorite=not game.favorite)
            self.refresh()
        except (sqlite3.Error, ValueError) as error:
            self.error_occurred.emit(str(error))

    @Slot(str, str)
    def launch_game(self, game_id: str, profile_id: str = "") -> None:
        session_id = self._manager.launch_game_safely(game_id, profile_id or None)
        if session_id:
            self._mark_game_changed(game_id)

    @Slot(str, str, str, str, str)
    def create_profile(
        self,
        game_id: str,
        name: str,
        arguments_text: str,
        working_directory: str,
        environment_text: str,
    ) -> None:
        try:
            arguments = tuple(line for line in arguments_text.splitlines() if line)
            environment: dict[str, str] = {}
            for line in environment_text.splitlines():
                if not line:
                    continue
                key, separator, value = line.partition("=")
                if not separator or not key:
                    raise ValueError(
                        "Environment overrides must use KEY=VALUE, one per line"
                    )
                environment[key] = value
            self._repository.add_profile(
                game_id,
                name,
                arguments=arguments,
                working_directory=working_directory or None,
                environment_variables=environment,
            )
            self.refresh()
        except (sqlite3.Error, OSError, ValueError) as error:
            self.error_occurred.emit(str(error))

    @Slot(object)
    def _process_updated(self, running: RunningGame) -> None:
        self._processes[running.game_id] = running
        self._mark_game_changed(running.game_id)

    @Slot(object)
    def _session_changed(self, _session: object) -> None:
        self._mark_game_changed(getattr(_session, "game_id", ""))
        self.recent_game_changed.emit()

    @Slot(object)
    def _session_finished(self, session: object) -> None:
        game_id = getattr(session, "game_id", "")
        self._processes.pop(game_id, None)
        self._mark_game_changed(game_id)
        self.recent_game_changed.emit()

    @Slot(str, str)
    def _launch_failed(self, _game_id: str, message: str) -> None:
        self.error_occurred.emit(message)

    def _mark_game_changed(self, game_id: str) -> None:
        for row, game in enumerate(self._games):
            if game.id == game_id:
                index = self.index(row, 0)
                self.dataChanged.emit(index, index)
                break
