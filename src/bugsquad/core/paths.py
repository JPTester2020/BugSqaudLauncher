"""Platform-aware paths used by the application."""

import sys
from pathlib import Path

from platformdirs import user_data_dir, user_log_dir


def get_project_root() -> Path:
    """Return the repository/application root for source and bundled runs."""
    bundle_root = getattr(sys, "_MEIPASS", None)
    if getattr(sys, "frozen", False) and bundle_root:
        return Path(bundle_root)
    return Path(__file__).resolve().parents[3]


def get_qml_path() -> Path:
    """Return the main QML file path."""
    return get_project_root() / "qml" / "Main.qml"


def get_app_icon_path() -> Path:
    """Return the application icon image path."""
    return get_project_root() / "assets" / "icons" / "bugsquadicon.png"


def get_font_path(filename: str) -> Path:
    """Return the path to a bundled application font."""
    return get_project_root() / "assets" / "fonts" / filename


def get_reports_path() -> Path:
    """Return the local structured bug report store."""
    directory = Path(user_data_dir("BugSquadLauncher", "BugSquad"))
    directory.mkdir(parents=True, exist_ok=True)
    return directory / "bug-reports.json"


def get_log_path() -> Path:
    """Create and return the per-user application log file path."""
    directory = Path(user_log_dir("BugSquadLauncher", "BugSquad"))
    directory.mkdir(parents=True, exist_ok=True)
    return directory / "bugsquad.log"


def get_database_path() -> Path:
    """Create and return the per-user SQLite database path."""
    directory = Path(user_data_dir("BugSquadLauncher", "BugSquad"))
    directory.mkdir(parents=True, exist_ok=True)
    return directory / "bugsquad.sqlite3"
