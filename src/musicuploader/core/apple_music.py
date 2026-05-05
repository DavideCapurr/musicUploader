"""AppleScript bridge to the macOS Music app.

We shell out to `osascript` rather than embedding the script inline so the
.applescript files stay editable / lintable on their own and ship as bundle
resources in the packaged .app.
"""
from __future__ import annotations

import logging
import subprocess
from enum import Enum
from pathlib import Path

from ..paths import resources_dir

log = logging.getLogger(__name__)

ADD_SCRIPT = "add_to_music.applescript"
CHECK_SCRIPT = "check_music.applescript"


class AppleMusicError(RuntimeError):
    """Anything that goes wrong calling osascript / Music.app."""


class SetupState(str, Enum):
    OK = "ok"
    ICLOUD_OFF = "icloud_off"
    UNREACHABLE = "unreachable"


def add_to_library(path: Path) -> str:
    """Add `path` to the Music app library; return its database ID."""
    script = resources_dir() / ADD_SCRIPT
    if not script.exists():
        raise AppleMusicError(f"AppleScript missing: {script}")

    try:
        result = subprocess.run(
            ["osascript", str(script), str(path)],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    except FileNotFoundError as exc:
        raise AppleMusicError("osascript not found — is this macOS?") from exc
    except subprocess.TimeoutExpired as exc:
        raise AppleMusicError("Music.app didn't respond within 60s") from exc

    if result.returncode != 0:
        stderr = (result.stderr or "").strip()
        if "not authorized" in stderr.lower() or "1743" in stderr:
            raise AppleMusicError(
                "Automation permission denied. Enable it under "
                "System Settings → Privacy & Security → Automation → "
                "MusicUploader → Music."
            )
        raise AppleMusicError(stderr or f"osascript exit {result.returncode}")

    return result.stdout.strip()


def check_setup() -> SetupState:
    """Best-effort probe; safe to call on app start."""
    script = resources_dir() / CHECK_SCRIPT
    if not script.exists():
        return SetupState.UNREACHABLE

    try:
        result = subprocess.run(
            ["osascript", str(script)],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return SetupState.UNREACHABLE

    if result.returncode != 0:
        return SetupState.UNREACHABLE
    out = result.stdout.strip()
    if out == "icloud_off":
        return SetupState.ICLOUD_OFF
    if out == "ok":
        return SetupState.OK
    return SetupState.UNREACHABLE
