"""Main window: paste-URL field + drop zone + job log."""
from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..core.apple_music import SetupState, check_setup
from ..core.models import Job
from ..core.pipeline import JobQueue
from .job_widget import JobWidget

log = logging.getLogger(__name__)


class _DropZone(QFrame):
    """Styled frame that accepts dropped MP3 files."""

    files_dropped = Signal(list)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setMinimumHeight(80)
        self.setStyleSheet(
            "QFrame { border: 2px dashed #b0b0b0; border-radius: 8px; "
            "background: #fafafa; }"
        )
        label = QLabel("Drop MP3 files here")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setStyleSheet("border: none; color: #888;")
        layout = QVBoxLayout(self)
        layout.addWidget(label)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls() and any(
            url.toLocalFile().lower().endswith(".mp3") for url in event.mimeData().urls()
        ):
            event.acceptProposedAction()
            self.setStyleSheet(
                "QFrame { border: 2px dashed #007aff; border-radius: 8px; "
                "background: #eef5ff; }"
            )
        else:
            event.ignore()

    def dragLeaveEvent(self, event) -> None:
        self.setStyleSheet(
            "QFrame { border: 2px dashed #b0b0b0; border-radius: 8px; "
            "background: #fafafa; }"
        )
        super().dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        paths = [
            Path(url.toLocalFile())
            for url in event.mimeData().urls()
            if url.toLocalFile().lower().endswith(".mp3")
        ]
        if paths:
            self.files_dropped.emit(paths)
        self.dragLeaveEvent(event)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("MusicUploader")
        self.resize(540, 460)

        self.queue = JobQueue(max_concurrent=2, parent=self)
        self.queue.signals.title_resolved.connect(self._on_title_resolved)
        self.queue.signals.status_changed.connect(self._on_status_changed)
        self.queue.signals.progress.connect(self._on_progress)
        self.queue.signals.failed.connect(self._on_failed)

        self._rows: dict[str, JobWidget] = {}

        self._build_ui()
        self._maybe_warn_about_setup()

    # ── UI construction ──────────────────────────────────────────────

    def _build_ui(self) -> None:
        central = QWidget(self)
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        url_row = QHBoxLayout()
        self.url_field = QLineEdit()
        self.url_field.setPlaceholderText("Paste a SoundCloud or YouTube URL…")
        self.url_field.returnPressed.connect(self._submit_url)
        add_btn = QPushButton("Add")
        add_btn.clicked.connect(self._submit_url)
        url_row.addWidget(self.url_field, 1)
        url_row.addWidget(add_btn)
        layout.addLayout(url_row)

        self.drop_zone = _DropZone()
        self.drop_zone.files_dropped.connect(self._submit_files)
        layout.addWidget(self.drop_zone)

        self.job_list = QListWidget()
        self.job_list.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        self.job_list.setStyleSheet("QListWidget { border: 1px solid #e0e0e0; border-radius: 6px; }")
        layout.addWidget(self.job_list, 1)

        hint = QLabel(
            "Tracks land in the macOS Music app and sync to your iPhone via "
            "iCloud Music Library (Apple Music subscription required)."
        )
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #888; font-size: 11px;")
        layout.addWidget(hint)

    def _maybe_warn_about_setup(self) -> None:
        state = check_setup()
        if state is SetupState.ICLOUD_OFF:
            QMessageBox.information(
                self,
                "Turn on Sync Library",
                "iCloud Music Library is off in the Music app, so tracks "
                "added by MusicUploader won't sync to your iPhone.\n\n"
                "Open Music → Settings → General and enable “Sync Library”, "
                "then do the same on your iPhone (Settings → Apps → Music).",
            )
        elif state is SetupState.UNREACHABLE:
            log.info("Music.app setup probe inconclusive — continuing anyway")

    # ── job submission ───────────────────────────────────────────────

    def _submit_url(self) -> None:
        text = self.url_field.text().strip()
        if not text:
            return
        self.url_field.clear()
        # Allow pasting multiple URLs separated by whitespace / newlines.
        for url in text.split():
            self._enqueue(Job(source=url, is_local_file=False, label=url))

    def _submit_files(self, paths: list[Path]) -> None:
        for path in paths:
            self._enqueue(Job(source=str(path), is_local_file=True, label=path.name))

    def _enqueue(self, job: Job) -> None:
        widget = JobWidget(job.id, job.display_title())
        item = QListWidgetItem()
        item.setSizeHint(widget.sizeHint())
        self.job_list.insertItem(0, item)
        self.job_list.setItemWidget(item, widget)
        self._rows[job.id] = widget
        self.queue.submit(job)

    # ── signal handlers ──────────────────────────────────────────────

    def _on_title_resolved(self, job_id: str, title: str) -> None:
        if row := self._rows.get(job_id):
            row.set_title(title)

    def _on_status_changed(self, job_id: str, status: str) -> None:
        if row := self._rows.get(job_id):
            row.set_status(status)

    def _on_progress(self, job_id: str, fraction: float) -> None:
        if row := self._rows.get(job_id):
            row.set_progress(fraction)

    def _on_failed(self, job_id: str, message: str) -> None:
        if row := self._rows.get(job_id):
            row.set_error(message)
