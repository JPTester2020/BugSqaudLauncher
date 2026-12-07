"""Discover installed Epic Games titles and launch them through Epic's URI."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices

from bugsquad.backend.games.game_launcher import GameLaunchError


@dataclass(frozen=True, slots=True)
class EpicGame:
    app_name: str
    name: str
    install_directory: str
    executable_path: str


def _manifest_directories() -> list[Path]:
    program_data = Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData"))
    manifests = program_data / "Epic" / "EpicGamesLauncher" / "Data" / "Manifests"
    return [manifests] if manifests.is_dir() else []


def installed_epic_games() -> list[EpicGame]:
    """Read installed Epic games from the launcher's local JSON manifests."""
    games: dict[str, EpicGame] = {}
    for directory in _manifest_directories():
        for manifest in directory.glob("*.item"):
            try:
                data = json.loads(manifest.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            app_name = data.get("AppName")
            display_name = data.get("DisplayName")
            install_location = data.get("InstallLocation")
            if not all(
                isinstance(value, str) and value.strip()
                for value in (app_name, display_name, install_location)
            ):
                continue
            if str(data.get("bIsIncompleteInstall", "false")).lower() == "true":
                continue
            if data.get("MainGameAppName"):
                continue
            install_directory = Path(install_location).expanduser()
            if not install_directory.is_dir():
                continue
            launch_executable = data.get("LaunchExecutable", "")
            executable_path = (
                str((install_directory / launch_executable).resolve())
                if isinstance(launch_executable, str) and launch_executable
                else ""
            )
            games[app_name] = EpicGame(
                app_name=app_name,
                name=display_name,
                install_directory=str(install_directory.resolve()),
                executable_path=executable_path,
            )
    return sorted(games.values(), key=lambda game: game.name.casefold())


def launch_epic_game(install_directory: str) -> None:
    """Ask the Epic Games Launcher to launch a game by its installed path."""
    normalized_path = str(Path(install_directory).expanduser().resolve()).replace(
        "\\", "/"
    )
    encoded_path = quote(normalized_path, safe="")
    launch_url = QUrl(
        f"com.epicgames.launcher://apps/{encoded_path}?action=launch&silent=true"
    )
    if not QDesktopServices.openUrl(launch_url):
        raise GameLaunchError(
            "Epic Games Launcher could not open the game. Make sure it is installed and running."
        )
