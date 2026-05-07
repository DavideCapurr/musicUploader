"""Dialog for editing track metadata before importing into Music."""
from __future__ import annotations

import shutil
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..core.models import Track
from ..paths import inbox_dir


class EditDialog(QDialog):
    """Lets the user adjust title / artist / album / cover before import."""

    def __init__(self, track: Track, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Edit track")
        self.setModal(True)
        self.resize(480, 280)
        self._track = track

        outer = QHBoxLayout(self)
        outer.setContentsMargins(20, 20, 20, 20)
        outer.setSpacing(18)

        # ── left: cover art ──
        left = QVBoxLayout()
        left.setSpacing(8)
        self._cover_label = QLabel()
        self._cover_label.setFixedSize(140, 140)
        self._cover_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._cover_label.setStyleSheet(
            "background-color: #F0F0F2; border-radius: 10px; color: #8E8E93;"
        )
        self._cover_label.setText("No cover")
        left.addWidget(self._cover_label)
        replace_btn = QPushButton("Replace cover…")
        replace_btn.clicked.connect(self._pick_cover)
        left.addWidget(replace_btn)
        left.addStretch(1)
        outer.addLayout(left)

        # ── right: form ──
        right = QVBoxLayout()
        right.setSpacing(10)

        form = QFormLayout()
        form.setSpacing(10)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self._title = QLineEdit(track.title)
        self._artist = QLineEdit(track.artist)
        self._album = QLineEdit(track.album or "")

        form.addRow("Title", self._title)
        form.addRow("Artist", self._artist)
        form.addRow("Album", self._album)
        right.addLayout(form)
        right.addStretch(1)

        # ── footer ──
        footer = QHBoxLayout()
        footer.addStretch(1)
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        save = QPushButton("Save & Add to Music")
        save.setObjectName("PrimaryButton")
        save.clicked.connect(self._save)
        footer.addWidget(cancel)
        footer.addWidget(save)
        right.addLayout(footer)

        outer.addLayout(right, 1)

        self._refresh_cover()

    # ── public ─────────────────────────────────────────────────────

    def updated_track(self) -> Track:
        return self._track

    # ── internals ──────────────────────────────────────────────────

    def _refresh_cover(self) -> None:
        if self._track.thumbnail_path and Path(self._track.thumbnail_path).exists():
            pix = QPixmap(str(self._track.thumbnail_path))
            if not pix.isNull():
                pix = pix.scaled(
                    140,
                    140,
                    Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    Qt.TransformationMode.SmoothTransformation,
                )
                self._cover_label.setPixmap(pix)
                self._cover_label.setText("")
                return
        self._cover_label.clear()
        self._cover_label.setText("No cover")

    def _pick_cover(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Choose cover image",
            "",
            "Images (*.png *.jpg *.jpeg *.webp)",
        )
        if not path:
            return
        # Copy chosen image into the inbox so the file lives next to the MP3
        # for the duration of tagging.
        src = Path(path)
        dest = inbox_dir() / f"{Path(self._track.path).stem}_cover{src.suffix.lower()}"
        shutil.copy2(src, dest)
        self._track.thumbnail_path = dest
        self._refresh_cover()

    def _save(self) -> None:
        title = self._title.text().strip() or self._track.title
        artist = self._artist.text().strip() or self._track.artist
        album = self._album.text().strip() or None
        self._track.title = title
        self._track.artist = artist
        self._track.album = album
        self.accept()
