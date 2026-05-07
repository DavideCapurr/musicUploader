"""One row in the job list — cover + title + status + progress + actions."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..core.models import JobStatus
from . import styles


_STATUS_LABELS = {
    JobStatus.QUEUED.value: ("Queued", styles.TEXT_SECONDARY),
    JobStatus.DOWNLOADING.value: ("Downloading…", styles.TEXT_SECONDARY),
    JobStatus.TAGGING.value: ("Writing tags…", styles.TEXT_SECONDARY),
    JobStatus.REVIEW.value: ("Ready to review", styles.WARNING),
    JobStatus.IMPORTING.value: ("Adding to Music…", styles.TEXT_SECONDARY),
    JobStatus.DONE.value: ("Added • will sync to iPhone shortly", styles.SUCCESS),
    JobStatus.FAILED.value: ("Failed", styles.ERROR),
}


class JobWidget(QFrame):
    edit_clicked = Signal(str)   # job.id
    add_clicked = Signal(str)    # job.id

    def __init__(self, job_id: str, title: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("JobRow")
        self.job_id = job_id

        outer = QHBoxLayout(self)
        outer.setContentsMargins(12, 10, 12, 10)
        outer.setSpacing(12)

        self._cover = QLabel()
        self._cover.setFixedSize(48, 48)
        self._cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._cover.setStyleSheet(
            "background-color: #F0F0F2; border-radius: 8px; color: #8E8E93;"
        )
        self._cover.setText("♪")
        outer.addWidget(self._cover)

        center = QVBoxLayout()
        center.setSpacing(2)

        self._title_label = QLabel(title)
        self._title_label.setStyleSheet("font-weight: 600; font-size: 13px; background: transparent;")
        self._title_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self._title_label.setWordWrap(False)
        self._title_label.setMaximumWidth(360)
        center.addWidget(self._title_label)

        self._status_label = QLabel(_STATUS_LABELS[JobStatus.QUEUED.value][0])
        self._status_label.setStyleSheet(f"color: {styles.TEXT_SECONDARY}; font-size: 11px; background: transparent;")
        center.addWidget(self._status_label)

        self._progress = QProgressBar()
        self._progress.setRange(0, 100)
        self._progress.setValue(0)
        self._progress.setTextVisible(False)
        self._progress.setFixedHeight(4)
        center.addWidget(self._progress)

        outer.addLayout(center, 1)

        # Right-side action area: Edit + Add when in REVIEW state.
        self._action_box = QWidget()
        action_layout = QHBoxLayout(self._action_box)
        action_layout.setContentsMargins(0, 0, 0, 0)
        action_layout.setSpacing(6)

        self._edit_btn = QPushButton("Edit")
        self._edit_btn.setObjectName("GhostButton")
        self._edit_btn.clicked.connect(lambda: self.edit_clicked.emit(self.job_id))
        action_layout.addWidget(self._edit_btn)

        self._add_btn = QPushButton("Add")
        self._add_btn.setObjectName("PrimaryButton")
        self._add_btn.clicked.connect(lambda: self.add_clicked.emit(self.job_id))
        action_layout.addWidget(self._add_btn)

        outer.addWidget(self._action_box)
        self._action_box.setVisible(False)

        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMinimumHeight(72)

    # ── public ─────────────────────────────────────────────────────

    def set_title(self, title: str) -> None:
        # Truncate long titles cleanly
        if len(title) > 70:
            title = title[:67] + "…"
        self._title_label.setText(title)

    def set_status(self, status_value: str) -> None:
        text, color = _STATUS_LABELS.get(status_value, (status_value, styles.TEXT_SECONDARY))
        self._status_label.setText(text)
        self._status_label.setStyleSheet(
            f"color: {color}; font-size: 11px; background: transparent;"
        )

        if status_value == JobStatus.DONE.value:
            self._progress.setValue(100)
            self._progress.setVisible(False)
        elif status_value == JobStatus.FAILED.value:
            self._progress.setVisible(False)

        # Show action buttons only in REVIEW state
        self._action_box.setVisible(status_value == JobStatus.REVIEW.value)

    def set_progress(self, fraction: float) -> None:
        self._progress.setValue(int(max(0.0, min(1.0, fraction)) * 100))

    def set_error(self, message: str) -> None:
        # Keep error messages short; full text appears in tooltip.
        short = message.splitlines()[0]
        if len(short) > 80:
            short = short[:77] + "…"
        self._status_label.setText(f"Failed — {short}")
        self._status_label.setStyleSheet(
            f"color: {styles.ERROR}; font-size: 11px; background: transparent;"
        )
        self.setToolTip(message)
        self._progress.setVisible(False)
        self._action_box.setVisible(False)

    def set_cover(self, image_path: Optional[Path]) -> None:
        if image_path and Path(image_path).exists():
            pix = QPixmap(str(image_path))
            if not pix.isNull():
                pix = pix.scaled(
                    48,
                    48,
                    Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    Qt.TransformationMode.SmoothTransformation,
                )
                self._cover.setPixmap(pix)
                self._cover.setText("")
                return
        self._cover.clear()
        self._cover.setText("♪")
