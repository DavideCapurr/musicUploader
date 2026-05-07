"""yt-dlp wrapper.

Handles two cases:

1. URL inputs (SoundCloud, YouTube, anything yt-dlp supports) — fetch best
   audio, transcode to 192 kbps MP3 via ffmpeg, write thumbnail next to it.
2. Local file inputs — copy into the inbox so we never mutate the user's
   original file, then read existing tags so the tagger can fill in blanks.
"""
from __future__ import annotations

import logging
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

from mutagen import File as MutagenFile

from ..paths import inbox_dir, vendor_binary
from .models import Track

log = logging.getLogger(__name__)

ProgressCb = Callable[[float], None]


class DownloadError(RuntimeError):
    """Raised when yt-dlp cannot fetch the given URL or transcode fails."""


@dataclass
class _DLResult:
    path: Path
    info: dict


def download(
    source: str,
    *,
    is_local_file: bool = False,
    progress_cb: Optional[ProgressCb] = None,
) -> Track:
    """Resolve `source` to a tagged-ready MP3 sitting in the inbox."""
    if is_local_file:
        return _ingest_local(Path(source))

    result = _ytdlp_download(source, progress_cb)
    info = result.info
    return Track(
        path=result.path,
        title=info.get("track") or info.get("title") or result.path.stem,
        artist=info.get("artist") or info.get("uploader") or "Unknown Artist",
        album=info.get("album"),
        thumbnail_path=_pick_thumbnail(result.path),
        source_url=info.get("webpage_url") or source,
    )


def _ingest_local(src: Path) -> Track:
    if not src.exists():
        raise DownloadError(f"File not found: {src}")
    if src.suffix.lower() != ".mp3":
        raise DownloadError(f"Only MP3 files are supported, got {src.suffix}")

    dest = inbox_dir() / src.name
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.resolve() != src.resolve():
        shutil.copy2(src, dest)

    tags: dict = {}
    try:
        parsed = MutagenFile(dest, easy=True)
        if parsed:
            tags = dict(parsed)
    except Exception as exc:  # malformed MP3 still imports — Music will reject it later if truly broken
        log.debug("could not read tags from %s: %s", dest, exc)

    title = (tags.get("title") or [src.stem])[0]
    artist = (tags.get("artist") or ["Unknown Artist"])[0]
    album = (tags.get("album") or [None])[0]
    return Track(path=dest, title=title, artist=artist, album=album, source_url=None)


def _ytdlp_download(url: str, progress_cb: Optional[ProgressCb]) -> _DLResult:
    # yt_dlp is imported lazily so unit tests that mock this function don't
    # pay the import cost.
    from yt_dlp import YoutubeDL
    from yt_dlp.utils import DownloadError as YTDLPError

    inbox = inbox_dir()
    captured: dict = {}

    def hook(d: dict) -> None:
        if d.get("status") == "downloading" and progress_cb:
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            done = d.get("downloaded_bytes") or 0
            if total:
                progress_cb(min(1.0, done / total))
        elif d.get("status") == "finished":
            if progress_cb:
                progress_cb(1.0)

    opts = {
        "format": "bestaudio/best",
        "outtmpl": str(inbox / "%(uploader)s - %(title)s.%(ext)s"),
        "restrictfilenames": True,
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "writethumbnail": True,
        "progress_hooks": [hook],
        "postprocessors": [
            {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"},
            {"key": "FFmpegMetadata"},
            {"key": "EmbedThumbnail"},
        ],
    }
    # Pin yt-dlp to the ffmpeg we ship inside the .app bundle so users don't
    # need Homebrew. `ffmpeg_location` accepts the directory containing both
    # ffmpeg and ffprobe.
    ffmpeg = vendor_binary("ffmpeg")
    if ffmpeg:
        opts["ffmpeg_location"] = str(Path(ffmpeg).parent)

    try:
        with YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
    except YTDLPError as exc:
        raise DownloadError(str(exc)) from exc

    if info is None:
        raise DownloadError("yt-dlp returned no metadata")
    # If the URL was a playlist, yt-dlp gives us {entries: [...]}; we only
    # support single tracks for now and take the first entry.
    if "entries" in info and info["entries"]:
        info = info["entries"][0]
    captured.update(info)

    final_path = _resolve_final_mp3(inbox, info)
    if not final_path.exists():
        raise DownloadError(f"Expected MP3 not found at {final_path}")
    return _DLResult(path=final_path, info=captured)


def _resolve_final_mp3(inbox: Path, info: dict) -> Path:
    """yt-dlp writes the original ext, then ffmpeg post-processes to .mp3."""
    requested = info.get("requested_downloads") or []
    for entry in requested:
        path = entry.get("filepath") or entry.get("_filename")
        if path and path.endswith(".mp3"):
            return Path(path)
    # Fall back to swapping the extension on the pre-postprocess filename.
    raw = info.get("_filename") or info.get("filename")
    if raw:
        return Path(raw).with_suffix(".mp3")
    # Last resort: search inbox for a freshly-written MP3 matching the title.
    title = info.get("title", "")
    matches = sorted(inbox.glob("*.mp3"), key=lambda p: p.stat().st_mtime, reverse=True)
    for match in matches:
        if title and title.split()[0].lower() in match.name.lower():
            return match
    if matches:
        return matches[0]
    raise DownloadError("Could not locate downloaded MP3")


def _pick_thumbnail(mp3_path: Path) -> Optional[Path]:
    stem = mp3_path.with_suffix("")
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        candidate = stem.with_suffix(ext)
        if candidate.exists():
            return candidate
    return None
