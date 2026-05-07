"""Main window — paste URL, drop files/folders, review queue, configure setup."""
from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPushButton,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..core.folder_scanner import scan_for_audio
from ..core.models import Job, JobStatus
from ..core.pipeline import JobQueue
from . import styles
from .edit_dialog import EditDialog
from .job_widget import JobWidget
from .search_dialog import SearchDialog
from .setup_dialog import SetupDialog

log = logging.getLogger(__name__)


class _DropZone(QFrame):
    """Card-shaped drop area; accepts MP3 files and folders."""

    paths_dropped = Signal(list)
    clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setObjectName("DropZone")
        self.setMinimumHeight(110)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(4)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        icon = QLabel("⬇")
        icon.setStyleSheet(
            f"color: {styles.TEXT_SECONDARY}; font-size: 26px; background: transparent;"
        )
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(icon)

        title = QLabel("Drop MP3 files or folders here")
        title.setStyleSheet(
            f"color: {styles.TEXT_PRIMARY}; font-size: 13px; font-weight: 500; "
            "background: transparent;"
        )
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        sub = QLabel("…or click to browse")
        sub.setObjectName("HintLabel")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(sub)

    def mousePressEvent(self, event) -> None:  # noqa: N802 (Qt convention)
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.setObjectName("DropZoneActive")
            self._refresh_style()
        else:
            event.ignore()

    def dragLeaveEvent(self, event) -> None:
        self.setObjectName("DropZone")
        self._refresh_style()
        super().dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        paths = [Path(url.toLocalFile()) for url in event.mimeData().urls() if url.toLocalFile()]
        if paths:
            self.paths_dropped.emit(paths)
        self.setObjectName("DropZone")
        self._refresh_style()

    def _refresh_style(self) -> None:
        # Force a re-evaluation of the QSS rule for the current objectName.
        self.style().unpolish(self)
        self.style().polish(self)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("MusicUploader")
        self.resize(620, 560)
        self.setStyleSheet(styles.SEQUOIA_QSS)

        self._jobs: dict[str, Job] = {}
        self._rows: dict[str, JobWidget] = {}

        self.queue = JobQueue(max_concurrent=2, parent=self)
        self.queue.signals.title_resolved.connect(self._on_title_resolved)
        self.queue.signals.status_changed.connect(self._on_status_changed)
        self.queue.signals.progress.connect(self._on_progress)
        self.queue.signals.failed.connect(self._on_failed)
        self.queue.signals.review_ready.connect(self._on_review_ready)

        self._build_ui()
        self._maybe_first_run_setup_check()

    # ── UI construction ──────────────────────────────────────────────

    def _build_ui(self) -> None:
        central = QWidget(self)
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        outer.setContentsMargins(20, 18, 20, 18)
        outer.setSpacing(14)

        # ── Header ──
        header = QHBoxLayout()
        title = QLabel("MusicUploader")
        title.setObjectName("TitleLabel")
        header.addWidget(title)
        header.addStretch(1)

        self._setup_btn = QToolButton()
        self._setup_btn.setText("Setup")
        self._setup_btn.setToolTip("Check and fix configuration")
        self._setup_btn.clicked.connect(self._open_setup)
        header.addWidget(self._setup_btn)
        outer.addLayout(header)

        subtitle = QLabel(
            "Paste a SoundCloud or YouTube URL, search SoundCloud, or drop "
            "MP3 files / folders. Tracks land in the Music app and sync to "
            "your iPhone via iCloud."
        )
        subtitle.setObjectName("SubtitleLabel")
        subtitle.setWordWrap(True)
        outer.addWidget(subtitle)

        # ── URL input row ──
        url_card = QFrame()
        url_card.setObjectName("Card")
        url_layout = QHBoxLayout(url_card)
        url_layout.setContentsMargins(10, 10, 10, 10)
        url_layout.setSpacing(8)
        self.url_field = QLineEdit()
        self.url_field.setPlaceholderText("Paste a SoundCloud or YouTube URL…")
        self.url_field.setStyleSheet("border: none; background: transparent;")
        self.url_field.returnPressed.connect(self._submit_url)
        search_btn = QPushButton("Search SoundCloud")
        search_btn.setToolTip("Search SoundCloud and pick tracks to add")
        search_btn.clicked.connect(self._open_search)
        add_btn = QPushButton("Add")
        add_btn.setObjectName("PrimaryButton")
        add_btn.clicked.connect(self._submit_url)
        url_layout.addWidget(self.url_field, 1)
        url_layout.addWidget(search_btn)
        url_layout.addWidget(add_btn)
        outer.addWidget(url_card)

        # ── Drop zone ──
        self.drop_zone = _DropZone()
        self.drop_zone.paths_dropped.connect(self._submit_paths)
        self.drop_zone.clicked.connect(self._pick_files)
        outer.addWidget(self.drop_zone)

        # ── Queue header ──
        queue_header = QHBoxLayout()
        queue_label = QLabel("QUEUE")
        queue_label.setObjectName("SectionLabel")
        queue_header.addWidget(queue_label)
        queue_header.addStretch(1)

        self._review_checkbox = QCheckBox("Review each track before adding")
        self._review_checkbox.setToolTip(
            "When on, every download pauses after tagging so you can edit "
            "the title, artist, album, and cover art before the track is "
            "added to Music."
        )
        queue_header.addWidget(self._review_checkbox)
        outer.addLayout(queue_header)

        # ── Job list ──
        self.job_list = QListWidget()
        self.job_list.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        self.job_list.setSpacing(2)
        self.job_list.setStyleSheet("QListWidget { background: transparent; border: none; }")
        outer.addWidget(self.job_list, 1)

        # ── Footer hint ──
        footer = QLabel(
            "Need an Apple Music subscription with Sync Library on. "
            "First run prompts for Automation permission for the Music app."
        )
        footer.setObjectName("HintLabel")
        footer.setWordWrap(True)
        outer.addWidget(footer)

    # ── First-run / setup check ──────────────────────────────────────

    def _maybe_first_run_setup_check(self) -> None:
        # The setup dialog itself runs the checks; we just decide whether to
        # nudge the user. Currently we always silently allow them to open it
        # via the toolbar — opening proactively only when something is broken.
        from ..core.setup_check import CheckStatus, run_all_checks

        try:
            checks = run_all_checks()
        except Exception:  # noqa: BLE001
            return
        if any(c.status is CheckStatus.FAIL for c in checks):
            self._open_setup()

    def _open_setup(self) -> None:
        SetupDialog(self).exec()

    def _open_search(self) -> None:
        dialog = SearchDialog(self)
        if dialog.exec() == SearchDialog.DialogCode.Accepted:
            for url in dialog.selected_urls():
                self._enqueue(Job(
                    source=url,
                    is_local_file=False,
                    review_required=self._review_checkbox.isChecked(),
                    label=url,
                ))

    # ── job submission ───────────────────────────────────────────────

    def _submit_url(self) -> None:
        text = self.url_field.text().strip()
        if not text:
            return
        self.url_field.clear()
        for url in text.split():
            self._enqueue(Job(
                source=url,
                is_local_file=False,
                review_required=self._review_checkbox.isChecked(),
                label=url,
            ))

    def _submit_paths(self, paths: list[Path]) -> None:
        files = scan_for_audio(paths)
        if not files:
            return
        for path in files:
            self._enqueue(Job(
                source=str(path),
                is_local_file=True,
                review_required=self._review_checkbox.isChecked(),
                label=path.name,
            ))

    def _pick_files(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Choose MP3 files",
            str(Path.home() / "Music"),
            "MP3 files (*.mp3)",
        )
        if paths:
            self._submit_paths([Path(p) for p in paths])

    def _enqueue(self, job: Job) -> None:
        self._jobs[job.id] = job

        widget = JobWidget(job.id, job.display_title())
        widget.edit_clicked.connect(self._open_editor)
        widget.add_clicked.connect(self._confirm_add)

        item = QListWidgetItem()
        item.setSizeHint(widget.sizeHint())
        self.job_list.insertItem(0, item)
        self.job_list.setItemWidget(item, widget)
        self._rows[job.id] = widget

        self.queue.submit(job)

    # ── review flow ──────────────────────────────────────────────────

    def _open_editor(self, job_id: str) -> None:
        job = self._jobs.get(job_id)
        if not job or not job.track:
            return
        dialog = EditDialog(job.track, self)
        if dialog.exec() == EditDialog.DialogCode.Accepted:
            # Update the row title with the new metadata and start importing.
            job.track = dialog.updated_track()
            row = self._rows.get(job_id)
            if row:
                row.set_title(job.display_title())
                row.set_cover(job.track.thumbnail_path)
            self.queue.import_now(job)

    def _confirm_add(self, job_id: str) -> None:
        job = self._jobs.get(job_id)
        if job:
            self.queue.import_now(job)

    # ── signal handlers ──────────────────────────────────────────────

    def _on_title_resolved(self, job_id: str, title: str) -> None:
        if row := self._rows.get(job_id):
            row.set_title(title)
        if (job := self._jobs.get(job_id)) and job.track:
            if row := self._rows.get(job_id):
                row.set_cover(job.track.thumbnail_path)

    def _on_status_changed(self, job_id: str, status: str) -> None:
        if row := self._rows.get(job_id):
            row.set_status(status)

    def _on_progress(self, job_id: str, fraction: float) -> None:
        if row := self._rows.get(job_id):
            row.set_progress(fraction)

    def _on_review_ready(self, job_id: str) -> None:
        # Refresh cover (now that tagging finished, thumbnail_path is set)
        if (job := self._jobs.get(job_id)) and job.track:
            if row := self._rows.get(job_id):
                row.set_cover(job.track.thumbnail_path)

    def _on_failed(self, job_id: str, message: str) -> None:
        if row := self._rows.get(job_id):
            row.set_error(message)
