import sqlite3
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from bugsquad.database.database import Database
from bugsquad.database.game_repository import GameRepository


def test_games_persist_search_edit_and_remove_without_touching_files(
    tmp_path: Path,
) -> None:
    executable = tmp_path / "example.exe"
    executable.write_text("harmless placeholder", encoding="utf-8")
    database_path = tmp_path / "library.sqlite3"

    repository = GameRepository(database_path)
    added = repository.add_game(
        "Example Game",
        str(executable),
        install_directory=str(tmp_path),
        category="QA",
        favorite=True,
    )
    assert added.id
    assert GameRepository(database_path).get_game(added.id) == added
    assert [game.name for game in repository.list_games(search="example")] == [
        "Example Game"
    ]
    assert repository.list_categories() == ["QA"]

    updated = repository.update_game(
        added.id, name="Renamed", favorite=False, clear_category=True
    )
    assert updated is not None
    assert updated.name == "Renamed"
    assert not updated.favorite
    assert updated.category is None
    assert repository.remove_game(added.id)
    assert repository.get_game(added.id) is None
    assert executable.exists()


def test_profiles_preserve_argument_boundaries_and_environment(tmp_path: Path) -> None:
    repository = GameRepository(tmp_path / "library.sqlite3")
    game = repository.add_game("Game", str(tmp_path / "game.exe"))

    profile = repository.add_profile(
        game.id,
        "Debug",
        arguments=["--log", "path with spaces/output.txt"],
        working_directory=str(tmp_path),
        environment_variables={"QA_MODE": "1"},
        notes="Collect debug output",
    )

    assert repository.get_profile(profile.id) == profile
    assert profile.arguments == ("--log", "path with spaces/output.txt")
    assert profile.environment_variables == {"QA_MODE": "1"}


def test_session_close_records_exit_code_duration_and_playtime(tmp_path: Path) -> None:
    repository = GameRepository(tmp_path / "library.sqlite3")
    game = repository.add_game("Game", str(tmp_path / "game.exe"))
    session = repository.start_session(game.id, None, 4321)
    end = datetime.fromisoformat(session.started_at) + timedelta(seconds=37)

    closed = repository.finish_session(
        session.id, exit_code=5, ended_at=end.astimezone(UTC).isoformat()
    )

    assert closed is not None
    assert closed.status == "exited"
    assert closed.exit_code == 5
    assert closed.duration == 37
    updated_game = repository.get_game(game.id)
    assert updated_game is not None
    assert updated_game.total_playtime == 37
    assert updated_game.last_played == session.started_at
    repository.finish_session(session.id, exit_code=5, ended_at=end.isoformat())
    persisted_game = repository.get_game(game.id)
    assert persisted_game is not None
    assert persisted_game.total_playtime == 37


def test_schema_initialization_preserves_existing_records(tmp_path: Path) -> None:
    path = tmp_path / "existing.sqlite3"
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute("CREATE TABLE user_data(value TEXT)")
        connection.execute("INSERT INTO user_data(value) VALUES ('keep me')")

    Database(path)

    with closing(sqlite3.connect(path)) as connection, connection:
        assert connection.execute("SELECT value FROM user_data").fetchone() == (
            "keep me",
        )


def test_database_context_closes_connection_after_transaction(tmp_path: Path) -> None:
    database = Database(tmp_path / "closed.sqlite3")
    with database.connection() as connection:
        connection.execute("SELECT 1")

    with pytest.raises(sqlite3.ProgrammingError, match="closed database"):
        connection.execute("SELECT 1")
        assert connection.execute("PRAGMA user_version").fetchone() == (3,)


def test_registration_rejects_empty_names_and_executable_paths(tmp_path: Path) -> None:
    repository = GameRepository(tmp_path / "library.sqlite3")
    with pytest.raises(ValueError, match="Game name"):
        repository.add_game("  ", "missing.exe")
    with pytest.raises(ValueError, match="Choose an executable"):
        repository.add_game("Game", "  ")


def test_steam_game_registration_persists_app_id_without_executable(
    tmp_path: Path,
) -> None:
    repository = GameRepository(tmp_path / "library.sqlite3")

    game = repository.add_game(
        "Steam Game",
        "",
        install_directory=str(tmp_path / "steamapps" / "common" / "Steam Game"),
        steam_app_id="12345",
    )

    assert game.steam_app_id == "12345"
    assert repository.get_game(game.id) == game


def test_steam_game_registration_rejects_non_numeric_app_id(
    tmp_path: Path,
) -> None:
    repository = GameRepository(tmp_path / "library.sqlite3")

    with pytest.raises(ValueError, match="digits only"):
        repository.add_game("Steam Game", "", steam_app_id="abc")


def test_epic_game_registration_persists_app_name_without_direct_executable(
    tmp_path: Path,
) -> None:
    repository = GameRepository(tmp_path / "library.sqlite3")

    game = repository.add_game(
        "Epic Game",
        "",
        install_directory=str(tmp_path / "Epic Game"),
        epic_app_name="EpicGameApp",
    )

    assert game.epic_app_name == "EpicGameApp"
    assert repository.get_game(game.id) == game
