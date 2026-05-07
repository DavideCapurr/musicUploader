"""py2app build configuration for MusicUploader.

This file is *self-contained* on purpose: scripts/build_app.sh temporarily
hides pyproject.toml during the py2app run so setuptools cannot auto-populate
`install_requires` from it (py2app >= 0.28 rejects any non-empty
install_requires). All packaging metadata that py2app needs is declared
directly here.

Run with:
    python setup.py py2app          # release .app bundle
    python setup.py py2app -A       # alias mode (fast dev loop, links source)

After `py2app`, run `scripts/sign_and_notarize.sh` to codesign + notarize the
bundle and produce a distributable DMG.
"""
from pathlib import Path
from setuptools import find_packages, setup

ROOT = Path(__file__).parent
RESOURCES = ROOT / "src" / "musicuploader" / "resources"

APP = ["src/musicuploader/__main__.py"]

PY2APP_OPTIONS = {
    "argv_emulation": False,
    "iconfile": str(RESOURCES / "icon.icns") if (RESOURCES / "icon.icns").exists() else None,
    "includes": ["musicuploader", "PySide6", "yt_dlp", "mutagen"],
    "packages": ["musicuploader"],
    "plist": {
        "CFBundleName": "MusicUploader",
        "CFBundleDisplayName": "MusicUploader",
        "CFBundleIdentifier": "com.davidecapurr.musicuploader",
        "CFBundleVersion": "0.1.0",
        "CFBundleShortVersionString": "0.1.0",
        "LSMinimumSystemVersion": "12.0",
        "NSHighResolutionCapable": True,
        "NSAppleEventsUsageDescription": (
            "MusicUploader needs to control the Music app to add downloaded "
            "tracks to your library so they sync to your iPhone."
        ),
    },
}

setup(
    app=APP,
    name="MusicUploader",
    version="0.1.0",
    # Deliberately empty: dependencies are installed via pip from
    # pyproject.toml and bundled by py2app at build time. py2app does
    # not allow install_requires to be set.
    install_requires=[],
    package_dir={"": "src"},
    packages=find_packages(where="src"),
    package_data={
        "musicuploader": [
            "resources/*.applescript",
            "resources/*.qss",
            "resources/*.icns",
            "vendor/*",
        ],
    },
    options={"py2app": {k: v for k, v in PY2APP_OPTIONS.items() if v is not None}},
)
