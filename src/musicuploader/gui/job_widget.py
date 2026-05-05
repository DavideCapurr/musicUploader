"""One row in the job list — title, status text, progress bar."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..core.models import JobStatus

_STATUS_LABELS = {
    JobStatus.QUEUED.value: "Queued",
    JobStatus.DOWNLOADING.value: "Downloading…",
    JobStatus.TAGGING.value: "Tagging…",
    JobStatus.IMPORTING.value: "Adding to Music…",
    JobStatus.DONE.value: "Added — syncing to iPhone via iCloud",
    JobStatus.FAILED.value: "Failed",
}


class JobWidget(QWidget):
    def __init__(self, job_id: str, title: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.job_id = job_id

        self.title_label = QLabel(title)
        self.title_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.title_label.setWordWrap(True)
        font = self.title_label.font()
        font.setBold(True)
        self.title_label.setFont(font)

        self.status_label = QLabel(_STATUS_LABELS[JobStatus.QUEUED.value])
        self.status_label.setStyleSheet("color: #666;")

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(6)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(2)
        layout.addWidget(self.title_label)
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.status_label)
        row.addStretch(1)
        layout.addLayout(row)
        layout.addWidget(self.progress)

        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_title(self, title: str) -> None:
        self.title_label.setText(title)

    def set_status(self, status_value: str) -> None:
        self.status_label.setText(_STATUS_LABELS.get(status_value, status_value))
        if status_value == JobStatus.DONE.value:
            self.progress.setValue(100)
            self.status_label.setStyleSheet("color: #1a7f37;")
        elif status_value == JobStatus.FAILED.value:
            self.status_label.setStyleSheet("color: #b3261e;")
        else:
            self.status_label.setStyleSheet("color: #666;")

    def set_progress(self, fraction: float) -> None:
        self.progress.setValue(int(max(0.0, min(1.0, fraction)) * 100))

    def set_error(self, message: str) -> None:
        self.status_label.setText(f"Failed — {message}")
        self.status_label.setStyleSheet("color: #b3261e;")
