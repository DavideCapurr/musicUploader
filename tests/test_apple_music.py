"""Mock-driven tests for the AppleScript bridge."""
from __future__ import annotations

import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

from musicuploader.core import apple_music
from musicuploader.core.apple_music import (
    AppleMusicError,
    SetupState,
    add_to_library,
    check_setup,
)


def _completed(returncode: int, stdout: str = "", stderr: str = "") -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess(args=["osascript"], returncode=returncode, stdout=stdout, stderr=stderr)


def test_add_to_library_returns_db_id(tmp_path: Path) -> None:
    fake = tmp_path / "track.mp3"
    fake.write_bytes(b"\x00")
    # Make resources_dir() resolve to a folder where the script "exists".
    with patch.object(apple_music, "resources_dir", return_value=tmp_path):
        (tmp_path / apple_music.ADD_SCRIPT).write_text("-- stub")
        with patch.object(subprocess, "run", return_value=_completed(0, stdout="12345\n")) as run:
            db_id = add_to_library(fake)

    assert db_id == "12345"
    assert run.call_args.args[0][0] == "osascript"


def test_add_to_library_translates_permission_error(tmp_path: Path) -> None:
    fake = tmp_path / "track.mp3"
    fake.write_bytes(b"\x00")
    with patch.object(apple_music, "resources_dir", return_value=tmp_path):
        (tmp_path / apple_music.ADD_SCRIPT).write_text("-- stub")
        err = "execution error: Not authorized to send Apple events to Music. (-1743)"
        with patch.object(subprocess, "run", return_value=_completed(1, stderr=err)):
            with pytest.raises(AppleMusicError, match="Automation permission"):
                add_to_library(fake)


def test_add_to_library_missing_script(tmp_path: Path) -> None:
    fake = tmp_path / "track.mp3"
    fake.write_bytes(b"\x00")
    with patch.object(apple_music, "resources_dir", return_value=tmp_path / "nope"):
        with pytest.raises(AppleMusicError, match="missing"):
            add_to_library(fake)


def test_check_setup_ok(tmp_path: Path) -> None:
    with patch.object(apple_music, "resources_dir", return_value=tmp_path):
        (tmp_path / apple_music.CHECK_SCRIPT).write_text("-- stub")
        with patch.object(subprocess, "run", return_value=_completed(0, stdout="ok\n")):
            assert check_setup() is SetupState.OK


def test_check_setup_icloud_off(tmp_path: Path) -> None:
    with patch.object(apple_music, "resources_dir", return_value=tmp_path):
        (tmp_path / apple_music.CHECK_SCRIPT).write_text("-- stub")
        with patch.object(subprocess, "run", return_value=_completed(0, stdout="icloud_off\n")):
            assert check_setup() is SetupState.ICLOUD_OFF


def test_check_setup_unreachable_when_osascript_missing(tmp_path: Path) -> None:
    with patch.object(apple_music, "resources_dir", return_value=tmp_path):
        (tmp_path / apple_music.CHECK_SCRIPT).write_text("-- stub")
        with patch.object(subprocess, "run", side_effect=FileNotFoundError()):
            assert check_setup() is SetupState.UNREACHABLE
