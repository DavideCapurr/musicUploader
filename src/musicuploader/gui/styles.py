"""Centralised Qt stylesheet — macOS Sequoia-flavoured.

We deliberately stay light-mode-first; macOS auto-handles widget chrome on
its own when running on Big Sur and later. The stylesheet adds rounded
corners, modern typography, and the system blue accent.
"""
from __future__ import annotations


ACCENT = "#0A84FF"     # macOS Sequoia system blue
ACCENT_HOVER = "#0066CC"
TEXT_PRIMARY = "#1D1D1F"
TEXT_SECONDARY = "#6E6E73"
TEXT_TERTIARY = "#8E8E93"
DIVIDER = "#E5E5EA"
CARD_BG = "#FFFFFF"
WINDOW_BG = "#F5F5F7"
DROP_ZONE_IDLE = "#FAFAFB"
DROP_ZONE_ACTIVE = "#E8F1FF"
SUCCESS = "#30D158"
WARNING = "#FF9F0A"
ERROR = "#FF453A"


SEQUOIA_QSS = f"""
QWidget {{
    background-color: {WINDOW_BG};
    color: {TEXT_PRIMARY};
    font-family: -apple-system, "SF Pro Text", "Helvetica Neue", sans-serif;
    font-size: 13px;
}}

QLabel#TitleLabel {{
    font-size: 17px;
    font-weight: 600;
    color: {TEXT_PRIMARY};
    background: transparent;
}}

QLabel#SubtitleLabel {{
    font-size: 12px;
    color: {TEXT_SECONDARY};
    background: transparent;
}}

QLabel#HintLabel {{
    color: {TEXT_TERTIARY};
    font-size: 11px;
    background: transparent;
}}

QLabel#SectionLabel {{
    font-size: 11px;
    font-weight: 600;
    color: {TEXT_SECONDARY};
    text-transform: uppercase;
    letter-spacing: 1px;
    background: transparent;
}}

QLineEdit, QTextEdit {{
    background-color: {CARD_BG};
    border: 1px solid {DIVIDER};
    border-radius: 8px;
    padding: 8px 12px;
    selection-background-color: {ACCENT};
}}

QLineEdit:focus, QTextEdit:focus {{
    border: 1px solid {ACCENT};
}}

QPushButton {{
    background-color: {CARD_BG};
    color: {TEXT_PRIMARY};
    border: 1px solid {DIVIDER};
    border-radius: 8px;
    padding: 6px 14px;
    min-height: 22px;
}}

QPushButton:hover {{
    background-color: #F0F0F2;
}}

QPushButton:pressed {{
    background-color: #E5E5EA;
}}

QPushButton#PrimaryButton {{
    background-color: {ACCENT};
    color: white;
    border: none;
    font-weight: 500;
}}

QPushButton#PrimaryButton:hover {{
    background-color: {ACCENT_HOVER};
}}

QPushButton#PrimaryButton:pressed {{
    background-color: #0050A0;
}}

QPushButton#GhostButton {{
    background-color: transparent;
    border: none;
    color: {ACCENT};
    padding: 4px 8px;
}}

QPushButton#GhostButton:hover {{
    color: {ACCENT_HOVER};
    background-color: rgba(10, 132, 255, 0.08);
    border-radius: 6px;
}}

QPushButton#DangerGhostButton {{
    background-color: transparent;
    border: none;
    color: {ERROR};
    padding: 4px 8px;
}}

QFrame#Card {{
    background-color: {CARD_BG};
    border: 1px solid {DIVIDER};
    border-radius: 12px;
}}

QFrame#DropZone {{
    background-color: {DROP_ZONE_IDLE};
    border: 1.5px dashed #C7C7CC;
    border-radius: 12px;
}}

QFrame#DropZoneActive {{
    background-color: {DROP_ZONE_ACTIVE};
    border: 1.5px dashed {ACCENT};
    border-radius: 12px;
}}

QFrame#JobRow {{
    background-color: {CARD_BG};
    border-radius: 10px;
}}

QFrame#JobRow:hover {{
    background-color: #FAFAFB;
}}

QListWidget {{
    background-color: transparent;
    border: none;
    outline: 0;
}}

QListWidget::item {{
    background-color: transparent;
    border: none;
    padding: 0;
    margin: 4px 0;
}}

QListWidget::item:selected {{
    background-color: transparent;
}}

QProgressBar {{
    background-color: #E5E5EA;
    border: none;
    border-radius: 3px;
    height: 6px;
    text-align: center;
}}

QProgressBar::chunk {{
    background-color: {ACCENT};
    border-radius: 3px;
}}

QCheckBox {{
    spacing: 8px;
    background: transparent;
    color: {TEXT_PRIMARY};
}}

QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border: 1px solid #C7C7CC;
    border-radius: 4px;
    background-color: white;
}}

QCheckBox::indicator:checked {{
    background-color: {ACCENT};
    border: 1px solid {ACCENT};
    image: none;
}}

QScrollArea {{
    background-color: transparent;
    border: none;
}}

QScrollBar:vertical {{
    background-color: transparent;
    width: 8px;
    margin: 0;
}}

QScrollBar::handle:vertical {{
    background-color: #C7C7CC;
    border-radius: 4px;
    min-height: 24px;
}}

QScrollBar::handle:vertical:hover {{
    background-color: #A1A1A6;
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}

QScrollBar:horizontal {{
    background-color: transparent;
    height: 8px;
    margin: 0;
}}

QScrollBar::handle:horizontal {{
    background-color: #C7C7CC;
    border-radius: 4px;
    min-width: 24px;
}}

QDialog {{
    background-color: {WINDOW_BG};
}}

QToolButton {{
    background: transparent;
    border: none;
    padding: 4px 8px;
    border-radius: 6px;
    color: {TEXT_SECONDARY};
}}

QToolButton:hover {{
    background-color: rgba(0, 0, 0, 0.05);
    color: {TEXT_PRIMARY};
}}
"""
