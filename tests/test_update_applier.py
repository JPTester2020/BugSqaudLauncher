from pathlib import Path

from bugsquad.update_applier import replace_executable


def test_update_applier_stages_and_replaces_the_running_executable(
    tmp_path: Path,
) -> None:
    target = tmp_path / "BugSquadLauncher.exe"
    replacement = tmp_path / "download" / "BugSquadLauncher.exe"
    replacement.parent.mkdir()
    target.write_bytes(b"old executable")
    replacement.write_bytes(b"new executable")

    backup = replace_executable(replacement, target)

    assert target.read_bytes() == b"new executable"
    assert backup.read_bytes() == b"old executable"
