"""Download and hand off Windows self-updates from GitHub Releases."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import httpx
from PySide6.QtCore import Property, QCoreApplication, QObject, QThread, Signal, Slot

from bugsquad._build_version import APP_VERSION

_REPOSITORY = "unclemelo/BugSqaudLauncher"
_API_URL = f"https://api.github.com/repos/{_REPOSITORY}/releases/latest"
_ASSET_NAMES = ("BugSquadLauncher.exe", "BugSquadUpdater.exe")
_USER_AGENT = "BugSquadLauncher-Updater"


def _version_parts(value: str) -> tuple[int, ...] | None:
    match = re.fullmatch(r"v?(\d+(?:\.\d+){1,3})", value.strip())
    if not match:
        return None
    return tuple(int(part) for part in match.group(1).split("."))


def is_newer_version(latest: str, current: str) -> bool:
    """Compare numeric release tags such as v0.2.0 with the app version."""
    latest_parts = _version_parts(latest)
    current_parts = _version_parts(current)
    if latest_parts is None or current_parts is None:
        return False
    width = max(len(latest_parts), len(current_parts))
    return latest_parts + (0,) * (width - len(latest_parts)) > current_parts + (0,) * (
        width - len(current_parts)
    )


def _asset_urls(release: dict[str, Any]) -> dict[str, str]:
    assets = {
        asset.get("name"): asset.get("browser_download_url")
        for asset in release.get("assets", [])
        if isinstance(asset, dict)
    }
    required = (*_ASSET_NAMES, "SHA256SUMS.json")
    missing = [name for name in required if not assets.get(name)]
    if missing:
        raise RuntimeError(
            "This release is missing updater files: " + ", ".join(missing)
        )
    return {name: str(assets[name]) for name in required}


def _download_file(url: str, destination: Path) -> None:
    headers = {"User-Agent": _USER_AGENT}
    with httpx.stream(
        "GET", url, headers=headers, timeout=90, follow_redirects=True
    ) as response:
        response.raise_for_status()
        size = 0
        with destination.open("wb") as output:
            for chunk in response.iter_bytes(1024 * 1024):
                size += len(chunk)
                if size > 500_000_000:
                    raise RuntimeError("A release download exceeded the size limit")
                output.write(chunk)


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class _ReleaseWorker(QThread):
    status = Signal(str)
    notification = Signal(str)
    update_ready = Signal(str, str, str)
    failed = Signal(str)

    def __init__(self, current_version: str, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.current_version = current_version

    def run(self) -> None:
        download_directory: Path | None = None
        try:
            self.status.emit("Checking GitHub for updates…")
            response = httpx.get(
                _API_URL,
                headers={
                    "Accept": "application/vnd.github+json",
                    "User-Agent": _USER_AGENT,
                },
                timeout=20,
                follow_redirects=True,
            )
            response.raise_for_status()
            release = response.json()
            if not isinstance(release, dict):
                raise TypeError("GitHub returned an invalid release response")
            tag = str(release.get("tag_name", ""))
            if not is_newer_version(tag, self.current_version):
                self.notification.emit(
                    f"BugSquadLauncher {self.current_version} is up to date."
                )
                return

            urls = _asset_urls(release)
            self.status.emit(f"Downloading BugSquadLauncher {tag}…")
            download_directory = Path(tempfile.mkdtemp(prefix="bugsquad-update-"))
            checksums_path = download_directory / "SHA256SUMS.json"
            _download_file(urls["SHA256SUMS.json"], checksums_path)
            checksums = json.loads(checksums_path.read_text(encoding="utf-8"))
            if not isinstance(checksums, dict):
                raise TypeError("The release checksum file is invalid")

            downloaded: dict[str, Path] = {}
            for name in _ASSET_NAMES:
                path = download_directory / name
                _download_file(urls[name], path)
                expected = str(checksums.get(name, "")).lower()
                if not re.fullmatch(r"[0-9a-f]{64}", expected):
                    raise RuntimeError(f"No valid SHA-256 checksum for {name}")
                actual = _sha256_file(path)
                if actual != expected:
                    raise RuntimeError(f"SHA-256 verification failed for {name}")
                downloaded[name] = path

            self.update_ready.emit(
                str(downloaded["BugSquadLauncher.exe"]),
                str(downloaded["BugSquadUpdater.exe"]),
                tag,
            )
        except (httpx.HTTPError, OSError, ValueError, TypeError, RuntimeError) as error:
            if download_directory is not None:
                shutil.rmtree(download_directory, ignore_errors=True)
            self.failed.emit(f"Could not update BugSquadLauncher: {error}")


class UpdateManager(QObject):
    """Expose a click-to-update flow to QML and relaunch through a helper."""

    status_changed = Signal()
    busy_changed = Signal()
    notification = Signal(str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._status = "Check GitHub for the latest release."
        self._busy = False
        self._restart_after_update = False
        self._worker: _ReleaseWorker | None = None
        self._supported = sys.platform == "win32" and bool(
            getattr(sys, "frozen", False)
        )

    @Property(str, notify=status_changed)
    def status(self) -> str:
        return self._status

    @Property(bool, notify=busy_changed)
    def busy(self) -> bool:
        return self._busy

    @Property(bool, constant=True)
    def supported(self) -> bool:
        return self._supported

    def _set_status(self, status: str) -> None:
        if self._status != status:
            self._status = status
            self.status_changed.emit()

    @Slot()
    def check_and_install(self) -> None:
        if self._busy:
            return
        if not self._supported:
            self.notification.emit(
                "Self-updates are available in the packaged Windows release."
            )
            return
        self._busy = True
        self.busy_changed.emit()
        worker = _ReleaseWorker(APP_VERSION, self)
        worker.status.connect(self._set_status)
        worker.notification.connect(self.notification)
        worker.failed.connect(self._on_failed)
        worker.update_ready.connect(self._apply_update)
        worker.finished.connect(self._on_worker_finished)
        self._worker = worker
        worker.start()

    @Slot(str)
    def _on_failed(self, message: str) -> None:
        self._set_status(message)
        self.notification.emit(message)

    @Slot()
    def _on_worker_finished(self) -> None:
        self._worker = None
        if self._busy:
            self._busy = False
            self.busy_changed.emit()
        if self._restart_after_update:
            QCoreApplication.quit()

    @Slot(str, str, str)
    def _apply_update(self, executable_path: str, updater_path: str, tag: str) -> None:
        target = Path(sys.executable).resolve()
        try:
            flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(
                subprocess, "CREATE_NEW_PROCESS_GROUP", 0
            )
            subprocess.Popen(
                [
                    updater_path,
                    "--pid",
                    str(os.getpid()),
                    "--target",
                    str(target),
                    "--replacement",
                    executable_path,
                ],
                cwd=str(target.parent),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                close_fds=True,
                creationflags=flags,
            )
        except OSError as error:
            self._on_failed(f"Could not start the updater: {error}")
            return
        self._set_status(f"Installing {tag}; BugSquadLauncher will restart shortly…")
        self._restart_after_update = True
