"""Dialog for searching SoundCloud and selecting tracks to enqueue.

The actual search runs on a worker thread (via QThreadPool) so the GUI stays
responsive while yt-dlp talks to SoundCloud. Selected results are returned as
a list of URLs that the caller enqueues exactly like a manually pasted URL.
"""
from __future__ import annotations

import logging
from typing import List

from PySide6.QtCore import QObject, QRunnable, Qt, QThreadPool, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..core.soundcloud_search import SearchError, SearchResult, search

log = logging.getLogger(__name__)


class _SearchSignals(QObject):
    finished = Signal(list)        # List[SearchResult]
    failed = Signal(str)


class _SearchRunnable(QRunnable):
    def __init__(self, query: str, limit: int, signals: _SearchSignals) -> None:
        super().__init__()
        self._query = query
        self._limit = limit
        self._signals = signals

    def run(self) -> None:
        try:
            results = search(self._query, limit=self._limit)
            self._signals.finished.emit(results)
        except SearchError as exc:
            self._signals.failed.emit(str(exc))
        except Exception as exc:  # noqa: BLE001 — last-resort safety net
            log.exception("search crashed")
            self._signals.failed.emit(f"{exc.__class__.__name__}: {exc}")


class SearchDialog(QDialog):
    """Modal dialog: type a query → pick tracks → returns the chosen URLs."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Search SoundCloud")
        self.setModal(True)
        self.resize(560, 460)

        self._pool = QThreadPool.globalInstance()
        self._selected_urls: List[str] = []
        self._results: List[SearchResult] = []

        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 20, 20, 20)
        outer.setSpacing(12)

        # ── query row ──
        query_row = QHBoxLayout()
        query_row.setSpacing(8)
        self._query_field = QLineEdit()
        self._query_field.setPlaceholderText("Search SoundCloud — artist, track, or both…")
        self._query_field.returnPressed.connect(self._start_search)
        self._search_btn = QPushButton("Search")
        self._search_btn.setObjectName("PrimaryButton")
        self._search_btn.clicked.connect(self._start_search)
        query_row.addWidget(self._query_field, 1)
        query_row.addWidget(self._search_btn)
        outer.addLayout(query_row)

        # ── status / hint ──
        self._status = QLabel("Type a query and press Search.")
        self._status.setObjectName("HintLabel")
        outer.addWidget(self._status)

        # ── results list ──
        self._results_list = QListWidget()
        self._results_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self._results_list.setAlternatingRowColors(False)
        self._results_list.setStyleSheet(
            "QListWidget { background: white; border: 1px solid #E5E5EA; "
            "border-radius: 8px; } "
            "QListWidget::item { padding: 8px 10px; border-bottom: 1px solid #F2F2F4; } "
            "QListWidget::item:selected { background-color: #E8F1FF; color: #1D1D1F; }"
        )
        self._results_list.itemDoubleClicked.connect(self._accept_double_click)
        outer.addWidget(self._results_list, 1)

        # ── footer ──
        footer = QHBoxLayout()
        footer.addStretch(1)
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        self._add_btn = QPushButton("Add selected")
        self._add_btn.setObjectName("PrimaryButton")
        self._add_btn.setEnabled(False)
        self._add_btn.clicked.connect(self._accept_selection)
        footer.addWidget(cancel)
        footer.addWidget(self._add_btn)
        outer.addLayout(footer)

        self._results_list.itemSelectionChanged.connect(self._refresh_add_state)

    # ── public ─────────────────────────────────────────────────────

    def selected_urls(self) -> List[str]:
        return list(self._selected_urls)

    # ── search flow ────────────────────────────────────────────────

    def _start_search(self) -> None:
        query = self._query_field.text().strip()
        if not query:
            return

        self._results = []
        self._results_list.clear()
        self._refresh_add_state()
        self._search_btn.setEnabled(False)
        self._status.setText(f"Searching SoundCloud for “{query}”…")

        signals = _SearchSignals()
        signals.finished.connect(self._on_search_finished)
        signals.failed.connect(self._on_search_failed)
        # Keep a reference so the QObject isn't garbage-collected before its
        # signal fires across threads.
        self._signals = signals
        self._pool.start(_SearchRunnable(query, 20, signals))

    def _on_search_finished(self, results: List[SearchResult]) -> None:
        self._search_btn.setEnabled(True)
        self._results = results
        if not results:
            self._status.setText("No results.")
            return
        self._status.setText(f"{len(results)} result(s). Select one or more, then Add.")
        for r in results:
            text = r.display_artist_title()
            duration = r.display_duration()
            if duration:
                text = f"{text}   ·   {duration}"
            item = QListWidgetItem(text)
            item.setToolTip(r.url)
            item.setData(Qt.ItemDataRole.UserRole, r.url)
            self._results_list.addItem(item)

    def _on_search_failed(self, message: str) -> None:
        self._search_btn.setEnabled(True)
        self._status.setText(f"Search failed: {message}")

    # ── selection / accept ─────────────────────────────────────────

    def _refresh_add_state(self) -> None:
        self._add_btn.setEnabled(bool(self._results_list.selectedItems()))

    def _accept_double_click(self, item: QListWidgetItem) -> None:
        url = item.data(Qt.ItemDataRole.UserRole)
        if url:
            self._selected_urls = [url]
            self.accept()

    def _accept_selection(self) -> None:
        urls = []
        for item in self._results_list.selectedItems():
            url = item.data(Qt.ItemDataRole.UserRole)
            if url:
                urls.append(url)
        if not urls:
            return
        self._selected_urls = urls
        self.accept()
