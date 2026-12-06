"""Safe subprocess creation for registered games and launch profiles."""

from __future__ import annotations

import os
import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path


class GameLaunchError(RuntimeError):
    """Base class for expected game launch failures."""


class MissingExecutableError(GameLaunchError):
    """Raised when the configured executable does not exist as a file."""


class InvalidLaunchConfigurationError(GameLaunchError):
    """Raised when a launch profile contains invalid paths or values."""


class GameLauncher:
    """Start an executable directly without invoking a command shell."""

    def launch(
        self,
        executable_path: str,
        arguments: Sequence[str] = (),
        *,
        working_directory: str | None = None,
        environment_variables: Mapping[str, str] | None = None,
    ) -> subprocess.Popen[bytes]:
        """Launch an executable with arguments kept separate from the program path."""
        if isinstance(arguments, str):
            raise InvalidLaunchConfigurationError(
                "Arguments must be provided as a sequence, not one command string"
            )
        if any("\0" in argument for argument in arguments):
            raise InvalidLaunchConfigurationError(
                "Launch arguments cannot contain NUL bytes"
            )

        executable = Path(executable_path).expanduser()
        if not executable.is_file():
            raise MissingExecutableError(f"Executable not found: {executable_path}")
        executable = executable.resolve()

        cwd: Path | None = None
        if working_directory:
            cwd = Path(working_directory).expanduser()
            if not cwd.is_dir():
                raise InvalidLaunchConfigurationError(
                    f"Working directory does not exist: {working_directory}"
                )
            cwd = cwd.resolve()

        child_environment = os.environ.copy()
        for key, value in (environment_variables or {}).items():
            if not key or "=" in key or "\0" in key or "\0" in value:
                raise InvalidLaunchConfigurationError(
                    f"Invalid environment variable override: {key!r}"
                )
            child_environment[key] = value

        try:
            return subprocess.Popen(
                [str(executable), *arguments],
                cwd=cwd,
                env=child_environment,
                shell=False,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                close_fds=True,
            )
        except OSError as error:
            raise GameLaunchError(f"Could not launch {executable}: {error}") from error
