import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import cast

import psutil
import pytest

from bugsquad.backend.games.game_launcher import (
    GameLauncher,
    GameLaunchError,
    InvalidLaunchConfigurationError,
    MissingExecutableError,
)
from bugsquad.backend.games.game_manager import GameManager
from bugsquad.backend.games.process_manager import ProcessManager, _TrackedSession
from bugsquad.database.game_repository import GameRepository


def _wait_for_session_end(repository: GameRepository, session_id: str) -> None:
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        session = repository.get_session(session_id)
        if session is not None and session.ended_at is not None:
            return
        time.sleep(0.02)
    pytest.fail("Process monitor did not finish the game session")


def test_launch_uses_argument_list_working_directory_and_environment(
    tmp_path: Path,
) -> None:
    repository = GameRepository(tmp_path / "library.sqlite3")
    game = repository.add_game("Harmless Python", sys.executable)
    profile = repository.add_profile(
        game.id,
        "QA profile",
        arguments=(
            "-c",
            "import json, os, pathlib, sys; pathlib.Path('result.json').write_text(json.dumps({'args': sys.argv[1:], 'cwd': os.getcwd(), 'qa': os.environ['QA_MODE']}))",
            "argument with spaces",
        ),
        working_directory=str(tmp_path),
        environment_variables={"QA_MODE": "enabled"},
    )
    manager = GameManager(repository)
    try:
        session = manager.launch_game(game.id, profile.id)
        _wait_for_session_end(repository, session.id)
    finally:
        manager.close()

    result = json.loads((tmp_path / "result.json").read_text(encoding="utf-8"))
    assert result == {
        "args": ["argument with spaces"],
        "cwd": str(tmp_path),
        "qa": "enabled",
    }
    finished = repository.get_session(session.id)
    assert finished is not None
    assert finished.status == "exited"
    assert finished.process_id is not None
    assert finished.exit_code == 0


def test_missing_executable_and_invalid_arguments_are_reported(tmp_path: Path) -> None:
    launcher = GameLauncher()
    with pytest.raises(MissingExecutableError):
        launcher.launch(str(tmp_path / "missing.exe"))
    with pytest.raises(InvalidLaunchConfigurationError, match="sequence"):
        launcher.launch(sys.executable, "-c print('unsafe string')")


def test_duplicate_game_launch_is_prevented(tmp_path: Path) -> None:
    repository = GameRepository(tmp_path / "library.sqlite3")
    game = repository.add_game("Long running test", sys.executable)
    profile = repository.add_profile(
        game.id, "Wait", arguments=("-c", "import time; time.sleep(0.3)")
    )
    manager = GameManager(repository)
    try:
        session = manager.launch_game(game.id, profile.id)
        with pytest.raises(GameLaunchError, match="already running"):
            manager.launch_game(game.id, profile.id)
        _wait_for_session_end(repository, session.id)
    finally:
        manager.close()


def test_secondary_child_keeps_session_running_after_launcher_exits(
    tmp_path: Path,
) -> None:
    repository = GameRepository(tmp_path / "library.sqlite3")
    game = repository.add_game("Child process test", sys.executable)
    child_marker = tmp_path / "child-finished.txt"
    child_code = (
        "import pathlib, time; time.sleep(0.7); "
        f"pathlib.Path({str(child_marker)!r}).write_text('finished')"
    )
    script = (
        "import subprocess, sys, time; "
        f"subprocess.Popen([sys.executable, '-c', {child_code!r}]); "
        "time.sleep(0.15)"
    )
    profile = repository.add_profile(game.id, "Spawner", arguments=("-c", script))
    process_manager = ProcessManager(repository, poll_interval=0.05)
    manager = GameManager(repository, process_manager=process_manager)
    try:
        session = manager.launch_game(game.id, profile.id)
        time.sleep(0.3)
        assert manager.process_manager.has_game(game.id)
        running_session = repository.get_session(session.id)
        assert running_session is not None
        assert running_session.ended_at is None
        _wait_for_session_end(repository, session.id)
    finally:
        manager.close()

    finished = repository.get_session(session.id)
    assert finished is not None
    assert finished.exit_code == 0
    assert child_marker.read_text(encoding="utf-8") == "finished"


def test_steam_session_tracks_game_pid_and_finishes_after_game_exits(
    tmp_path: Path, monkeypatch
) -> None:
    repository = GameRepository(tmp_path / "library.sqlite3")
    game = repository.add_game("Steam game", "", str(tmp_path), steam_app_id="12345")
    session = repository.start_session(game.id, None, None)

    class LauncherProcess:
        def poll(self) -> int:
            return 0

    process_manager = ProcessManager(repository)
    tracked = _TrackedSession(
        game,
        session,
        cast(subprocess.Popen[bytes], LauncherProcess()),
        external_launcher=True,
    )
    process_manager._sessions[session.id] = tracked
    monkeypatch.setattr(
        process_manager,
        "_discover_external_processes",
        lambda current: current.known_processes.update(
            {os.getpid(): psutil.Process().create_time()}
        ),
    )

    process_manager._poll_session(session.id, tracked)

    running = repository.get_session(session.id)
    assert running is not None
    assert running.process_id == os.getpid()
    assert running.ended_at is None

    monkeypatch.setattr(
        process_manager, "_discover_external_processes", lambda _current: None
    )
    tracked.known_processes.clear()
    process_manager._poll_session(session.id, tracked)

    finished = repository.get_session(session.id)
    assert finished is not None
    assert finished.status == "exited"
    assert finished.ended_at is not None


def test_epic_external_session_tracks_game_without_launcher_process(
    tmp_path: Path, monkeypatch
) -> None:
    repository = GameRepository(tmp_path / "library.sqlite3")
    game = repository.add_game(
        "Epic game", "", str(tmp_path), epic_app_name="EpicGameApp"
    )
    session = repository.start_session(game.id, None, None)
    process_manager = ProcessManager(repository)
    tracked = _TrackedSession(game, session, None, external_launcher=True)
    process_manager._sessions[session.id] = tracked
    monkeypatch.setattr(
        process_manager,
        "_discover_external_processes",
        lambda current: current.known_processes.update(
            {os.getpid(): psutil.Process().create_time()}
        ),
    )

    process_manager._poll_session(session.id, tracked)

    running = repository.get_session(session.id)
    assert running is not None
    assert running.process_id == os.getpid()
    assert running.ended_at is None
