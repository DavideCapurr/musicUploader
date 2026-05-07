"""Centralised filesystem paths used across the app.

When running from a py2app bundle, py2app rewrites `__file__` to point inside
`MusicUploader.app/Contents/Resources/lib/python3.11/musicuploader/…`, so the
existing relative-to-`__file__` lookups Just Work for resources we ship as
package data. Bundled native binaries live in
`MusicUploader.app/Contents/Resources/vendor/`.
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path
from typing import Optional


def inbox_dir() -> Path:
    path = Path.home() / "Music" / "MusicUploader" / "Inbox"
    path.mkdir(parents=True, exist_ok=True)
    return path


def resources_dir() -> Path:
    return Path(__file__).resolve().parent / "resources"


def _app_bundle_resources() -> Optional[Path]:
    """If we're running inside MusicUploader.app, return its Resources dir."""
    exe = Path(sys.executable).resolve()
    parts = exe.parts
    for idx, part in enumerate(parts):
        if part.endswith(".app"):
            candidate = Path(*parts[: idx + 1]) / "Contents" / "Resources"
            if candidate.exists():
                return candidate
    return None


def vendor_binary(name: str) -> Optional[str]:
    """Locate a bundled native binary (ffmpeg / ffprobe / yt-dlp).

    Search order:
      1. Inside the running .app bundle (`Contents/Resources/vendor/<name>`)
      2. Repo-relative `src/musicuploader/vendor/<name>` (dev mode)
      3. System PATH (`shutil.which`)
    """
    bundle = _app_bundle_resources()
    if bundle is not None:
        candidate = bundle / "vendor" / name
        if candidate.exists():
            return str(candidate)

    dev = Path(__file__).resolve().parent / "vendor" / name
    if dev.exists():
        return str(dev)

    return shutil.which(name)
