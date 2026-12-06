from io import BytesIO
from pathlib import Path

import httpx
from PIL import Image

from bugsquad.backend.games import steam


def test_discovers_installed_games_across_steam_libraries(
    tmp_path: Path, monkeypatch
) -> None:
    root = tmp_path / "Steam"
    library = tmp_path / "External Library"
    app_directory = library / "steamapps" / "common" / "QA Game"
    app_directory.mkdir(parents=True)
    steamapps = root / "steamapps"
    steamapps.mkdir(parents=True)
    (steamapps / "libraryfolders.vdf").write_text(
        f'"libraryfolders" {{ "1" {{ "path" "{library}" }} }}',
        encoding="utf-8",
    )
    (library / "steamapps" / "appmanifest_12345.acf").write_text(
        '"AppState" { "appid" "12345" "name" "QA Game" "installdir" "QA Game" }',
        encoding="utf-8",
    )
    monkeypatch.setattr(steam, "_steam_roots", lambda: [root])

    assert steam.installed_steam_games() == [
        steam.SteamGame("12345", "QA Game", str(app_directory.resolve()))
    ]


def test_launch_uses_steam_applaunch_command(monkeypatch) -> None:
    commands: list[list[str]] = []

    class Process:
        pid = 9876

    def fake_popen(command, **_kwargs):
        commands.append(command)
        return Process()

    monkeypatch.setattr(steam.sys, "platform", "linux")
    monkeypatch.setattr(steam.subprocess, "Popen", fake_popen)

    process = steam.launch_steam_game("12345")

    assert process.pid == 9876
    assert commands == [["steam", "-applaunch", "12345"]]


def test_downloads_and_normalizes_steam_portrait_artwork(
    tmp_path: Path, monkeypatch
) -> None:
    image_buffer = BytesIO()
    Image.new("RGB", (300, 450), color="navy").save(image_buffer, format="JPEG")
    requested_urls: list[str] = []

    def fake_get(url: str, **_kwargs) -> httpx.Response:
        requested_urls.append(url)
        return httpx.Response(
            200,
            headers={"content-type": "image/jpeg"},
            content=image_buffer.getvalue(),
        )

    monkeypatch.setattr(steam, "_steam_roots", list)
    monkeypatch.setattr(steam.httpx, "get", fake_get)

    artwork_path = steam.download_steam_artwork("12345", tmp_path / "covers")

    assert artwork_path is not None
    with Image.open(artwork_path) as artwork:
        assert artwork.size == (600, 900)
    assert requested_urls[0].endswith("/12345/library_600x900.jpg")


def test_returns_none_when_steam_has_no_artwork(tmp_path: Path, monkeypatch) -> None:
    requested_urls: list[str] = []

    def fake_get(url: str, **_kwargs) -> httpx.Response:
        requested_urls.append(url)
        return httpx.Response(404)

    monkeypatch.setattr(steam, "_steam_roots", list)
    monkeypatch.setattr(steam.httpx, "get", fake_get)

    artwork_path = steam.download_steam_artwork("54321", tmp_path / "covers")

    assert artwork_path is None
    assert len(requested_urls) == 4
