"""Job queue and state machine.

The GUI thread enqueues jobs; a small `QThreadPool` processes them off the
UI thread. Each stage emits Qt signals that the GUI can wire to a row in the
job list. Errors are caught per-job — a single failing URL never breaks the
queue.

When a job has `review_required = True`, the worker stops at the REVIEW
state after tagging. The GUI then presents an editor; on confirmation the
GUI calls `JobQueue.import_now(job)` which schedules the import phase as a
new runnable.
"""
from __future__ import annotations

import logging
import traceback
from typing import Optional

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal

from .apple_music import AppleMusicError, add_to_library
from .downloader import DownloadError, download
from .models import Job, JobStatus
from .tagger import apply_tags

log = logging.getLogger(__name__)


class JobSignals(QObject):
    """Signals emitted by the worker; consumed by the main window."""

    started = Signal(str)               # job.id
    status_changed = Signal(str, str)   # job.id, JobStatus.value
    progress = Signal(str, float)       # job.id, 0..1
    title_resolved = Signal(str, str)   # job.id, display title
    review_ready = Signal(str)          # job.id — paused awaiting user input
    finished = Signal(str)              # job.id
    failed = Signal(str, str)           # job.id, error message


class _DownloadTagRunnable(QRunnable):
    """Phase 1: download (or ingest) → tag. Optionally hands off to phase 2."""

    def __init__(self, job: Job, signals: JobSignals, queue: "JobQueue") -> None:
        super().__init__()
        self.job = job
        self.signals = signals
        self.queue = queue

    def _set_status(self, status: JobStatus) -> None:
        self.job.status = status
        self.signals.status_changed.emit(self.job.id, status.value)

    def _on_download_progress(self, fraction: float) -> None:
        self.job.progress = fraction
        self.signals.progress.emit(self.job.id, fraction)

    def run(self) -> None:  # noqa: D401 — QRunnable contract
        job = self.job
        try:
            self.signals.started.emit(job.id)

            self._set_status(JobStatus.DOWNLOADING)
            track = download(
                job.source,
                is_local_file=job.is_local_file,
                progress_cb=self._on_download_progress,
            )
            job.track = track
            self.signals.title_resolved.emit(job.id, job.display_title())

            self._set_status(JobStatus.TAGGING)
            apply_tags(track)

            if job.review_required:
                self._set_status(JobStatus.REVIEW)
                self.signals.review_ready.emit(job.id)
                return  # main thread will call queue.import_now() later

            _run_import(job, self.signals)

        except (DownloadError, AppleMusicError) as exc:
            log.warning("job %s failed: %s", job.id, exc)
            job.error = str(exc)
            self._set_status(JobStatus.FAILED)
            self.signals.failed.emit(job.id, str(exc))
        except Exception as exc:  # last-resort safety net
            log.exception("job %s crashed", job.id)
            job.error = f"{exc.__class__.__name__}: {exc}"
            self._set_status(JobStatus.FAILED)
            self.signals.failed.emit(job.id, job.error)
            log.debug("traceback:\n%s", traceback.format_exc())


class _ImportRunnable(QRunnable):
    """Phase 2: re-tag (in case the user edited) and add to Music."""

    def __init__(self, job: Job, signals: JobSignals) -> None:
        super().__init__()
        self.job = job
        self.signals = signals

    def run(self) -> None:
        job = self.job
        try:
            if job.track is None:
                raise AppleMusicError("Track has not been downloaded yet")
            # The user may have edited title/artist/album/cover in the review
            # dialog. Re-apply tags with overwrite to force the new values.
            job.status = JobStatus.TAGGING
            self.signals.status_changed.emit(job.id, JobStatus.TAGGING.value)
            apply_tags(job.track, overwrite=True)
            _run_import(job, self.signals)
        except (DownloadError, AppleMusicError) as exc:
            log.warning("job %s import failed: %s", job.id, exc)
            job.error = str(exc)
            job.status = JobStatus.FAILED
            self.signals.status_changed.emit(job.id, JobStatus.FAILED.value)
            self.signals.failed.emit(job.id, str(exc))
        except Exception as exc:
            log.exception("job %s import crashed", job.id)
            job.error = f"{exc.__class__.__name__}: {exc}"
            job.status = JobStatus.FAILED
            self.signals.status_changed.emit(job.id, JobStatus.FAILED.value)
            self.signals.failed.emit(job.id, job.error)


def _run_import(job: Job, signals: JobSignals) -> None:
    job.status = JobStatus.IMPORTING
    signals.status_changed.emit(job.id, JobStatus.IMPORTING.value)
    add_to_library(job.track.path)  # type: ignore[union-attr]
    job.status = JobStatus.DONE
    signals.status_changed.emit(job.id, JobStatus.DONE.value)
    signals.finished.emit(job.id)


class JobQueue(QObject):
    """Owns the QThreadPool and exposes a single signal namespace to the GUI."""

    def __init__(self, max_concurrent: int = 2, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self.signals = JobSignals()
        self._pool = QThreadPool(self)
        self._pool.setMaxThreadCount(max_concurrent)

    def submit(self, job: Job) -> None:
        self._pool.start(_DownloadTagRunnable(job, self.signals, self))

    def import_now(self, job: Job) -> None:
        """Resume a job that is paused in REVIEW."""
        self._pool.start(_ImportRunnable(job, self.signals))

    def wait_for_done(self, msecs: int = -1) -> bool:
        """Block until all jobs finish. Used by tests."""
        return self._pool.waitForDone(msecs)
