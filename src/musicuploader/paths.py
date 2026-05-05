"""Centralised filesystem paths used across the app."""
from __future__ import annotations

from pathlib import Path


def inbox_dir() -> Path:
    path = Path.home() / "Music" / "MusicUploader" / "Inbox"
    path.mkdir(parents=True, exist_ok=True)
    return path


def resources_dir() -> Path:
    return Path(__file__).resolve().parent / "resources"
