"""Recursive scanner for folders dropped onto the app."""
from __future__ import annotations

from pathlib import Path
from typing import Iterable


SUPPORTED_SUFFIXES = {".mp3"}


def scan_for_audio(paths: Iterable[Path]) -> list[Path]:
    """Flatten a list of files / directories into a list of audio files.

    Folders are walked recursively. Hidden files (those starting with ".")
    and macOS metadata files ("._*") are skipped.
    """
    collected: list[Path] = []
    seen: set[Path] = set()

    for raw in paths:
        path = Path(raw)
        if path.is_file():
            if _accept_file(path):
                _add(path, collected, seen)
            continue

        if path.is_dir():
            for child in sorted(path.rglob("*")):
                if child.is_file() and _accept_file(child):
                    _add(child, collected, seen)

    return collected


def _accept_file(path: Path) -> bool:
    name = path.name
    if name.startswith(".") or name.startswith("._"):
        return False
    return path.suffix.lower() in SUPPORTED_SUFFIXES


def _add(path: Path, collected: list[Path], seen: set[Path]) -> None:
    resolved = path.resolve()
    if resolved in seen:
        return
    seen.add(resolved)
    collected.append(path)
