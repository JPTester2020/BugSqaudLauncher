"""Discover installed Steam games and ask the Steam client to launch them."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

import httpx
from PIL import Image, ImageOps, UnidentifiedImageError

from bugsquad.backend.games.game_launcher import GameLaunchError


@dataclass(frozen=True, slots=True)
class SteamGame:
    app_id: str
    name: str
    install_directory: str


def _steam_roots() -> list[Path]:
    candidates: list[Path] = []
    if sys.platform == "win32":
        try:
            import winreg

            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam"
            ) as key:
                value, _ = winreg.QueryValueEx(key, "SteamPath")
                candidates.append(Path(value))
        except (ImportError, OSError):
            pass
    else:
        home = Path.home()
        candidates.extend(
            [home / ".steam" / "steam", home / ".local" / "share" / "Steam"]
        )
        steam_root = os.environ.get("STEAM_DIR")
        if steam_root:
            candidates.insert(0, Path(steam_root).expanduser())
    return list(
        dict.fromkeys(path.expanduser() for path in candidates if path.is_dir())
    )


def _library_paths(steam_root: Path) -> list[Path]:
    paths = [steam_root]
    library_file = steam_root / "steamapps" / "libraryfolders.vdf"
    if library_file.is_file():
        contents = library_file.read_text(encoding="utf-8", errors="replace")
        paths.extend(
            Path(value.replace("\\\\", "\\"))
            for value in re.findall(r'"path"\s+"([^"]+)"', contents)
        )
    return list(dict.fromkeys(path for path in paths if (path / "steamapps").is_dir()))


def installed_steam_games() -> list[SteamGame]:
    """Return installed games from all Steam libraries found on this computer."""
    games: dict[str, SteamGame] = {}
    for root in _steam_roots():
        for library in _library_paths(root):
            for manifest in (library / "steamapps").glob("appmanifest_*.acf"):
                contents = manifest.read_text(encoding="utf-8", errors="replace")
                app_id = re.search(r'"appid"\s+"(\d+)"', contents)
                name = re.search(r'"name"\s+"([^"]+)"', contents)
                install_dir = re.search(r'"installdir"\s+"([^"]+)"', contents)
                if not (app_id and name and install_dir):
                    continue
                game_dir = library / "steamapps" / "common" / install_dir.group(1)
                if game_dir.is_dir():
                    games[app_id.group(1)] = SteamGame(
                        app_id.group(1), name.group(1), str(game_dir.resolve())
                    )
    return sorted(games.values(), key=lambda game: game.name.casefold())


def _artwork_candidates(app_id: str) -> list[Path]:
    candidates: list[Path] = []
    for root in _steam_roots():
        library_cache = root / "appcache" / "librarycache"
        candidates.extend(
            [
                library_cache / f"{app_id}_library_600x900.jpg",
                library_cache / f"{app_id}_library_600x900_2x.jpg",
            ]
        )
        for user_data in (root / "userdata").glob("*"):
            grid = user_data / "config" / "grid"
            candidates.extend(
                [
                    grid / f"{app_id}p.jpg",
                    grid / f"{app_id}p.png",
                    grid / f"{app_id}_library_600x900.jpg",
                ]
            )
    return candidates


def _save_portrait(image_bytes: bytes, destination: Path) -> bool:
    try:
        with Image.open(BytesIO(image_bytes)) as image:
            if image.width * image.height > 40_000_000:
                return False
            portrait = ImageOps.fit(
                image.convert("RGB"), (600, 900), method=Image.Resampling.LANCZOS
            )
            temporary = destination.with_suffix(".tmp.jpg")
            portrait.save(temporary, format="JPEG", quality=90, optimize=True)
            temporary.replace(destination)
        return True
    except (OSError, UnidentifiedImageError, ValueError):
        return False


def download_steam_artwork(app_id: str, cache_directory: Path) -> str | None:
    """Cache Steam's portrait library artwork, preferring the local client cache."""
    if not app_id.isdecimal():
        return None
    destination = cache_directory / f"{app_id}.jpg"
    if destination.is_file():
        return str(destination)
    try:
        cache_directory.mkdir(parents=True, exist_ok=True)
    except OSError:
        return None

    for candidate in _artwork_candidates(app_id):
        try:
            if candidate.is_file() and _save_portrait(
                candidate.read_bytes(), destination
            ):
                return str(destination)
        except OSError:
            continue

    urls = (
        f"https://cdn.akamai.steamstatic.com/steam/apps/{app_id}/library_600x900.jpg",
        f"https://cdn.akamai.steamstatic.com/steam/apps/{app_id}/library_600x900_2x.jpg",
        f"https://cdn.akamai.steamstatic.com/steam/apps/{app_id}/header.jpg",
        f"https://cdn.cloudflare.steamstatic.com/steam/apps/{app_id}/library_600x900.jpg",
    )
    for url in urls:
        try:
            response = httpx.get(url, timeout=2.5, follow_redirects=True)
            if (
                response.status_code == 200
                and len(response.content) <= 15_000_000
                and response.headers.get("content-type", "").startswith("image/")
                and _save_portrait(response.content, destination)
            ):
                return str(destination)
        except (httpx.HTTPError, OSError):
            continue
    return None


def launch_steam_game(app_id: str) -> subprocess.Popen[bytes]:
    """Send an App ID to the installed Steam client using its native CLI."""
    if not app_id.isdecimal():
        raise ValueError("Steam App ID must contain digits only")
    if sys.platform == "win32":
        roots = _steam_roots()
        steam_executable = next(
            (root / "steam.exe" for root in roots if (root / "steam.exe").is_file()),
            None,
        )
        if steam_executable is None:
            raise FileNotFoundError("Could not find the Steam client")
        command = [str(steam_executable), "-applaunch", app_id]
    else:
        command = ["steam", "-applaunch", app_id]
    try:
        return subprocess.Popen(
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
        )
    except OSError as error:
        raise GameLaunchError(
            f"Could not ask Steam to launch the game: {error}"
        ) from error
