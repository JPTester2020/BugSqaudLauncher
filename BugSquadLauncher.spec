# PyInstaller one-file Windows build.
from pathlib import Path
import sys

from PyInstaller.utils.hooks import collect_data_files

project_root = Path(SPECPATH)
icon_extension = "ico" if sys.platform == "win32" else "png"
datas = [
    (str(project_root / "qml"), "qml"),
    (str(project_root / "assets"), "assets"),
]
datas += collect_data_files("qtawesome", includes=["fonts/*"])

analysis = Analysis(
    [str(project_root / "src" / "bugsquad" / "main.py")],
    pathex=[str(project_root / "src")],
    binaries=[],
    datas=datas,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(analysis.pure)

exe = EXE(
    pyz,
    analysis.scripts,
    analysis.binaries,
    analysis.datas,
    [],
    name="BugSquadLauncher",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(project_root / "assets" / "icons" / f"bugsquadicon.{icon_extension}"),
)
