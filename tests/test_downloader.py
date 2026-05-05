"""Downloader unit tests — yt-dlp is mocked, no network required."""
from __future__ import annotations

import sys
import types
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from musicuploader.core import downloader
from musicuploader.core.downloader import DownloadError, download


def _stub_ytdlp_module(info: dict, mp3_path: Path) -> types.ModuleType:
    """Build a minimal `yt_dlp` stand-in importable as a real module."""
    mod = types.ModuleType("yt_dlp")
    utils_mod = types.ModuleType("yt_dlp.utils")

    class _DownloadError(Exception):
        pass

    utils_mod.DownloadError = _DownloadError

    class _YDL:
        def __init__(self, opts):
            self.opts = opts

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def extract_info(self, url, download=True):
            mp3_path.parent.mkdir(parents=True, exist_ok=True)
            mp3_path.write_bytes(b"\x00\x00")
            for hook in self.opts.get("progress_hooks", []):
                hook({"status": "finished"})
            return info

    mod.YoutubeDL = _YDL
    mod.utils = utils_mod
    return mod, utils_mod


def test_url_download_returns_track(tmp_path: Path) -> None:
    mp3_path = tmp_path / "Artist - Song.mp3"
    info = {
        "title": "Song",
        "track": "Song",
        "artist": "Artist",
        "uploader": "Artist",
        "album": None,
        "webpage_url": "https://soundcloud.com/x/song",
        "requested_downloads": [{"filepath": str(mp3_path)}],
    }
    yt_dlp, yt_utils = _stub_ytdlp_module(info, mp3_path)

    with patch.object(downloader, "inbox_dir", return_value=tmp_path), \
         patch.dict(sys.modules, {"yt_dlp": yt_dlp, "yt_dlp.utils": yt_utils}):
        track = download("https://soundcloud.com/x/song")

    assert track.path == mp3_path
    assert track.title == "Song"
    assert track.artist == "Artist"
    assert track.source_url == "https://soundcloud.com/x/song"


def test_url_download_propagates_ytdlp_failures(tmp_path: Path) -> None:
    yt_dlp = types.ModuleType("yt_dlp")
    yt_utils = types.ModuleType("yt_dlp.utils")

    class _DownloadError(Exception):
        pass

    yt_utils.DownloadError = _DownloadError

    class _YDL:
        def __init__(self, opts):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def extract_info(self, url, download=True):
            raise _DownloadError("404 Not Found")

    yt_dlp.YoutubeDL = _YDL
    yt_dlp.utils = yt_utils

    with patch.object(downloader, "inbox_dir", return_value=tmp_path), \
         patch.dict(sys.modules, {"yt_dlp": yt_dlp, "yt_dlp.utils": yt_utils}):
        with pytest.raises(DownloadError, match="404"):
            download("https://example.com/nope")


def test_local_file_ingest_copies_into_inbox(tmp_path: Path) -> None:
    pytest.importorskip("mutagen")
    src = tmp_path / "source" / "my song.mp3"
    src.parent.mkdir()
    # Minimal MP3 header so mutagen tolerates it.
    src.write_bytes(b"\xff\xfb\x10\xc4" + b"\x00" * 32)

    inbox = tmp_path / "inbox"
    with patch.object(downloader, "inbox_dir", return_value=inbox):
        track = download(str(src), is_local_file=True)

    assert track.path == inbox / "my song.mp3"
    assert track.path.exists()
    assert src.exists(), "source file should not be moved"


def test_local_file_rejects_non_mp3(tmp_path: Path) -> None:
    src = tmp_path / "song.wav"
    src.write_bytes(b"")
    with pytest.raises(DownloadError, match="Only MP3"):
        download(str(src), is_local_file=True)


def test_local_file_missing(tmp_path: Path) -> None:
    with pytest.raises(DownloadError, match="not found"):
        download(str(tmp_path / "ghost.mp3"), is_local_file=True)
