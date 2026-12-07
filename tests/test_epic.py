import json
import os
from pathlib import Path

from PySide6.QtCore import QUrl

from bugsquad.backend.games import epic


def test_discovers_only_installed_epic_game_manifests(
    tmp_path: Path, monkeypatch
) -> None:
    manifests = tmp_path / "Manifests"
    manifests.mkdir()
    game_directory = tmp_path / "Epic Game"
    game_directory.mkdir()
    (manifests / "installed.item").write_text(
        json.dumps(
            {
                "AppName": "EpicGameApp",
                "DisplayName": "Epic Game",
                "InstallLocation": str(game_directory),
                "LaunchExecutable": "Binaries/Game.exe",
            }
        ),
        encoding="utf-8",
    )
    (manifests / "incomplete.item").write_text(
        json.dumps(
            {
                "AppName": "IncompleteApp",
                "DisplayName": "Incomplete Game",
                "InstallLocation": str(game_directory),
                "bIsIncompleteInstall": True,
            }
        ),
        encoding="utf-8",
    )
    (manifests / "not-installed.item").write_text(
        json.dumps(
            {
                "AppName": "MissingApp",
                "DisplayName": "Missing Game",
                "InstallLocation": str(tmp_path / "Missing Game"),
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(epic, "_manifest_directories", lambda: [manifests])

    games = epic.installed_epic_games()

    assert games == [
        epic.EpicGame(
            app_name="EpicGameApp",
            name="Epic Game",
            install_directory=str(game_directory.resolve()),
            executable_path=str((game_directory / "Binaries" / "Game.exe").resolve()),
        )
    ]


def test_launch_uses_epic_games_launcher_protocol(tmp_path: Path, monkeypatch) -> None:
    opened_urls: list[str] = []
    monkeypatch.setattr(
        epic.QDesktopServices,
        "openUrl",
        lambda url: (
            opened_urls.append(
                url.toString(QUrl.ComponentFormattingOption.FullyEncoded)
            )
            or True
        ),
    )
    game_directory = tmp_path / "Epic Game"

    epic.launch_epic_game(str(game_directory))

    assert opened_urls == [
        f"com.epicgames.launcher://apps/{epic.quote(str(game_directory.resolve()).replace(os.sep, '/'), safe='')}?action=launch&silent=true"
    ]
