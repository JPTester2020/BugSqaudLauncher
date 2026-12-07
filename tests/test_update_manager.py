from bugsquad.update_manager import _asset_urls, is_newer_version


def test_update_manager_compares_numeric_release_versions() -> None:
    assert is_newer_version("v0.2.0", "0.1.9")
    assert is_newer_version("v1.0.0", "0.9.99")
    assert not is_newer_version("v0.1.0", "0.1.0")
    assert not is_newer_version("draft", "0.1.0")


def test_update_manager_requires_app_updater_and_checksums() -> None:
    release = {
        "assets": [
            {
                "name": name,
                "browser_download_url": f"https://github.com/releases/{name}",
            }
            for name in (
                "BugSquadLauncher.exe",
                "BugSquadUpdater.exe",
                "SHA256SUMS.json",
            )
        ]
    }

    assert set(_asset_urls(release)) == {
        "BugSquadLauncher.exe",
        "BugSquadUpdater.exe",
        "SHA256SUMS.json",
    }


def test_update_manager_rejects_incomplete_release_assets() -> None:
    try:
        _asset_urls({"assets": []})
    except RuntimeError as error:
        assert "BugSquadUpdater.exe" in str(error)
    else:
        raise AssertionError("Incomplete updater release should be rejected")
