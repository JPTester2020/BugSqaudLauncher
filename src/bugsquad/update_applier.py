"""Wait for the launcher, replace its executable, and start the new version."""

from __future__ import annotations

import argparse
import ctypes
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import psutil


def replace_executable(replacement: Path, target: Path) -> Path:
    """Stage an update beside the target and atomically replace it."""
    target = target.resolve()
    replacement = replacement.resolve()
    staged = target.with_name(f".{target.name}.update")
    backup = target.with_name(f"{target.name}.previous")
    shutil.copy2(replacement, staged)
    try:
        if backup.exists():
            backup.unlink()
        os.replace(target, backup)
        os.replace(staged, target)
    except OSError:
        if not target.exists() and backup.exists():
            os.replace(backup, target)
        if staged.exists():
            staged.unlink()
        raise
    return backup


def wait_for_process_exit(process_id: int, timeout: float = 300) -> None:
    """Wait for the old app process to release its executable."""
    deadline = time.monotonic() + timeout
    try:
        process = psutil.Process(process_id)
    except psutil.NoSuchProcess:
        return
    while time.monotonic() < deadline:
        try:
            process.wait(timeout=min(0.5, max(0, deadline - time.monotonic())))
            return
        except psutil.TimeoutExpired:
            continue
        except psutil.NoSuchProcess:
            return
    raise TimeoutError("BugSquadLauncher did not close in time for the update")


def _show_error(message: str) -> None:
    if sys.platform == "win32":
        ctypes.windll.user32.MessageBoxW(
            None, message, "BugSquadLauncher updater", 0x10
        )


def apply_update(process_id: int, target: Path, replacement: Path) -> None:
    wait_for_process_exit(process_id)
    backup = replace_executable(replacement, target)
    flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(
        subprocess, "CREATE_NEW_PROCESS_GROUP", 0
    )
    try:
        subprocess.Popen(
            [str(target)],
            cwd=str(target.parent),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
            creationflags=flags,
        )
    except OSError:
        target.unlink(missing_ok=True)
        os.replace(backup, target)
        raise
    backup.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pid", required=True, type=int)
    parser.add_argument("--target", required=True, type=Path)
    parser.add_argument("--replacement", required=True, type=Path)
    args = parser.parse_args()
    try:
        apply_update(args.pid, args.target, args.replacement)
    except (OSError, TimeoutError) as error:
        _show_error(f"The update could not be installed.\n\n{error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
