# localization.py - language/localization support

import html
import os
import re

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QFont, QFontDatabase
from PySide6.QtWidgets import (
    QLabel, QLineEdit, QTableWidgetItem, QTextEdit,
    QComboBox, QAbstractButton, QMessageBox, QWidget, QStatusBar
)

_URDU_FONT_FALLBACK = "Noto Nastaliq Urdu"
_URDU_FONT_FILE = "Faiz Lahori Nastaleeq Regular.ttf"
_URDU_FONT_FAMILY = None
_URDU_PATTERN = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]+")


def urdu_font_family():
    """Return the Urdu font family name loaded for the application."""
    return _URDU_FONT_FAMILY or _URDU_FONT_FALLBACK


def get_urdu_font(size=11):
    """Return a QFont that uses the Urdu font family."""
    return QFont(urdu_font_family(), size)


def _contains_urdu(text):
    return isinstance(text, str) and bool(_URDU_PATTERN.search(text))


def _wrap_urdu_segments(text):
    escaped = html.escape(str(text)).replace("\n", "<br>")

    def replace(match):
        return (
            f"<span style=\"font-family:'{urdu_font_family()}';\">"
            f"{match.group(0)}"
            "</span>"
        )

    return _URDU_PATTERN.sub(replace, escaped)


def _apply_widget_urdu_font(widget, text):
    if not hasattr(widget, '_urdu_default_font'):
        widget._urdu_default_font = widget.font()

    if _contains_urdu(text):
        widget.setFont(get_urdu_font(widget._urdu_default_font.pointSize()))
    else:
        widget.setFont(widget._urdu_default_font)


def _patch_widget_text_methods():
    """Patch Qt widgets so Urdu substrings render with the Urdu font family."""
    # QLabel
    orig_label_set_text = QLabel.setText

    def label_set_text(self, text):
        _apply_widget_urdu_font(self, text)
        orig_label_set_text(self, text)

    QLabel.setText = label_set_text

    # QAbstractButton (QPushButton, QRadioButton, QCheckBox, etc.)
    orig_button_set_text = QAbstractButton.setText

    def button_set_text(self, text):
        _apply_widget_urdu_font(self, text)
        orig_button_set_text(self, text)

    QAbstractButton.setText = button_set_text

    # QWidget tooltips
    orig_widget_set_tooltip = QWidget.setToolTip

    def widget_set_tooltip(self, text):
        if _contains_urdu(text):
            orig_widget_set_tooltip(self, _wrap_urdu_segments(text))
        else:
            orig_widget_set_tooltip(self, text)

    QWidget.setToolTip = widget_set_tooltip

    # QAction text
    orig_action_set_text = QAction.setText

    def action_set_text(self, text):
        if not hasattr(self, '_urdu_default_font'):
            self._urdu_default_font = self.font()
        if _contains_urdu(text):
            self.setFont(get_urdu_font(self._urdu_default_font.pointSize()))
        else:
            self.setFont(self._urdu_default_font)
        orig_action_set_text(self, text)

    QAction.setText = action_set_text

    orig_action_set_tooltip = QAction.setToolTip

    def action_set_tooltip(self, text):
        if _contains_urdu(text):
            orig_action_set_tooltip(self, _wrap_urdu_segments(text))
        else:
            orig_action_set_tooltip(self, text)

    QAction.setToolTip = action_set_tooltip

    # QLineEdit placeholder/text
    orig_lineedit_set_placeholder = QLineEdit.setPlaceholderText

    def lineedit_set_placeholder_text(self, text):
        _apply_widget_urdu_font(self, text)
        orig_lineedit_set_placeholder(self, text)

    QLineEdit.setPlaceholderText = lineedit_set_placeholder_text

    orig_lineedit_set_text = QLineEdit.setText

    def lineedit_set_text(self, text):
        _apply_widget_urdu_font(self, text)
        orig_lineedit_set_text(self, text)

    QLineEdit.setText = lineedit_set_text

    # QTextEdit placeholder/text
    orig_textedit_set_plain = QTextEdit.setPlainText

    def textedit_set_plain_text(self, text):
        _apply_widget_urdu_font(self, text)
        orig_textedit_set_plain(self, text)

    QTextEdit.setPlainText = textedit_set_plain_text

    orig_textedit_set_text = QTextEdit.setText

    def textedit_set_text(self, text):
        _apply_widget_urdu_font(self, text)
        orig_textedit_set_text(self, text)

    QTextEdit.setText = textedit_set_text

    # QComboBox items
    orig_combobox_add_item = QComboBox.addItem

    def combobox_add_item(self, text, userData=None):
        orig_combobox_add_item(self, text, userData)
        if _contains_urdu(text):
            index = self.count() - 1
            self.setItemData(index, get_urdu_font(self.font().pointSize()), Qt.FontRole)

    QComboBox.addItem = combobox_add_item

    orig_combobox_add_items = QComboBox.addItems

    def combobox_add_items(self, texts):
        for text in texts:
            self.addItem(text)

    QComboBox.addItems = combobox_add_items

    orig_combobox_set_item_text = QComboBox.setItemText

    def combobox_set_item_text(self, index, text):
        orig_combobox_set_item_text(self, index, text)
        if _contains_urdu(text):
            self.setItemData(index, get_urdu_font(self.font().pointSize()), Qt.FontRole)

    QComboBox.setItemText = combobox_set_item_text

    # QMessageBox Urdu font
    orig_msg_set_text = QMessageBox.setText

    def message_box_set_text(self, text):
        if _contains_urdu(text):
            self.setFont(get_urdu_font(self.font().pointSize()))
        orig_msg_set_text(self, text)

    QMessageBox.setText = message_box_set_text

    orig_msg_set_informative = QMessageBox.setInformativeText

    def message_box_set_informative_text(self, text):
        if _contains_urdu(text):
            self.setFont(get_urdu_font(self.font().pointSize()))
        orig_msg_set_informative(self, text)

    QMessageBox.setInformativeText = message_box_set_informative_text

    # QStatusBar
    orig_statusbar_show = QStatusBar.showMessage

    def statusbar_show_message(self, text, timeout=0):
        orig_statusbar_show(self, text, timeout)

    QStatusBar.showMessage = statusbar_show_message

    # QTableWidgetItem text
    orig_table_item_init = QTableWidgetItem.__init__

    def table_item_init(self, text="", type=QTableWidgetItem.Type.UserType):
        orig_table_item_init(self, text, type)
        if _contains_urdu(text):
            self.setFont(get_urdu_font())

    QTableWidgetItem.__init__ = table_item_init

    orig_table_item_set_text = QTableWidgetItem.setText

    def table_item_set_text(self, text):
        orig_table_item_set_text(self, text)
        if _contains_urdu(text):
            self.setFont(get_urdu_font())

    QTableWidgetItem.setText = table_item_set_text


def load_urdu_font():
    """Load the Urdu font once and patch Qt widgets for Urdu-aware rendering."""
    global _URDU_FONT_FAMILY

    fonts_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'assets', 'fonts'))
    font_path = os.path.join(fonts_dir, _URDU_FONT_FILE)

    if os.path.exists(font_path):
        font_id = QFontDatabase.addApplicationFont(font_path)
        if font_id != -1:
            families = QFontDatabase.applicationFontFamilies(font_id)
            if families:
                _URDU_FONT_FAMILY = families[0]

    if not _URDU_FONT_FAMILY:
        _URDU_FONT_FAMILY = _URDU_FONT_FALLBACK

    _patch_widget_text_methods()
    return _URDU_FONT_FAMILY
