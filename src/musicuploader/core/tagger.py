"""ID3 tagging via mutagen.

yt-dlp's `FFmpegMetadata` + `EmbedThumbnail` post-processors already write
basic tags. This pass tops them up with a consistent ID3v2.4 set, embeds the
cover art if it isn't already there, and stamps the source URL into a `COMM`
frame so you can trace where each track came from later.

For user-supplied MP3s we *only fill blanks* — we never overwrite existing
non-empty tags.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

from mutagen.id3 import APIC, COMM, ID3, ID3NoHeaderError, TALB, TIT2, TPE1

from .models import Track

log = logging.getLogger(__name__)

_SOURCE_COMMENT_DESC = "MusicUploaderSource"


def apply_tags(track: Track) -> None:
    """Write/merge ID3v2.4 tags on `track.path`."""
    path = track.path
    try:
        tags = ID3(path)
    except ID3NoHeaderError:
        tags = ID3()

    _set_if_blank(tags, TIT2, track.title)
    _set_if_blank(tags, TPE1, track.artist)
    if track.album:
        _set_if_blank(tags, TALB, track.album)

    if track.thumbnail_path:
        _ensure_cover_art(tags, track.thumbnail_path)

    if track.source_url:
        _set_source_comment(tags, track.source_url)

    tags.save(path, v2_version=4)


def _set_if_blank(tags: ID3, frame_cls, value: str) -> None:
    key = frame_cls.__name__
    existing = tags.get(key)
    if existing and any(str(t).strip() for t in existing.text):
        return
    tags.add(frame_cls(encoding=3, text=value))


def _ensure_cover_art(tags: ID3, image_path: Path) -> None:
    if tags.getall("APIC"):
        return
    mime = _mime_for(image_path)
    if mime is None:
        log.debug("skipping unsupported cover-art format: %s", image_path)
        return
    data = image_path.read_bytes()
    tags.add(APIC(encoding=3, mime=mime, type=3, desc="Cover", data=data))


def _set_source_comment(tags: ID3, url: str) -> None:
    for frame in tags.getall("COMM"):
        if frame.desc == _SOURCE_COMMENT_DESC:
            return  # already stamped
    tags.add(COMM(encoding=3, lang="eng", desc=_SOURCE_COMMENT_DESC, text=url))


def _mime_for(image_path: Path) -> Optional[str]:
    suffix = image_path.suffix.lower()
    if suffix in (".jpg", ".jpeg"):
        return "image/jpeg"
    if suffix == ".png":
        return "image/png"
    return None
