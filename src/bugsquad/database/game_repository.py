"""CRUD operations for games, profiles, categories, and sessions."""

import json
import sqlite3
import uuid
from datetime import UTC, datetime
from pathlib import Path

from bugsquad.backend.games.models import Game, GameSession, LaunchProfile
from bugsquad.database.database import Database


def _timestamp() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _game(row: sqlite3.Row) -> Game:
    return Game(
        id=row["id"],
        name=row["name"],
        executable_path=row["executable_path"],
        install_directory=row["install_directory"],
        artwork_path=row["artwork_path"],
        description=row["description"],
        category=row["category"],
        favorite=bool(row["favorite"]),
        date_added=row["date_added"],
        last_played=row["last_played"],
        total_playtime=float(row["total_playtime"]),
        steam_app_id=row["steam_app_id"],
        epic_app_name=row["epic_app_name"],
    )


def _profile(row: sqlite3.Row) -> LaunchProfile:
    return LaunchProfile(
        id=row["id"],
        game_id=row["game_id"],
        name=row["name"],
        executable_override=row["executable_override"],
        arguments=tuple(json.loads(row["arguments_json"])),
        working_directory=row["working_directory"],
        environment_variables=json.loads(row["environment_json"]),
        notes=row["notes"],
        created_at=row["created_at"],
    )


def _session(row: sqlite3.Row) -> GameSession:
    return GameSession(
        id=row["id"],
        game_id=row["game_id"],
        profile_id=row["profile_id"],
        process_id=row["process_id"],
        started_at=row["started_at"],
        ended_at=row["ended_at"],
        duration=row["duration"],
        exit_code=row["exit_code"],
        status=row["status"],
    )


class GameRepository:
    """Persist the game library and its launch/session records."""

    def __init__(self, path: Path) -> None:
        self.database = Database(path)

    def add_game(
        self,
        name: str,
        executable_path: str,
        install_directory: str | None = None,
        artwork_path: str | None = None,
        description: str = "",
        category: str | None = None,
        favorite: bool = False,
        steam_app_id: str | None = None,
        epic_app_name: str | None = None,
    ) -> Game:
        """Register an executable path without requiring it to exist at registration time."""
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("Game name cannot be empty")
        normalized_app_id = str(steam_app_id).strip() if steam_app_id else None
        normalized_epic_app_name = epic_app_name.strip() if epic_app_name else None
        if not executable_path.strip() and not (
            normalized_app_id or normalized_epic_app_name
        ):
            raise ValueError("Choose an executable or an imported store game")
        if normalized_app_id and normalized_epic_app_name:
            raise ValueError("A game can only belong to one store launcher")
        if normalized_app_id and not normalized_app_id.isdecimal():
            raise ValueError("Steam App ID must contain digits only")
        if normalized_epic_app_name and "\0" in normalized_epic_app_name:
            raise ValueError("Epic App Name contains an invalid character")
        game_id = str(uuid.uuid4())
        with self.database.connection() as connection:
            if category:
                connection.execute(
                    "INSERT OR IGNORE INTO categories(name) VALUES (?)", (category,)
                )
            connection.execute(
                """INSERT INTO games
                    (id, name, executable_path, install_directory, artwork_path,
                     description, category, favorite, date_added, steam_app_id,
                     epic_app_name)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    game_id,
                    clean_name,
                    executable_path,
                    install_directory,
                    artwork_path,
                    description,
                    category,
                    int(favorite),
                    _timestamp(),
                    normalized_app_id,
                    normalized_epic_app_name,
                ),
            )
        result = self.get_game(game_id)
        if result is None:
            raise RuntimeError("Game was inserted but could not be loaded")
        return result

    def get_game(self, game_id: str) -> Game | None:
        with self.database.connection() as connection:
            row = connection.execute(
                "SELECT * FROM games WHERE id = ?", (game_id,)
            ).fetchone()
        return _game(row) if row else None

    def most_recent_game(self) -> Game | None:
        """Return the latest played game, or newest-added game if none were played."""
        with self.database.connection() as connection:
            row = connection.execute(
                """SELECT * FROM games
                   ORDER BY (last_played IS NULL), last_played DESC, date_added DESC
                   LIMIT 1"""
            ).fetchone()
        return _game(row) if row else None

    def list_games(
        self,
        search: str = "",
        category: str | None = None,
        favorites_only: bool = False,
    ) -> list[Game]:
        clauses: list[str] = []
        parameters: list[str | int] = []
        if search.strip():
            clauses.append("name LIKE ? COLLATE NOCASE")
            parameters.append(f"%{search.strip()}%")
        if category:
            clauses.append("category = ?")
            parameters.append(category)
        if favorites_only:
            clauses.append("favorite = 1")
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self.database.connection() as connection:
            rows = connection.execute(
                f"SELECT * FROM games {where} ORDER BY name COLLATE NOCASE, id",
                parameters,
            ).fetchall()
        return [_game(row) for row in rows]

    def update_game(
        self,
        game_id: str,
        *,
        name: str | None = None,
        executable_path: str | None = None,
        install_directory: str | None = None,
        artwork_path: str | None = None,
        description: str | None = None,
        category: str | None = None,
        favorite: bool | None = None,
        clear_category: bool = False,
        clear_artwork: bool = False,
    ) -> Game | None:
        """Update supplied game fields and return the updated game."""
        updates: dict[str, str | int | None] = {
            "name": name.strip() if name is not None else None,
            "executable_path": executable_path,
            "install_directory": install_directory,
            "artwork_path": artwork_path,
            "description": description,
            "category": category,
            "favorite": int(favorite) if favorite is not None else None,
        }
        updates = {key: value for key, value in updates.items() if value is not None}
        if clear_category:
            updates["category"] = None
        if clear_artwork:
            updates["artwork_path"] = None
        if not updates:
            return self.get_game(game_id)
        with self.database.connection() as connection:
            if category:
                connection.execute(
                    "INSERT OR IGNORE INTO categories(name) VALUES (?)", (category,)
                )
            assignments = ", ".join(f"{key} = ?" for key in updates)
            cursor = connection.execute(
                f"UPDATE games SET {assignments} WHERE id = ?",
                [*updates.values(), game_id],
            )
            if cursor.rowcount == 0:
                return None
        return self.get_game(game_id)

    def remove_game(self, game_id: str) -> bool:
        """Remove a library record without touching the executable or its directory."""
        with self.database.connection() as connection:
            cursor = connection.execute("DELETE FROM games WHERE id = ?", (game_id,))
        return cursor.rowcount > 0

    def list_categories(self) -> list[str]:
        with self.database.connection() as connection:
            rows = connection.execute(
                "SELECT name FROM categories ORDER BY name COLLATE NOCASE"
            ).fetchall()
        return [str(row["name"]) for row in rows]

    def add_profile(
        self,
        game_id: str,
        name: str,
        *,
        executable_override: str | None = None,
        arguments: tuple[str, ...] | list[str] = (),
        working_directory: str | None = None,
        environment_variables: dict[str, str] | None = None,
        notes: str = "",
    ) -> LaunchProfile:
        """Create a named launch configuration with arguments stored as a list."""
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("Profile name cannot be empty")
        profile_id = str(uuid.uuid4())
        with self.database.connection() as connection:
            connection.execute(
                """INSERT INTO launch_profiles
                   (id, game_id, name, executable_override, arguments_json,
                    working_directory, environment_json, notes, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    profile_id,
                    game_id,
                    clean_name,
                    executable_override,
                    json.dumps(list(arguments)),
                    working_directory,
                    json.dumps(environment_variables or {}),
                    notes,
                    _timestamp(),
                ),
            )
        profile = self.get_profile(profile_id)
        if profile is None:
            raise RuntimeError("Profile was inserted but could not be loaded")
        return profile

    def get_profile(self, profile_id: str) -> LaunchProfile | None:
        with self.database.connection() as connection:
            row = connection.execute(
                "SELECT * FROM launch_profiles WHERE id = ?", (profile_id,)
            ).fetchone()
        return _profile(row) if row else None

    def list_profiles(self, game_id: str) -> list[LaunchProfile]:
        with self.database.connection() as connection:
            rows = connection.execute(
                "SELECT * FROM launch_profiles WHERE game_id = ? ORDER BY name COLLATE NOCASE",
                (game_id,),
            ).fetchall()
        return [_profile(row) for row in rows]

    def remove_profile(self, profile_id: str) -> bool:
        with self.database.connection() as connection:
            cursor = connection.execute(
                "DELETE FROM launch_profiles WHERE id = ?", (profile_id,)
            )
        return cursor.rowcount > 0

    def start_session(
        self, game_id: str, profile_id: str | None, process_id: int | None
    ) -> GameSession:
        """Record a newly launched process session."""
        session_id = str(uuid.uuid4())
        started_at = _timestamp()
        with self.database.connection() as connection:
            connection.execute(
                """INSERT INTO game_sessions
                   (id, game_id, profile_id, process_id, started_at, status)
                   VALUES (?, ?, ?, ?, ?, 'running')""",
                (session_id, game_id, profile_id, process_id, started_at),
            )
            connection.execute(
                "UPDATE games SET last_played = ? WHERE id = ?", (started_at, game_id)
            )
        session = self.get_session(session_id)
        if session is None:
            raise RuntimeError("Session was inserted but could not be loaded")
        return session

    def finish_session(
        self,
        session_id: str,
        *,
        exit_code: int | None,
        status: str = "exited",
        ended_at: str | None = None,
    ) -> GameSession | None:
        """Close a session and add its elapsed seconds to the game's playtime."""
        final_time = ended_at or _timestamp()
        with self.database.connection() as connection:
            row = connection.execute(
                "SELECT game_id, started_at, ended_at FROM game_sessions WHERE id = ?",
                (session_id,),
            ).fetchone()
            if row is None:
                return None
            if row["ended_at"] is not None:
                completed = connection.execute(
                    "SELECT * FROM game_sessions WHERE id = ?", (session_id,)
                ).fetchone()
                return _session(completed)
            started = datetime.fromisoformat(row["started_at"])
            ended = datetime.fromisoformat(final_time)
            duration = max(0.0, (ended - started).total_seconds())
            connection.execute(
                """UPDATE game_sessions SET ended_at = ?, duration = ?, exit_code = ?, status = ?
                   WHERE id = ?""",
                (final_time, duration, exit_code, status, session_id),
            )
            connection.execute(
                "UPDATE games SET total_playtime = total_playtime + ? WHERE id = ?",
                (duration, row["game_id"]),
            )
        return self.get_session(session_id)

    def update_session_process_id(self, session_id: str, process_id: int) -> None:
        """Record the actual game process after a platform launcher starts it."""
        with self.database.connection() as connection:
            connection.execute(
                "UPDATE game_sessions SET process_id = ? WHERE id = ? AND ended_at IS NULL",
                (process_id, session_id),
            )

    def get_session(self, session_id: str) -> GameSession | None:
        with self.database.connection() as connection:
            row = connection.execute(
                "SELECT * FROM game_sessions WHERE id = ?", (session_id,)
            ).fetchone()
        return _session(row) if row else None

    def list_sessions(self, game_id: str) -> list[GameSession]:
        with self.database.connection() as connection:
            rows = connection.execute(
                "SELECT * FROM game_sessions WHERE game_id = ? ORDER BY started_at DESC",
                (game_id,),
            ).fetchall()
        return [_session(row) for row in rows]
