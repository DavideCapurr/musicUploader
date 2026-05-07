"""py2app build configuration for MusicUploader.

Run with:
    python setup.py py2app          # release .app bundle
    python setup.py py2app -A       # alias mode (fast dev loop, links source)

After `py2app`, run `scripts/sign_and_notarize.sh` to codesign + notarize the
bundle and produce a distributable DMG.
"""
from pathlib import Path
from setuptools import setup

ROOT = Path(__file__).parent
RESOURCES = ROOT / "src" / "musicuploader" / "resources"
VENDOR = ROOT / "src" / "musicuploader" / "vendor"

APP = ["src/musicuploader/__main__.py"]

OPTIONS = {
    "argv_emulation": False,
    "iconfile": str(RESOURCES / "icon.icns") if (RESOURCES / "icon.icns").exists() else None,
    "includes": ["musicuploader", "PySide6", "yt_dlp", "mutagen"],
    "packages": ["musicuploader"],
    # `package-data` in pyproject.toml carries the AppleScript and bundled
    # ffmpeg binaries alongside the python package automatically. We don't
    # add them again under py2app's `resources` to avoid duplication.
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
    # py2app >= 0.28 does not support install_requires; runtime deps are
    # managed by pip (pyproject.toml) and bundled by py2app itself.
    install_requires=[],
    options={"py2app": {k: v for k, v in OPTIONS.items() if v is not None}},
)
