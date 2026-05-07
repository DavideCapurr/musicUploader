"""Folder scanner: recursive MP3 discovery with hidden-file filtering."""
from __future__ import annotations

from pathlib import Path

from musicuploader.core.folder_scanner import scan_for_audio


def test_finds_mp3s_in_nested_folders(tmp_path: Path) -> None:
    (tmp_path / "a.mp3").write_bytes(b"")
    nested = tmp_path / "subdir" / "deeper"
    nested.mkdir(parents=True)
    (nested / "b.mp3").write_bytes(b"")

    found = scan_for_audio([tmp_path])
    names = sorted(p.name for p in found)
    assert names == ["a.mp3", "b.mp3"]


def test_skips_hidden_and_macos_metadata(tmp_path: Path) -> None:
    (tmp_path / ".hidden.mp3").write_bytes(b"")
    (tmp_path / "._track.mp3").write_bytes(b"")
    (tmp_path / "real.mp3").write_bytes(b"")

    found = scan_for_audio([tmp_path])
    assert [p.name for p in found] == ["real.mp3"]


def test_ignores_non_mp3(tmp_path: Path) -> None:
    (tmp_path / "song.wav").write_bytes(b"")
    (tmp_path / "doc.txt").write_text("x")
    (tmp_path / "song.mp3").write_bytes(b"")

    found = scan_for_audio([tmp_path])
    assert [p.name for p in found] == ["song.mp3"]


def test_accepts_mixed_files_and_folders(tmp_path: Path) -> None:
    file = tmp_path / "loose.mp3"
    file.write_bytes(b"")
    folder = tmp_path / "album"
    folder.mkdir()
    (folder / "track.mp3").write_bytes(b"")

    found = scan_for_audio([file, folder])
    assert sorted(p.name for p in found) == ["loose.mp3", "track.mp3"]


def test_deduplicates(tmp_path: Path) -> None:
    file = tmp_path / "song.mp3"
    file.write_bytes(b"")

    found = scan_for_audio([file, tmp_path, file])
    assert len(found) == 1
