import time
from pathlib import Path

from PySide6.QtCore import QCoreApplication, QUrl

from bugsquad.backend.games import library_model as library_model_module
from bugsquad.backend.games.epic import EpicGame
from bugsquad.backend.games.game_manager import GameManager
from bugsquad.backend.games.library_model import GameLibraryModel
from bugsquad.database.game_repository import GameRepository


def test_library_model_registration_search_and_favorites(tmp_path: Path) -> None:
    app = QCoreApplication.instance() or QCoreApplication([])
    executable = tmp_path / "game.exe"
    executable.write_text("harmless test file", encoding="utf-8")
    repository = GameRepository(tmp_path / "library.sqlite3")
    manager = GameManager(repository)
    model = GameLibraryModel(repository, manager)
    errors: list[str] = []
    model.error_occurred.connect(errors.append)
    try:
        game_id = model.add_game("Model Game", str(executable), "QA", "")
        assert game_id
        assert model.rowCount() == 1
        index = model.index(0, 0)
        assert model.data(index, model.GameIdRole) == game_id
        assert model.data(index, model.NameRole) == "Model Game"
        assert model.data(index, model.ExistsRole) is True
        assert (
            Path(model.local_path(QUrl.fromLocalFile(str(executable)).toString()))
            == executable
        )

        model.set_search("no match")
        assert model.rowCount() == 0
        model.set_search("model")
        model.set_category("QA")
        assert model.rowCount() == 1
        model.toggle_favorite(game_id)
        assert model.data(model.index(0, 0), model.FavoriteRole) is True
        assert errors == []
    finally:
        manager.close()
        app.processEvents()


def test_missing_steam_artwork_is_fetched_in_background(
    tmp_path: Path, monkeypatch
) -> None:
    app = QCoreApplication.instance() or QCoreApplication([])
    repository = GameRepository(tmp_path / "library.sqlite3")
    game = repository.add_game("Steam Game", "", str(tmp_path), steam_app_id="12345")
    cover_path = tmp_path / "steam-artwork" / "12345.jpg"
    monkeypatch.setattr(
        library_model_module,
        "download_steam_artwork",
        lambda _app_id, _cache: str(cover_path),
    )
    manager = GameManager(repository)
    model = GameLibraryModel(repository, manager)
    try:
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            app.processEvents()
            stored_game = repository.get_game(game.id)
            if stored_game is not None and stored_game.artwork_path:
                break
            time.sleep(0.01)

        stored_game = repository.get_game(game.id)
        assert stored_game is not None
        assert stored_game.artwork_path == str(cover_path)
        assert model.data(model.index(0, 0), model.ArtworkPathRole) == str(cover_path)
    finally:
        manager.close()


def test_library_model_imports_installed_epic_game(tmp_path: Path, monkeypatch) -> None:
    app = QCoreApplication.instance() or QCoreApplication([])
    repository = GameRepository(tmp_path / "library.sqlite3")
    install_directory = tmp_path / "Epic Game"
    install_directory.mkdir()
    executable = install_directory / "Game.exe"
    monkeypatch.setattr(
        library_model_module,
        "installed_epic_games",
        lambda: [
            EpicGame(
                "EpicGameApp",
                "Epic Game",
                str(install_directory),
                str(executable),
            )
        ],
    )
    manager = GameManager(repository)
    model = GameLibraryModel(repository, manager)
    try:
        game_id = model.add_epic_game("EpicGameApp")

        game = repository.get_game(game_id)
        assert game is not None
        assert game.name == "Epic Game"
        assert game.epic_app_name == "EpicGameApp"
        assert game.install_directory == str(install_directory)
        assert model.data(model.index(0, 0), model.PlatformRole) == "Epic Games"
    finally:
        manager.close()
        app.processEvents()
