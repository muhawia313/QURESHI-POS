# widgets/format_toolbar.py - Fully functional formatting toolbar
"""
Professional Formatting Toolbar with:
- Undo/Redo with Ctrl+Z / Ctrl+Y shortcuts (global)
- Zoom in/out with Ctrl++ / Ctrl+- for text edit
- Bold, Italic, Underline (text and numbers separate)
- Font family and size picker
- Text color, number color, highlight color
- Alignment (left, center, right, justify)
- Superscript, subscript, change case
- Insert date, time, currency
- Clear formatting
- Bilingual tooltips (English/Urdu)
- Organized UI with clear section labels
"""

import re
from PySide6.QtWidgets import (
    QToolBar, QToolButton, QFontComboBox, QSpinBox,
    QColorDialog, QApplication, QLabel, QWidget
)
from PySide6.QtGui import (
    QTextCharFormat, QTextCursor, QColor, QFont,
    QTextBlockFormat, QAction, QKeySequence
)
from PySide6.QtCore import Qt, QDateTime, QSize, Signal, QEvent

# Safe imports for config/logger (optional)
try:
    from core.config_manager import config
except ImportError:
    class DummyConfig:
        def get_setting(self, key, default=None):
            return default
        current_theme = {}
    config = DummyConfig()

try:
    from core.logger import app_logger
except ImportError:
    import logging
    app_logger = logging.getLogger(__name__)
    app_logger.addHandler(logging.NullHandler())

try:
    from common.theme_manager import theme_manager
except ImportError:
    theme_manager = None


class FormatToolbar(QToolBar):
    """Complete formatting toolbar with bilingual support and keyboard shortcuts."""

    barcode_clicked = Signal()

    def __init__(self, parent=None):
        super().__init__("Formatting Toolbar", parent)
        self.setMovable(False)
        self.setIconSize(QSize(24, 24))
        self.setObjectName("FormatToolbar")

        self._current_widget = None
        self._mode = "text"  # "text" or "numbers"

        # Default colors
        self.text_color = QColor("#000000")
        self.number_color = QColor("#e74c3c")
        self.highlight_color = QColor("#ffff00")

        # Setup UI
        self._setup_ui()

        # Focus tracking
        QApplication.instance().focusChanged.connect(self._on_focus_changed)

        # Install event filter on parent (main window) for global shortcuts
        if parent:
            parent.installEventFilter(self)

        self.setEnabled(False)  # disabled until focus on text widget

    # ------------------------------------------------------------------
    # Event filter for global shortcuts (Ctrl+Z, Ctrl+Y, Ctrl++, Ctrl+-)
    # ------------------------------------------------------------------
    def eventFilter(self, obj, event):
        if event.type() == QEvent.KeyPress:
            key_event = event
            modifiers = key_event.modifiers()
            key = key_event.key()

            # Only handle shortcuts if we have a current text widget
            if self._current_widget:
                if modifiers == Qt.ControlModifier:
                    if key == Qt.Key_Z:
                        self._undo()
                        return True
                    elif key == Qt.Key_Y:
                        self._redo()
                        return True
                    elif key == Qt.Key_Plus or key == Qt.Key_Equal:
                        self._zoom_in()
                        return True
                    elif key == Qt.Key_Minus:
                        self._zoom_out()
                        return True
                elif modifiers == (Qt.ControlModifier | Qt.ShiftModifier) and key == Qt.Key_Z:
                    # Ctrl+Shift+Z also for redo (common convention)
                    self._redo()
                    return True
        return super().eventFilter(obj, event)

    # ------------------------------------------------------------------
    # Zoom functions for text edit (global font size)
    # ------------------------------------------------------------------
    def _zoom_in(self):
        if self._current_widget:
            font = self._current_widget.font()
            new_size = font.pointSize() + 1
            font.setPointSize(new_size)
            self._current_widget.setFont(font)
            self.size_spin.setValue(new_size)

    def _zoom_out(self):
        if self._current_widget:
            font = self._current_widget.font()
            new_size = max(6, font.pointSize() - 1)
            font.setPointSize(new_size)
            self._current_widget.setFont(font)
            self.size_spin.setValue(new_size)

    # ------------------------------------------------------------------
    # UI Setup (organized with separators and styled labels)
    # ------------------------------------------------------------------
    def _setup_ui(self):
        # ========== SECTION 1: Undo/Redo ==========
        self.undo_btn = self._add_text_button("↩", self._undo, "Undo / Ctrl+Z (واپس کریں)")
        self.redo_btn = self._add_text_button("↪", self._redo, "Redo / Ctrl+Y (پھر سے کریں)")
        self.addSeparator()

        # ========== SECTION 2: Text Formatting ==========
        text_label = QLabel(" Text ")
        text_label.setStyleSheet("QLabel { font-weight: bold; color: #2c3e50; margin: 0 4px; }")
        self.addWidget(text_label)

        self.bold_btn = self._add_text_button("B", self._toggle_bold, "Bold / Ctrl+B (موٹا)", checkable=True)
        self.italic_btn = self._add_text_button("I", self._toggle_italic, "Italic / Ctrl+I (ترچھا)", checkable=True)
        self.underline_btn = self._add_text_button("U", self._toggle_underline, "Underline / Ctrl+U (لکیر)", checkable=True)
        self.text_color_btn = self._add_color_button("🎨", "Text Color (متن کا رنگ)", self.text_color, self._pick_text_color)
        self.addSeparator()

        # ========== SECTION 3: Number Formatting ==========
        num_label = QLabel(" Numbers ")
        num_label.setStyleSheet("QLabel { font-weight: bold; color: #e74c3c; margin: 0 4px; }")
        self.addWidget(num_label)

        self.num_bold_btn = self._add_text_button("B", self._toggle_num_bold, "Bold for Numbers (اعداد کو موٹا کریں)", checkable=True)
        self.num_italic_btn = self._add_text_button("I", self._toggle_num_italic, "Italic for Numbers (اعداد کو ترچھا کریں)", checkable=True)
        self.num_underline_btn = self._add_text_button("U", self._toggle_num_underline, "Underline for Numbers (اعداد کے نیچے لکیر)", checkable=True)
        self.number_color_btn = self._add_color_button("🎨", "Number Color (اعداد کا رنگ)", self.number_color, self._pick_number_color)
        self.addSeparator()

        # ========== SECTION 4: Font Family & Size ==========
        font_label = QLabel(" Font ")
        font_label.setStyleSheet("QLabel { font-weight: bold; margin: 0 4px; }")
        self.addWidget(font_label)

        self.font_combo = QFontComboBox()
        self.font_combo.setToolTip("Font family (فونٹ کی قسم)")
        self.font_combo.currentFontChanged.connect(self._change_font)
        self.addWidget(self.font_combo)

        size_label = QLabel(" Size ")
        self.addWidget(size_label)

        self.size_spin = QSpinBox()
        self.size_spin.setRange(6, 200)
        self.size_spin.setValue(12)
        self.size_spin.setToolTip("Font size (فونٹ کا سائز) / Ctrl++ / Ctrl+-")
        self.size_spin.valueChanged.connect(self._change_font_size)
        self.addWidget(self.size_spin)
        self.addSeparator()

        # ========== SECTION 5: Alignment ==========
        self.align_left_btn = self._add_text_button("⫷", self._align_left, "Align Left (بائیں)", checkable=True, exclusive=True)
        self.align_center_btn = self._add_text_button("⫺", self._align_center, "Center (مرکز میں)", checkable=True, exclusive=True)
        self.align_right_btn = self._add_text_button("⫸", self._align_right, "Align Right (دائیں)", checkable=True, exclusive=True)
        self.align_justify_btn = self._add_text_button("⫹", self._align_justify, "Justify (برابر)", checkable=True, exclusive=True)
        self.addSeparator()

        # ========== SECTION 6: Highlight ==========
        self.highlight_btn = self._add_color_button("🖌️", "Highlight Color (پس منظر کا رنگ)", self.highlight_color, self._pick_highlight_color)
        self.addSeparator()

        # ========== SECTION 7: Insert (Date, Time, Currency) ==========
        self.date_btn = self._add_text_button("📅", self._insert_date, "Insert Date (تاریخ ڈالیں)")
        self.time_btn = self._add_text_button("🕐", self._insert_time, "Insert Time (وقت ڈالیں)")
        self.currency_btn = self._add_text_button("💰", self._insert_currency, "Insert Currency (کرنسی ڈالیں)")
        self.addSeparator()

        # ========== SECTION 8: Advanced (Superscript, Subscript, Case) ==========
        self.superscript_btn = self._add_text_button("X²", self._toggle_superscript, "Superscript (بالائی حرف)", checkable=True)
        self.subscript_btn = self._add_text_button("X₂", self._toggle_subscript, "Subscript (زیریں حرف)", checkable=True)
        self.case_btn = self._add_text_button("Aa", self._toggle_case, "Change Case (کیس تبدیل کریں)")
        self.addSeparator()

        # ========== SECTION 9: Global Theme (optional) ==========
        if theme_manager is not None:
            self.theme_btn = self._add_text_button("🎨 Theme", self._pick_global_theme, "Global Theme Color (پوری ایپ کا رنگ تبدیل کریں)")
            self.addSeparator()

        # ========== SECTION 10: Barcode & Clear ==========
        self.barcode_btn = self._add_text_button("🔳", self._barcode_action, "Insert Barcode (بارکوڈ ڈالیں)")
        self.clear_btn = self._add_text_button("✕", self._clear_formatting, "Clear Formatting (فارمیٹنگ ختم کریں)")

    # ------------------------------------------------------------------
    # Helper methods to create buttons
    # ------------------------------------------------------------------
    def _add_text_button(self, text, slot, tooltip, checkable=False, exclusive=False):
        btn = QToolButton()
        btn.setText(text)
        btn.setToolTip(tooltip)
        btn.setMinimumWidth(30)
        if checkable:
            btn.setCheckable(True)
        if exclusive:
            btn.setAutoExclusive(True)
        btn.clicked.connect(slot)
        self.addWidget(btn)
        return btn

    def _add_color_button(self, text, tooltip, default_color, slot):
        btn = QToolButton()
        btn.setText(text)
        btn.setToolTip(tooltip)
        btn.clicked.connect(slot)
        self.addWidget(btn)
        return btn

    # ------------------------------------------------------------------
    # Focus tracking
    # ------------------------------------------------------------------
    def _on_focus_changed(self, old, new):
        from PySide6.QtWidgets import QTextEdit, QPlainTextEdit
        if isinstance(new, (QTextEdit, QPlainTextEdit)):
            self._current_widget = new
            self.setEnabled(True)
            self._update_format_state()
        else:
            self.setEnabled(False)
            self._current_widget = None

    def _current_cursor(self):
        return self._current_widget.textCursor() if self._current_widget else None

    # ------------------------------------------------------------------
    # Apply formatting to numbers only (regex-based)
    # ------------------------------------------------------------------
    def _apply_to_selection_or_number(self, apply_func, mode=None):
        cursor = self._current_cursor()
        if not cursor:
            return
        mode = mode or self._mode
        if mode == "text":
            apply_func(cursor)
        else:
            selected = cursor.selectedText()
            if not selected:
                return
            pattern = r'\b\d+(?:\.\d+)?\b'
            matches = list(re.finditer(pattern, selected))
            if not matches:
                return
            original_pos = cursor.position()
            for m in matches:
                start = cursor.selectionStart() + m.start()
                end = cursor.selectionStart() + m.end()
                cursor.setPosition(start)
                cursor.setPosition(end, QTextCursor.KeepAnchor)
                apply_func(cursor)
            cursor.setPosition(original_pos)
            self._current_widget.setTextCursor(cursor)

    # ------------------------------------------------------------------
    # Text formatting actions
    # ------------------------------------------------------------------
    def _toggle_bold(self, checked):
        self._mode = "text"
        self._apply_char_format("bold", checked)

    def _toggle_italic(self, checked):
        self._mode = "text"
        self._apply_char_format("italic", checked)

    def _toggle_underline(self, checked):
        self._mode = "text"
        self._apply_char_format("underline", checked)

    def _apply_char_format(self, attr, value):
        def apply(cursor):
            fmt = QTextCharFormat()
            if attr == "bold":
                fmt.setFontWeight(QFont.Bold if value else QFont.Normal)
            elif attr == "italic":
                fmt.setFontItalic(value)
            elif attr == "underline":
                fmt.setFontUnderline(value)
            cursor.mergeCharFormat(fmt)
        self._apply_to_selection_or_number(apply, mode="text")

    # ------------------------------------------------------------------
    # Number formatting actions
    # ------------------------------------------------------------------
    def _toggle_num_bold(self, checked):
        self._mode = "numbers"
        self._apply_num_char_format("bold", checked)

    def _toggle_num_italic(self, checked):
        self._mode = "numbers"
        self._apply_num_char_format("italic", checked)

    def _toggle_num_underline(self, checked):
        self._mode = "numbers"
        self._apply_num_char_format("underline", checked)

    def _apply_num_char_format(self, attr, value):
        def apply(cursor):
            fmt = QTextCharFormat()
            if attr == "bold":
                fmt.setFontWeight(QFont.Bold if value else QFont.Normal)
            elif attr == "italic":
                fmt.setFontItalic(value)
            elif attr == "underline":
                fmt.setFontUnderline(value)
            cursor.mergeCharFormat(fmt)
        self._apply_to_selection_or_number(apply, mode="numbers")

    # ------------------------------------------------------------------
    # Font family / size
    # ------------------------------------------------------------------
    def _change_font(self, font):
        cursor = self._current_cursor()
        if not cursor:
            return
        fmt = QTextCharFormat()
        fmt.setFontFamily(font.family())
        cursor.mergeCharFormat(fmt)
        self._current_widget.setTextCursor(cursor)

    def _change_font_size(self, size):
        cursor = self._current_cursor()
        if not cursor:
            return
        fmt = QTextCharFormat()
        fmt.setFontPointSize(size)
        cursor.mergeCharFormat(fmt)
        self._current_widget.setTextCursor(cursor)

    # ------------------------------------------------------------------
    # Color pickers
    # ------------------------------------------------------------------
    def _pick_text_color(self):
        col = QColorDialog.getColor(self.text_color, self, "Text Color - متن کا رنگ")
        if col.isValid():
            self.text_color = col
            self._apply_color(col, mode="text")

    def _pick_number_color(self):
        col = QColorDialog.getColor(self.number_color, self, "Number Color - اعداد کا رنگ")
        if col.isValid():
            self.number_color = col
            self._apply_color(col, mode="numbers")

    def _apply_color(self, color, mode="text"):
        def apply(cursor):
            fmt = QTextCharFormat()
            fmt.setForeground(color)
            cursor.mergeCharFormat(fmt)
        self._apply_to_selection_or_number(apply, mode=mode)

    def _pick_highlight_color(self):
        col = QColorDialog.getColor(self.highlight_color, self, "Highlight Color - پس منظر")
        if col.isValid():
            self.highlight_color = col
            self._apply_highlight(col)

    def _apply_highlight(self, color):
        cursor = self._current_cursor()
        if not cursor:
            return
        fmt = QTextCharFormat()
        fmt.setBackground(color)
        cursor.mergeCharFormat(fmt)
        self._current_widget.setTextCursor(cursor)

    # ------------------------------------------------------------------
    # Undo/Redo (called by shortcuts and buttons)
    # ------------------------------------------------------------------
    def _undo(self):
        if self._current_widget and hasattr(self._current_widget, 'undo'):
            self._current_widget.undo()

    def _redo(self):
        if self._current_widget and hasattr(self._current_widget, 'redo'):
            self._current_widget.redo()

    # ------------------------------------------------------------------
    # Insert date/time/currency
    # ------------------------------------------------------------------
    def _insert_date(self):
        self._insert_text(QDateTime.currentDateTime().toString("dd/MM/yyyy"))

    def _insert_time(self):
        self._insert_text(QDateTime.currentDateTime().toString("hh:mm:ss AP"))

    def _insert_currency(self):
        currency = config.get_setting("currency", "Rs.") if hasattr(config, 'get_setting') else "Rs."
        self._insert_text(currency)

    def _insert_text(self, text):
        cursor = self._current_cursor()
        if cursor:
            cursor.insertText(text)
            self._current_widget.setTextCursor(cursor)

    # ------------------------------------------------------------------
    # Alignment
    # ------------------------------------------------------------------
    def _align_left(self, checked):
        if checked:
            self._apply_alignment(Qt.AlignLeft)

    def _align_center(self, checked):
        if checked:
            self._apply_alignment(Qt.AlignCenter)

    def _align_right(self, checked):
        if checked:
            self._apply_alignment(Qt.AlignRight)

    def _align_justify(self, checked):
        if checked:
            self._apply_alignment(Qt.AlignJustify)

    def _apply_alignment(self, alignment):
        cursor = self._current_cursor()
        if not cursor:
            return
        block_fmt = QTextBlockFormat()
        block_fmt.setAlignment(alignment)
        cursor.mergeBlockFormat(block_fmt)
        self._current_widget.setTextCursor(cursor)

    # ------------------------------------------------------------------
    # Superscript / Subscript
    # ------------------------------------------------------------------
    def _toggle_superscript(self, checked):
        cursor = self._current_cursor()
        if not cursor:
            return
        fmt = QTextCharFormat()
        fmt.setVerticalAlignment(QTextCharFormat.AlignSuperScript if checked else QTextCharFormat.AlignNormal)
        cursor.mergeCharFormat(fmt)
        self._current_widget.setTextCursor(cursor)

    def _toggle_subscript(self, checked):
        cursor = self._current_cursor()
        if not cursor:
            return
        fmt = QTextCharFormat()
        fmt.setVerticalAlignment(QTextCharFormat.AlignSubScript if checked else QTextCharFormat.AlignNormal)
        cursor.mergeCharFormat(fmt)
        self._current_widget.setTextCursor(cursor)

    # ------------------------------------------------------------------
    # Change case
    # ------------------------------------------------------------------
    def _toggle_case(self):
        cursor = self._current_cursor()
        if not cursor:
            return
        selected = cursor.selectedText()
        if not selected:
            return
        if selected.isupper():
            new = selected.lower()
        elif selected.islower():
            new = selected.title()
        else:
            new = selected.upper()
        cursor.insertText(new)
        self._current_widget.setTextCursor(cursor)

    # ------------------------------------------------------------------
    # Global theme (optional)
    # ------------------------------------------------------------------
    def _pick_global_theme(self):
        if theme_manager is None:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.information(self, "Info", "Theme manager not available.")
            return
        current_color = getattr(config, 'current_theme', {}).get("primary_color", "#3498db")
        col = QColorDialog.getColor(QColor(current_color), self, "Global Theme Color - پوری ایپ کا رنگ")
        if col.isValid():
            if hasattr(config, 'current_theme'):
                config.current_theme["primary_color"] = col.name()
                if hasattr(config, 'save_settings'):
                    config.save_settings()
            theme_manager.apply_theme(config.current_theme)
            app_logger.info(f"Global theme color changed to {col.name()}")

    def _barcode_action(self):
        self.barcode_clicked.emit()
        app_logger.info("Barcode button clicked (placeholder)")

    def _clear_formatting(self):
        cursor = self._current_cursor()
        if not cursor:
            return
        cursor.setCharFormat(QTextCharFormat())
        self._current_widget.setTextCursor(cursor)
        self._update_format_state()

    # ------------------------------------------------------------------
    # Update toolbar button states based on current cursor format
    # ------------------------------------------------------------------
    def _update_format_state(self):
        cursor = self._current_cursor()
        if not cursor:
            return
        fmt = cursor.charFormat()
        self.bold_btn.setChecked(fmt.fontWeight() >= QFont.Bold)
        self.italic_btn.setChecked(fmt.fontItalic())
        self.underline_btn.setChecked(fmt.fontUnderline())
        self.font_combo.setCurrentFont(fmt.font())
        if fmt.fontPointSize() > 0:
            self.size_spin.setValue(int(fmt.fontPointSize()))
        block_fmt = cursor.blockFormat()
        align = block_fmt.alignment()
        self.align_left_btn.setChecked(align == Qt.AlignLeft)
        self.align_center_btn.setChecked(align == Qt.AlignCenter)
        self.align_right_btn.setChecked(align == Qt.AlignRight)
        self.align_justify_btn.setChecked(align == Qt.AlignJustify)
        v_align = fmt.verticalAlignment()
        self.superscript_btn.setChecked(v_align == QTextCharFormat.AlignSuperScript)
        self.subscript_btn.setChecked(v_align == QTextCharFormat.AlignSubScript)