"""Setup status panel — shows what's wired up correctly and what isn't."""
from __future__ import annotations

import subprocess

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ..core.setup_check import Check, CheckStatus, run_all_checks
from . import styles


_ICON_FOR_STATUS = {
    CheckStatus.OK: ("✓", styles.SUCCESS),
    CheckStatus.WARN: ("!", styles.WARNING),
    CheckStatus.FAIL: ("✕", styles.ERROR),
}


class SetupDialog(QDialog):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Setup status")
        self.setModal(True)
        self.resize(520, 480)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 20, 20, 20)
        outer.setSpacing(14)

        title = QLabel("Setup status")
        title.setObjectName("TitleLabel")
        outer.addWidget(title)

        subtitle = QLabel(
            "MusicUploader needs a few things on your Mac to work correctly. "
            "If anything below is red or yellow, click the action to fix it."
        )
        subtitle.setObjectName("SubtitleLabel")
        subtitle.setWordWrap(True)
        outer.addWidget(subtitle)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._content = QWidget()
        self._content_layout = QVBoxLayout(self._content)
        self._content_layout.setContentsMargins(0, 0, 0, 0)
        self._content_layout.setSpacing(10)
        self._scroll.setWidget(self._content)
        outer.addWidget(self._scroll, 1)

        bottom = QHBoxLayout()
        refresh = QPushButton("Refresh")
        refresh.clicked.connect(self._reload)
        close_btn = QPushButton("Close")
        close_btn.setObjectName("PrimaryButton")
        close_btn.clicked.connect(self.accept)
        bottom.addWidget(refresh)
        bottom.addStretch(1)
        bottom.addWidget(close_btn)
        outer.addLayout(bottom)

        self._reload()

    def _reload(self) -> None:
        # clear
        while self._content_layout.count():
            child = self._content_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        for check in run_all_checks():
            self._content_layout.addWidget(_CheckCard(check))
        self._content_layout.addStretch(1)


class _CheckCard(QFrame):
    def __init__(self, check: Check, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        self._check = check

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(6)

        header = QHBoxLayout()
        icon_text, color = _ICON_FOR_STATUS[check.status]
        icon = QLabel(icon_text)
        icon.setFixedWidth(20)
        icon.setStyleSheet(f"color: {color}; font-weight: 700; font-size: 15px;")
        title = QLabel(check.title)
        title.setStyleSheet("font-weight: 600; font-size: 14px;")
        header.addWidget(icon)
        header.addWidget(title)
        header.addStretch(1)
        layout.addLayout(header)

        msg = QLabel(check.message)
        msg.setObjectName("SubtitleLabel")
        msg.setWordWrap(True)
        layout.addWidget(msg)

        if check.fix_label and check.fix_command:
            row = QHBoxLayout()
            row.addStretch(1)
            btn = QPushButton(check.fix_label)
            btn.setObjectName("GhostButton")
            btn.clicked.connect(self._run_fix)
            row.addWidget(btn)
            layout.addLayout(row)

    def _run_fix(self) -> None:
        if self._check.fix_command:
            subprocess.Popen(self._check.fix_command)
