"""Plain dataclasses shared by the pipeline, GUI, and tests."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Optional
from uuid import uuid4


class JobStatus(str, Enum):
    QUEUED = "queued"
    DOWNLOADING = "downloading"
    TAGGING = "tagging"
    REVIEW = "review"          # waiting for the user to confirm/edit metadata
    IMPORTING = "importing"
    DONE = "done"
    FAILED = "failed"


@dataclass
class Track:
    """Result of a download (or local-file probe) ready for tagging + import."""

    path: Path
    title: str
    artist: str
    album: Optional[str] = None
    thumbnail_path: Optional[Path] = None
    source_url: Optional[str] = None


@dataclass
class Job:
    """A single user request: a URL to download, or a local MP3 to import."""

    source: str
    is_local_file: bool = False
    review_required: bool = False  # pause at REVIEW so the user can edit tags
    id: str = field(default_factory=lambda: uuid4().hex[:8])
    status: JobStatus = JobStatus.QUEUED
    progress: float = 0.0
    label: str = ""
    error: Optional[str] = None
    track: Optional[Track] = None

    def display_title(self) -> str:
        if self.track and self.track.title:
            return f"{self.track.artist} — {self.track.title}" if self.track.artist else self.track.title
        if self.label:
            return self.label
        return Path(self.source).name if self.is_local_file else self.source
