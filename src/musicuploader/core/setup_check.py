"""Aggregate the environmental checks the app depends on.

Rendered by the Setup dialog so the user sees, at a glance, what's working
and what needs attention — and gets a one-click fix for each.
"""
from __future__ import annotations

import subprocess
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from ..paths import vendor_binary
from . import apple_music


class CheckStatus(str, Enum):
    OK = "ok"
    WARN = "warn"
    FAIL = "fail"


@dataclass
class Check:
    key: str
    title: str
    status: CheckStatus
    message: str
    # An optional shell command (or AppleScript URL) that opens the relevant
    # System Settings pane / Music settings. None = no automated fix.
    fix_label: Optional[str] = None
    fix_command: Optional[list[str]] = None


def run_all_checks() -> list[Check]:
    return [
        _check_ffmpeg(),
        _check_music_app(),
        _check_icloud(),
        _check_automation(),
    ]


def _check_ffmpeg() -> Check:
    path = vendor_binary("ffmpeg")
    if path:
        return Check(
            key="ffmpeg",
            title="ffmpeg",
            status=CheckStatus.OK,
            message=f"Found at {path}",
        )
    return Check(
        key="ffmpeg",
        title="ffmpeg",
        status=CheckStatus.FAIL,
        message="Not found. yt-dlp needs ffmpeg to convert audio to MP3.",
        fix_label="Install with Homebrew",
        fix_command=["open", "https://brew.sh"],
    )


def _check_music_app() -> Check:
    state = apple_music.check_setup()
    if state is apple_music.SetupState.UNREACHABLE:
        return Check(
            key="music",
            title="Music app",
            status=CheckStatus.FAIL,
            message="Music app is not reachable. Make sure it is installed and you are signed in.",
            fix_label="Open Music",
            fix_command=["open", "-a", "Music"],
        )
    return Check(
        key="music",
        title="Music app",
        status=CheckStatus.OK,
        message="Reachable",
    )


def _check_icloud() -> Check:
    state = apple_music.check_setup()
    if state is apple_music.SetupState.ICLOUD_OFF:
        return Check(
            key="icloud",
            title="iCloud Music Library",
            status=CheckStatus.WARN,
            message=(
                "Sync Library is OFF in Music. Tracks added by MusicUploader "
                "will stay on this Mac and not sync to your iPhone."
            ),
            fix_label="Open Music settings",
            fix_command=[
                "osascript",
                "-e",
                'tell application "Music" to activate',
                "-e",
                'tell application "System Events" to keystroke "," using command down',
            ],
        )
    if state is apple_music.SetupState.OK:
        return Check(
            key="icloud",
            title="iCloud Music Library",
            status=CheckStatus.OK,
            message="On — tracks will sync to your iPhone after upload.",
        )
    return Check(
        key="icloud",
        title="iCloud Music Library",
        status=CheckStatus.WARN,
        message="Status unknown. Open Music app to verify.",
        fix_label="Open Music",
        fix_command=["open", "-a", "Music"],
    )


def _check_automation() -> Check:
    """Probe whether macOS allows us to send AppleEvents to Music."""
    try:
        result = subprocess.run(
            [
                "osascript",
                "-e",
                'tell application "Music" to get name',
            ],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        return Check(
            key="automation",
            title="Automation permission",
            status=CheckStatus.FAIL,
            message=f"Cannot run osascript: {exc}",
        )

    if result.returncode == 0:
        return Check(
            key="automation",
            title="Automation permission",
            status=CheckStatus.OK,
            message="Granted",
        )

    stderr = (result.stderr or "").lower()
    if "not authorized" in stderr or "1743" in stderr:
        return Check(
            key="automation",
            title="Automation permission",
            status=CheckStatus.FAIL,
            message=(
                "Denied. Allow MusicUploader to control Music in System "
                "Settings → Privacy & Security → Automation."
            ),
            fix_label="Open System Settings",
            fix_command=[
                "open",
                "x-apple.systempreferences:com.apple.preference.security?Privacy_Automation",
            ],
        )

    return Check(
        key="automation",
        title="Automation permission",
        status=CheckStatus.WARN,
        message=(result.stderr or "").strip() or "Unknown error",
    )
