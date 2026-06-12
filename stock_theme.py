# views/stock_theme.py - Unified theme, fonts, colors, and scrollbar helpers
# ALL styling for the Stock UI lives here.
# Changing a font/color in this file affects the entire Stock interface.

from PySide6.QtWidgets import QWidget
from PySide6.QtCore import Qt

def _sb_always_on():
    try:
        return Qt.ScrollBarPolicy.ScrollBarAlwaysOn
    except AttributeError:
        return Qt.ScrollBarAlwaysOn  # type: ignore

def _sb_as_needed():
    try:
        return Qt.ScrollBarPolicy.ScrollBarAsNeeded
    except AttributeError:
        return Qt.ScrollBarAsNeeded  # type: ignore


# ── Unified UI theme (soft blue) ─────────────────────────────
UNIFIED_QSS = """
QWidget {
    font-family: 'Segoe UI';
    font-size: 11px;
    color: #1f2d3d;
}
QLabel {
    color: #2c3e50;
    background: transparent;
}
QLineEdit, QComboBox, QDateEdit, QSpinBox, QDoubleSpinBox {
    min-height: 30px;
    max-height: 30px;
    border: 1px solid #cbd5e0;
    border-radius: 6px;
    padding: 2px 8px;
    background: #ffffff;
    selection-background-color: #2980b9;
    selection-color: #ffffff;
}
QTextEdit {
    border: 1px solid #cbd5e0;
    border-radius: 6px;
    padding: 4px 6px;
    background: #ffffff;
}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus,
QSpinBox:focus, QDoubleSpinBox:focus, QTextEdit:focus {
    border: 1px solid #2980b9;
    background: #f7fbff;
}
QLineEdit:disabled, QComboBox:disabled, QDateEdit:disabled {
    background: #eef2f6;
    color: #9aa7b4;
}
QComboBox::drop-down {
    border: none;
    width: 22px;
}
QComboBox QAbstractItemView {
    border: 1px solid #cbd5e0;
    border-radius: 6px;
    background: #ffffff;
    selection-background-color: #d6e9f8;
    selection-color: #1f2d3d;
    outline: none;
}
QGroupBox {
    border: 1px solid #d0dae6;
    border-radius: 10px;
    margin-top: 14px;
    padding-top: 8px;
    background: #fbfdff;
    font-weight: bold;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    padding: 2px 8px;
    color: #2c3e50;
    background: #e8f1fb;
    border-radius: 6px;
}
QCheckBox { spacing: 6px; }
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 1px solid #b8c4d0;
    border-radius: 4px;
    background: #ffffff;
}
QCheckBox::indicator:checked {
    background: #2980b9;
    border: 1px solid #2980b9;
}
QDialog { background: #f4f8fd; }
QScrollArea { border: none; background: transparent; }
QToolTip {
    background: #2c3e50;
    color: #ffffff;
    border: none;
    padding: 4px 8px;
    border-radius: 4px;
    font-size: 11px;
}
QPushButton {
    background: #2980b9;
    color: #ffffff;
    font-weight: bold;
    border: none;
    border-radius: 6px;
    padding: 4px 10px;
    min-height: 28px;
}
QPushButton:hover   { background: #3a93c9; }
QPushButton:pressed { background: #2471a3; }
QPushButton:disabled{ background: #a9c3d6; color: #eef2f6; }
"""

def apply_unified_theme(widget):
    """Apply the soft-blue theme to a widget. Inline child styles (e.g. colored
    buttons) take precedence, so button colors are preserved."""
    try:
        existing = widget.styleSheet() or ""
        widget.setStyleSheet(UNIFIED_QSS + "\n" + existing)
    except Exception:
        pass


# ═══════════════════════════════════════════════════════════════════
#  DYNAMIC FIELD MANAGER  -  Shop-Type-Aware Bilingual v4.0
# ═══════════════════════════════════════════════════════════════════
