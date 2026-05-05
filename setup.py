"""py2app build configuration for MusicUploader.

Run with:
    python setup.py py2app          # release .app bundle
    python setup.py py2app -A       # alias mode (fast dev loop, links source)
"""
from pathlib import Path
from setuptools import setup

ROOT = Path(__file__).parent
RESOURCES = ROOT / "src" / "musicuploader" / "resources"

APP = ["src/musicuploader/__main__.py"]

OPTIONS = {
    "argv_emulation": False,
    "iconfile": str(RESOURCES / "icon.icns") if (RESOURCES / "icon.icns").exists() else None,
    "includes": ["musicuploader", "PySide6", "yt_dlp", "mutagen"],
    "packages": ["musicuploader"],
    "resources": [str(RESOURCES)],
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
    options={"py2app": {k: v for k, v in OPTIONS.items() if v is not None}},
    setup_requires=["py2app"],
)
