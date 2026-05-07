"""SoundCloud search via yt-dlp.

Uses yt-dlp's `scsearchN:query` extractor so we don't need an API key. We ask
for `extract_flat=True` so the call returns lightweight metadata for each hit
without downloading anything.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import List, Optional

log = logging.getLogger(__name__)


class SearchError(RuntimeError):
    """Raised when yt-dlp cannot complete a search."""


@dataclass(frozen=True)
class SearchResult:
    url: str
    title: str
    uploader: Optional[str]
    duration: Optional[float]    # seconds
    thumbnail: Optional[str]     # remote URL

    def display_artist_title(self) -> str:
        if self.uploader:
            return f"{self.uploader} — {self.title}"
        return self.title

    def display_duration(self) -> str:
        if not self.duration:
            return ""
        total = int(self.duration)
        m, s = divmod(total, 60)
        return f"{m}:{s:02d}"


def search(query: str, *, limit: int = 15) -> List[SearchResult]:
    """Return up to `limit` SoundCloud hits for `query`.

    Network-bound; call from a worker thread, not the GUI thread.
    """
    query = query.strip()
    if not query:
        return []

    from yt_dlp import YoutubeDL
    from yt_dlp.utils import DownloadError as YTDLPError

    opts = {
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "skip_download": True,
        "extract_flat": True,
        "default_search": "scsearch",
    }

    target = f"scsearch{max(1, int(limit))}:{query}"
    try:
        with YoutubeDL(opts) as ydl:
            info = ydl.extract_info(target, download=False)
    except YTDLPError as exc:
        raise SearchError(str(exc)) from exc
    except Exception as exc:  # network / parse / etc.
        raise SearchError(f"{exc.__class__.__name__}: {exc}") from exc

    if not info or "entries" not in info:
        return []

    results: List[SearchResult] = []
    for entry in info["entries"]:
        if not entry:
            continue
        url = entry.get("url") or entry.get("webpage_url")
        if not url:
            continue
        results.append(SearchResult(
            url=url,
            title=entry.get("title") or url,
            uploader=entry.get("uploader") or entry.get("channel"),
            duration=entry.get("duration"),
            thumbnail=_pick_thumbnail(entry),
        ))
    return results


def _pick_thumbnail(entry: dict) -> Optional[str]:
    thumbs = entry.get("thumbnails") or []
    if thumbs:
        # yt-dlp orders thumbnails low→high resolution; pick a mid-size one.
        return thumbs[min(len(thumbs) - 1, len(thumbs) // 2)].get("url")
    return entry.get("thumbnail")
