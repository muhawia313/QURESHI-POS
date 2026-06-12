# views/stock_view.py - Main Stock View (facade) with backward-compatible re-exports
# ====================================================================
# This file re-exports all classes so existing imports still work.
# ====================================================================

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QGroupBox,
    QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QSpinBox, QDoubleSpinBox, QComboBox, QCheckBox,
    QDialog, QFormLayout, QDialogButtonBox, QScrollArea, QSplitter,
    QFrame, QMessageBox, QFileDialog, QTabWidget, QDateEdit,
    QTextEdit, QCompleter, QButtonGroup, QRadioButton,
    QListWidget, QListWidgetItem, QApplication, QInputDialog,
    QSizePolicy, QAbstractScrollArea, QToolButton, QStackedWidget,
    QScrollBar, QAbstractItemView, QProgressDialog, QMenu,
    QProgressBar, QSpacerItem, QFontDialog, QColorDialog
)
from PySide6.QtGui import (
    QFont, QIcon, QPixmap, QColor, QDoubleValidator, QPainter,
    QKeySequence, QShortcut, QPen, QBrush, QPageSize, QImage,
    QFontMetrics, QResizeEvent, QTransform, QPalette, QAction
)
from PySide6.QtCore import (
    Qt, QDate, Signal, QEvent, QStringListModel, QTimer,
    QRect, QRectF, QSize, QSettings, QSizeF, QPropertyAnimation,
    QEasingCurve, QPoint, QSortFilterProxyModel
)
from PySide6.QtPrintSupport import QPrinter, QPrintDialog
from PySide6.QtCharts import QChartView, QChart, QPieSeries, QBarSeries, QBarSet, QBarCategoryAxis, QValueAxis

import os
import csv
import json
import random
import string
import re
from datetime import datetime, timedelta
from io import BytesIO
from collections import defaultdict

# ---------- Optional dependencies ----------
try:
    import qrcode
    QR_AVAILABLE = True
except ImportError:
    QR_AVAILABLE = False

try:
    import barcode
    from barcode.writer import ImageWriter
    BARCODE_AVAILABLE = True
except ImportError:
    BARCODE_AVAILABLE = False

try:
    from PIL import Image, ImageDraw, ImageFont
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

try:
    import openpyxl
    EXCEL_AVAILABLE = True
except Exception:
    EXCEL_AVAILABLE = False


# ── Re-exports from split files (backward compatibility) ──
from views.stock_theme import UNIFIED_QSS, apply_unified_theme, _sb_as_needed, _sb_always_on
from views.stock_helpers import (
    SHOP_TYPES, COMMON_FIELDS, SHOP_FIELDS,
    DynamicFieldManager, get_field_manager,
    ShopBrandingManager,
    ProductImageGrid, CollapsiblePanel,
    PersistentScrollTable, SmartSearchWorker,
)
from views.stock_dialogs import (
    ShopBrandingDialog, ProductFieldsManagerDialog,
    ColumnManagerDialog, BarcodeRenderer, QRRenderer, LabelPainter,
    AdvancedLabelDialog, FieldMappingDialog,
    ProductDetailPanel, ExpiryNotificationDialog,
)

__all__ = [
    'StockView',
    'UNIFIED_QSS', 'apply_unified_theme', '_sb_as_needed', '_sb_always_on',
    'SHOP_TYPES', 'COMMON_FIELDS', 'SHOP_FIELDS',
    'DynamicFieldManager', 'get_field_manager',
    'ShopBrandingManager',
    'ProductImageGrid', 'CollapsiblePanel', 'PersistentScrollTable', 'SmartSearchWorker',
    'ShopBrandingDialog', 'ProductFieldsManagerDialog', 'ColumnManagerDialog',
    'BarcodeRenderer', 'QRRenderer', 'LabelPainter',
    'AdvancedLabelDialog', 'FieldMappingDialog', 'ProductDetailPanel',
    'ExpiryNotificationDialog',
]

class StockView(QWidget):

    # ── Signals (ALL preserved - zero changes) ─────────────────
    product_saved = Signal(dict)
    product_updated = Signal(dict)
    product_deleted = Signal(int)
    product_searched = Signal(str, str)
    barcode_generated = Signal(int)
    barcode_viewed = Signal(int)
    barcode_printed = Signal(int)
    stock_transfer = Signal(dict)
    import_products = Signal(str)
    export_products = Signal()
    low_stock_alert = Signal()
    stock_history = Signal(int)
    barcode_scanned = Signal(str)
    product_edit_requested = Signal(int)
    import_with_mapping = Signal(str, dict)
    export_with_options = Signal(str, list)
    batch_update = Signal(dict)
    backup_database = Signal(str)
    theme_changed = Signal(str)
    auto_low_stock_check = Signal()
    batch_print_requested = Signal(str)
    refresh_dashboard_needed = Signal()
    history_refresh_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.fm = get_field_manager()
        self.supplier_names = []
        self.supplier_records = []
        self.product_names = []
        self.current_product_id = None
        self.current_theme = 'light'
        self.all_products = []
        self.filtered_products = []
        self.shop_info = ShopBrandingManager.load()

        # Column management
        self._table_columns = []  # [(key, label), ...]
        self._column_visible = {}  # {key: bool}
        self._load_column_settings()

        # Dynamic form widgets storage
        self._form_widgets = {}  # {field_key: widget}
        self._form_nav_widgets = []  # Ordered list for arrow navigation

        # Advanced filter state
        self._advanced_filters = {}

        # Language state (persisted)
        self._i18n = []  # list of (callable_setter, en, ur)
        self._ui_lang = QSettings('QureshiSoft', 'POS_System').value('stock_ui_language', 'en')
        if self._ui_lang not in ('en', 'ur'):
            self._ui_lang = 'en'

        self._setup_ui()
        apply_unified_theme(self)
        self._setup_fonts()
        self._setup_arrow_navigation()
        self._setup_barcode_scanner()
        self._setup_shortcuts()
        self._setup_tooltips()
        self._setup_icons()
        self._load_splitter_sizes()

        # Auto-check timers
        self._low_stock_timer = QTimer(self)
        self._low_stock_timer.timeout.connect(self._auto_check_low_stock)
        self._low_stock_timer.start(60_000)

        self._expiry_timer = QTimer(self)
        self._expiry_timer.timeout.connect(self._check_expiry_alerts)
        self._expiry_timer.start(300_000)  # Check every 5 minutes
        # Also check on startup after a short delay
        QTimer.singleShot(5000, self._check_expiry_alerts)

    # ── Language helpers ──────────────────────────────────────
    def _t(self, en, ur):
        return ur if self._ui_lang == 'ur' else en

    def _label_for(self, defn):
        en = defn.get('label_en', defn.get('label', ''))
        ur = defn.get('label_ur', en)
        return ur if self._ui_lang == 'ur' else en

    def _tr(self, setter, en, ur):
        self._i18n.append((setter, en, ur))
        setter(self._t(en, ur))

    def _retranslate_stock_ui(self):
        for setter, en, ur in self._i18n:
            try:
                setter(self._t(en, ur))
            except Exception:
                pass
        # Rebuild shop type combo items
        if hasattr(self, 'shop_type_combo'):
            current_st = self.shop_type_combo.currentData()
            self.shop_type_combo.blockSignals(True)
            self.shop_type_combo.clear()
            for st_key, st_names in SHOP_TYPES.items():
                label = self._t(st_names['en'], st_names['ur'])
                self.shop_type_combo.addItem(label, st_key)
            idx = self.shop_type_combo.findData(current_st)
            if idx >= 0:
                self.shop_type_combo.setCurrentIndex(idx)
            self.shop_type_combo.blockSignals(False)
        # Update form panel
        if hasattr(self, '_rebuild_form_panel'):
            self._rebuild_form_panel()
        # Update table columns
        if hasattr(self, '_rebuild_table_columns'):
            self._rebuild_table_columns()
        # Refresh filter combo display texts (static "All X" items have data keys, update their display)
        for combo, items in [
            ('filter_category', [('All Categories', 'تمام اقسام', 'All Categories')]),
            ('filter_brand', [('All Brands', 'تمام برانڈز', 'All Brands')]),
            ('filter_supplier', [('All Suppliers', 'تمام سپلائرز', 'All Suppliers')]),
            ('filter_location', [('All Locations', 'تمام مقامات', 'All Locations')]),
        ]:
            c = getattr(self, combo, None)
            if c:
                for i in range(c.count()):
                    d = c.itemData(i)
                    for en, ur, k in items:
                        if d == k:
                            c.setItemText(i, self._t(en, ur))
                            break
        # Refresh stock/expiry status combos
        if hasattr(self, 'filter_stock_status'):
            for i in range(self.filter_stock_status.count()):
                key = self.filter_stock_status.itemData(i)
                for en, ur, k in [
                    ('All Stock', 'تمام اسٹاک', 'All Stock'),
                    ('In Stock', 'اسٹاک میں', 'In Stock'),
                    ('Low Stock', 'کم اسٹاک', 'Low Stock'),
                    ('Out of Stock', 'ختم شدہ', 'Out of Stock'),
                ]:
                    if key == k:
                        self.filter_stock_status.setItemText(i, self._t(en, ur))
                        break
        if hasattr(self, 'filter_expiry_status'):
            for i in range(self.filter_expiry_status.count()):
                key = self.filter_expiry_status.itemData(i)
                for en, ur, k in [
                    ('All Expiry', 'تمام میعادیں', 'All Expiry'),
                    ('OK', 'ٹھیک', 'OK'),
                    ('Expiring Soon', 'ختم ہونے والی', 'Expiring Soon'),
                    ('Expired', 'ختم شدہ', 'Expired'),
                ]:
                    if key == k:
                        self.filter_expiry_status.setItemText(i, self._t(en, ur))
                        break
        # History type filter
        if hasattr(self, 'history_type_filter'):
            self.history_type_filter.setItemText(0, self._t('All', 'سب'))
            self.history_type_filter.setItemText(1, self._t('In', 'آمد'))
            self.history_type_filter.setItemText(2, self._t('Out', 'اخراج'))

    def _update_lang_button_text(self):
        self.lang_toggle_btn.setText('اردو' if self._ui_lang == 'en' else 'English')

    def _toggle_ui_language(self):
        self._ui_lang = 'ur' if self._ui_lang == 'en' else 'en'
        QSettings('QureshiSoft', 'POS_System').setValue('stock_ui_language', self._ui_lang)
        self._update_lang_button_text()
        self._retranslate_stock_ui()

    # ── Shop Type ──────────────────────────────────────────────
    def _on_shop_type_changed(self, index):
        st_key = self.shop_type_combo.itemData(index)
        if not st_key or st_key == self.fm.get_shop_type():
            return
        self.fm.save_shop_type(st_key)
        # Force field manager to reload enabled fields for new shop type
        self.fm._load_enabled_for_shop()
        self._column_visible = {}
        self._on_fields_changed()

    def _load_shop_info(self):
        self.shop_info = ShopBrandingManager.load()

    def _setup_fonts(self):
        from common.localization import get_urdu_font, _contains_urdu
        self._urdu_font = get_urdu_font(11)
        self.setFont(self._urdu_font)

    # ── Column Settings ──────────────────────────────────────
    def _load_column_settings(self):
        settings = self.fm.load_column_settings()
        if settings:
            self._column_visible = settings.get('visible', {})

    def _save_column_settings(self):
        self.fm.save_column_settings({'visible': self._column_visible})

    def _show_column_manager(self):
        """Kept for backward compatibility — the table now uses a fixed
        summary column set, and full product information is shown via the
        Product Details dialog. This method is intentionally a no-op."""
        return

    # ── Shortcuts (ALL preserved) ────────────────────────────
    def _setup_shortcuts(self):
        self._sc_save = QShortcut(QKeySequence.StandardKey.Save, self)
        self._sc_save.activated.connect(lambda: self.save_btn.click())
        self._sc_new = QShortcut(QKeySequence.StandardKey.New, self)
        self._sc_new.activated.connect(self.clear_form)
        self._sc_find = QShortcut(QKeySequence.StandardKey.Find, self)
        self._sc_find.activated.connect(lambda: self.search_name.setFocus())
        self._sc_dash = QShortcut(QKeySequence('Ctrl+D'), self)
        self._sc_dash.activated.connect(lambda: self.main_tabs.setCurrentIndex(0))
        self._sc_refresh = QShortcut(QKeySequence('F5'), self)
        self._sc_refresh.activated.connect(lambda: self.refresh_btn.click())
        self._sc_import = QShortcut(QKeySequence('Ctrl+I'), self)
        self._sc_import.activated.connect(lambda: self.import_btn.click())
        self._sc_delete = QShortcut(QKeySequence('Delete'), self)
        self._sc_delete.activated.connect(lambda: self.delete_btn.click())
        self._sc_edit = QShortcut(QKeySequence('Alt+E'), self)
        self._sc_edit.activated.connect(lambda: self.edit_btn.click())
        self._sc_enter = QShortcut(QKeySequence('Return'), self)
        self._sc_enter.activated.connect(self._on_enter_pressed)
        self._sc_labels = QShortcut(QKeySequence('Ctrl+L'), self)
        self._sc_labels.activated.connect(lambda: self.batch_label_btn.click())
        self._sc_process = QShortcut(QKeySequence('Ctrl+P'), self)
        self._sc_process.activated.connect(lambda: self.return_btn.click())
        self._sc_upload = QShortcut(QKeySequence('Ctrl+U'), self)
        self._sc_upload.activated.connect(lambda: self.upload_image_btn.click())
        self._sc_export = QShortcut(QKeySequence('Ctrl+E'), self)
        self._sc_export.activated.connect(lambda: self.export_btn.click())
        self._sc_panel = QShortcut(QKeySequence('Right'), self)
        self._sc_panel.activated.connect(self._toggle_form_panel)
        self._sc_srch_name = QShortcut(QKeySequence('N'), self)
        self._sc_srch_name.activated.connect(
            lambda: (self.search_name.setFocus(), self.search_name.selectAll()))
        self._sc_srch_barcode = QShortcut(QKeySequence('B'), self)
        self._sc_srch_barcode.activated.connect(
            lambda: (self.search_barcode.setFocus(), self.search_barcode.selectAll()))
        self._sc_srch_serial = QShortcut(QKeySequence('S'), self)
        self._sc_srch_serial.activated.connect(
            lambda: (self.search_serial.setFocus(), self.search_serial.selectAll()))

    def _show_shortcuts_dialog(self):
        dlg = QDialog(self)
        dlg.setWindowTitle('Keyboard Shortcuts / کی بورڈ شارٹ کٹس')
        dlg.setMinimumWidth(420)
        lay = QVBoxLayout(dlg)
        shortcuts = [
            ('Stock Management', [
                ('F5', 'Refresh / تازہ'),
                ('Ctrl+I', 'Import / درآمد'),
                ('Ctrl+E', 'Export / برآمد'),
                ('Ctrl+S', 'Save / سیو'),
                ('Enter', 'Save (new) / Update (edit)'),
                ('Alt+E', 'Edit / ترمیم'),
                ('Delete', 'Delete / حذف'),
                ('Ctrl+L', 'Print Labels / لیبل'),
                ('Ctrl+P', 'Process Return / واپسی'),
                ('Ctrl+U', 'Upload Image / تصویر'),
                ('Ctrl+F', 'Search / تلاش'),
                ('Ctrl+N', 'New / Clear Form'),
            ]),
            ('Navigation', [
                ('Right Arrow', 'Open/Close left panel / بائیں پینل'),
                ('N', 'Focus Name search / نام تلاش'),
                ('B', 'Focus Barcode search / بارکوڈ تلاش'),
                ('S', 'Focus Serial search / سیریل تلاش'),
                ('Up/Down', 'Navigate form fields / فارم میں حرکت'),
            ]),
            ('Label / Print Dialog', [
                ('F4', 'Print / پرنٹ'),
                ('P', 'Save as PDF'),
                ('J', 'Save as JPEG'),
                ('F3', 'Save as PNG'),
            ]),
        ]
        for section, items in shortcuts:
            hdr = QLabel(f'  {section}')
            hdr.setStyleSheet('background:#2c3e50;color:white;font-weight:bold;font-size:11px;padding:4px 6px;border-radius:3px;')
            lay.addWidget(hdr)
            tbl = QTableWidget(len(items), 2)
            tbl.setHorizontalHeaderLabels(['Key', 'Action / کام'])
            tbl.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
            tbl.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
            tbl.verticalHeader().setVisible(False)
            tbl.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
            tbl.setAlternatingRowColors(True)
            tbl.setShowGrid(False)
            tbl.setStyleSheet('font-size:10px;')
            for r, (key, action) in enumerate(items):
                key_item = QTableWidgetItem(key)
                key_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                key_item.setFont(QFont('Courier New', 9, QFont.Weight.Bold))
                key_item.setForeground(QColor('#2980b9'))
                tbl.setItem(r, 0, key_item)
                tbl.setItem(r, 1, QTableWidgetItem(action))
            tbl.setFixedHeight(len(items) * 26 + 28)
            lay.addWidget(tbl)
        close_btn = QPushButton('Close / بند کریں  [Esc]')
        close_btn.setMinimumHeight(32)
        close_btn.setStyleSheet('border-radius:4px;')
        close_btn.clicked.connect(dlg.close)
        QShortcut(QKeySequence('Escape'), dlg).activated.connect(dlg.close)
        lay.addWidget(close_btn)
        dlg.exec()

    def _toggle_form_panel(self):
        self._collapsible_form._toggle()

    def _on_enter_pressed(self):
        fm = get_field_manager()
        name_key = 'product_name' if fm.is_enabled('product_name') else 'name'
        name_widget = self._form_widgets.get(name_key)
        if name_widget and name_widget.text().strip():
            if self.current_product_id:
                self.edit_btn.click()
            else:
                self.save_btn.click()

    def _setup_tooltips(self):
        # Tooltips are now set during dynamic form creation
        pass

    def _setup_barcode_scanner(self):
        if 'barcode' in self._form_widgets:
            self._form_widgets['barcode'].returnPressed.connect(self._on_barcode_entered)

    def _on_barcode_entered(self):
        val = self._form_widgets.get('barcode')
        if val:
            text = val.text().strip()
            if text:
                self.barcode_scanned.emit(text)

    def _setup_icons(self):
        from common.icon_utils import set_icon
        # Toolbar
        set_icon(self.theme_toggle_btn, 'dark and light mode')
        set_icon(self.fields_manager_btn, 'settings')
        set_icon(self.lang_toggle_btn, 'language')
        if hasattr(self, 'branding_btn'):
            set_icon(self.branding_btn, 'shop branding')
        # Feature buttons
        set_icon(self.transfer_btn, 'transfer')
        set_icon(self.import_btn, 'import')
        set_icon(self.export_btn, 'export')
        set_icon(self.lowstock_alert_btn, 'inventory')
        set_icon(self.refresh_btn, 'refresh')
        set_icon(self.delete_btn, 'delete')
        set_icon(self.batch_label_btn, 'labels')
        set_icon(self.bulk_update_btn, 'bulk update')
        set_icon(self.backup_btn, 'backup')
        if hasattr(self, 'shortcuts_btn'):
            set_icon(self.shortcuts_btn, 'keyboard shortcuts')
        set_icon(self.history_btn, 'history')
        # Form buttons
        if hasattr(self, 'barcode_scan_btn'):
            set_icon(self.barcode_scan_btn, 'search')
        if hasattr(self, 'upload_image_btn'):
            set_icon(self.upload_image_btn, 'upload', '#333333')
        if hasattr(self, '_clear_image_btn'):
            set_icon(self._clear_image_btn, 'delete', '#333333')
        if hasattr(self, 'save_btn'):
            set_icon(self.save_btn, 'save', '#333333')
        if hasattr(self, 'edit_btn'):
            set_icon(self.edit_btn, 'edit', '#333333')
        if hasattr(self, 'cancel_btn'):
            set_icon(self.cancel_btn, 'cancel', '#333333')
        # View buttons
        if hasattr(self, '_view_table_btn'):
            set_icon(self._view_table_btn, 'table')
        if hasattr(self, '_view_image_btn'):
            set_icon(self._view_image_btn, 'image')
        if hasattr(self, '_view_history_btn'):
            set_icon(self._view_history_btn, 'history')
        # Filter
        if hasattr(self, 'clear_filters_btn'):
            set_icon(self.clear_filters_btn, 'cancel')
        if hasattr(self, 'expiry_alerts_btn'):
            set_icon(self.expiry_alerts_btn, 'reports')
        # Selection bars
        if hasattr(self, '_selection_btn'):
            set_icon(self._selection_btn, 'table')
        if hasattr(self, '_image_table_btn'):
            set_icon(self._image_table_btn, 'table')
        if hasattr(self, '_history_table_btn'):
            set_icon(self._history_table_btn, 'table')
        # History
        if hasattr(self, 'history_refresh_btn'):
            set_icon(self.history_refresh_btn, 'refresh')
        if hasattr(self, 'history_print_btn'):
            set_icon(self.history_print_btn, 'print')
        # Return
        if hasattr(self, 'return_btn'):
            set_icon(self.return_btn, 'cart-arrow-up-for return')
        # Dashboard
        if hasattr(self, 'refresh_dashboard_btn'):
            set_icon(self.refresh_dashboard_btn, 'refresh')

    def _focus_barcode_for_scan(self):
        w = self._form_widgets.get('barcode')
        if w:
            w.clear()
            w.setFocus()

    def _on_search_barcode_scanned(self):
        code = (self.sender().text() or '').strip()
        if not code:
            return
        prod = next((p for p in self.all_products
                     if str(p.get('barcode', '')).strip() == code
                     or str(p.get('code', '')).strip() == code), None)
        if prod:
            self._show_detail_panel(prod)
        else:
            self.barcode_scanned.emit(code)

    # ── Autocomplete setters (preserved) ─────────────────────
    def set_supplier_names(self, names):
        self.supplier_names = names
        widget = self._form_widgets.get('supplier_name')
        if widget:
            self._set_completer(widget, names)

    def set_search_autocomplete(self, items):
        self.product_names = items
        for w in (self.search_name, self.search_barcode, self.search_serial):
            self._set_completer(w, items)

    def set_product_autocomplete(self, items):
        for key in ['product_name', 'name', 'barcode', 'serial_number', 'serial']:
            w = self._form_widgets.get(key)
            if w:
                self._set_completer(w, items)

    def set_phone_numbers(self, phones):
        widget = self._form_widgets.get('supplier_phone')
        if widget:
            self._set_completer(widget, phones)

    def _autofill_supplier(self):
        w = self._form_widgets.get('supplier_name')
        if not w:
            return
        name = w.text().strip()
        if not name:
            return
        rec = next((s for s in getattr(self, 'supplier_records', [])
                    if str(s.get('name', '')).strip().lower() == name.lower()), None)
        if not rec:
            return
        mapping = {
            'supplier_phone': rec.get('phone', ''),
            'supplier_whatsapp': rec.get('phone', ''),
            'supplier_mobile': rec.get('phone', ''),
            'supplier_address': rec.get('address', ''),
            'supplier_email': rec.get('email', ''),
            'supplier_city': rec.get('city', ''),
        }
        for fkey, val in mapping.items():
            fw = self._form_widgets.get(fkey)
            if isinstance(fw, QLineEdit) and val and not fw.text().strip():
                fw.setText(str(val))

    def set_categories(self, cats):
        widget = self._form_widgets.get('category')
        if widget:
            self._set_completer(widget, cats)

    def _apply_all_autocompletes(self):
        fm = get_field_manager()
        TEXT_TYPES = {fm.TYPE_STRING, fm.TYPE_TEXT, fm.TYPE_LIST}
        for key, defn in fm.get_enabled_fields().items():
            if defn.get('type') not in TEXT_TYPES:
                continue
            w = self._form_widgets.get(key)
            if not isinstance(w, QLineEdit):
                continue
            dbf = defn.get('db_field', key)
            seen, values = set(), []
            for p in self.all_products:
                v = str(p.get(dbf, '') or '').strip()
                if v and v.lower() not in seen:
                    seen.add(v.lower())
                    values.append(v)
            if values:
                self._set_completer(w, sorted(values))
        if getattr(self, 'product_names', None):
            self.set_product_autocomplete(self.product_names)

    @staticmethod
    def _set_completer(widget, items):
        c = QCompleter(items)
        c.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        c.setFilterMode(Qt.MatchFlag.MatchContains)
        widget.setCompleter(c)

    # ── Arrow navigation ─────────────────────────────────────
    def _setup_arrow_navigation(self):
        if not hasattr(self, '_nav_widgets'):
            self._nav_widgets = []

    def _rebuild_nav_widgets(self):
        self._nav_widgets = []
        fm = get_field_manager()
        for key, defn in fm.get_enabled_fields().items():
            w = self._form_widgets.get(key)
            if w and isinstance(w, (QLineEdit, QSpinBox, QDoubleSpinBox, QDateEdit, QTextEdit, QComboBox)):
                self._nav_widgets.append(w)
                w.installEventFilter(self)
        # Always include the standard fields that exist
        for key in ['product_name', 'serial_number', 'barcode', 'purchase_price',
                    'retail_price', 'wholesale_price', 'stock_quantity', 'low_stock_alert',
                    'supplier_name', 'supplier_phone', 'warranty_period', 'category',
                    'batch_number', 'expiry_date', 'location']:
            w = self._form_widgets.get(key)
            if w and w not in self._nav_widgets:
                self._nav_widgets.append(w)
                w.installEventFilter(self)

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.FocusIn:
            if obj is self._form_widgets.get('serial_number'):
                w = self._form_widgets.get('serial_number')
                if w and not w.text():
                    self._generate_unique_serial()
            elif obj is self._form_widgets.get('barcode'):
                w = self._form_widgets.get('barcode')
                if w and not w.text():
                    self._generate_unique_barcode()
        elif event.type() == QEvent.Type.KeyPress and obj in self._nav_widgets:
            idx = self._nav_widgets.index(obj)
            key = event.key()
            if key == Qt.Key.Key_Down and idx < len(self._nav_widgets) - 1:
                nxt = self._nav_widgets[idx + 1]
                nxt.setFocus()
                self._ensure_visible(nxt)
                return True
            elif key == Qt.Key.Key_Up and idx > 0:
                prv = self._nav_widgets[idx - 1]
                prv.setFocus()
                self._ensure_visible(prv)
                return True
        return super().eventFilter(obj, event)

    def _ensure_visible(self, widget):
        sa = getattr(self, '_form_scroll', None)
        if sa is None:
            sa = self._collapsible_form._child.findChild(QScrollArea) if hasattr(self, '_collapsible_form') else None
        if sa is not None:
            try:
                sa.ensureWidgetVisible(widget, 0, 40)
            except Exception:
                pass

    def _generate_unique_serial(self):
        try:
            from models.product import Product
            pm = Product()
            while True:
                s = 'PRD-' + ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
                if not pm.get_by_code(s):
                    w = self._form_widgets.get('serial_number')
                    if w: w.setText(s)
                    break
        except Exception:
            w = self._form_widgets.get('serial_number')
            if w: w.setText('PRD-' + ''.join(random.choices(string.ascii_uppercase + string.digits, k=8)))

    def _generate_unique_barcode(self):
        try:
            from models.product import Product
            pm = Product()
            while True:
                b = ''.join(str(random.randint(0, 9)) for _ in range(12))
                if not pm.get_by_barcode(b):
                    w = self._form_widgets.get('barcode')
                    if w: w.setText(b)
                    break
        except Exception:
            w = self._form_widgets.get('barcode')
            if w: w.setText(''.join(str(random.randint(0, 9)) for _ in range(12)))

    # ── Splitter persistence ─────────────────────────────────
    def _save_splitter_sizes(self):
        if hasattr(self, 'stock_splitter'):
            s = QSettings('QureshiSoft', 'POS_System')
            if self._collapsible_form._expanded:
                s.setValue('stock_form_width', self.stock_splitter.sizes()[0])
            s.sync()

    def _load_splitter_sizes(self):
        if not hasattr(self, 'stock_splitter'):
            return
        s = QSettings('QureshiSoft', 'POS_System')
        saved = s.value('stock_form_width')
        try:
            w = int(saved)
        except (TypeError, ValueError):
            w = 0
        if w and w > 0:
            self.stock_splitter.setSizes([w, max(920 - w, 400)])
            self._collapsible_form._expanded = True
            self._collapsible_form._child_wrap.setVisible(True)
            self._collapsible_form._refresh_label()
        else:
            self.stock_splitter.setSizes([0, 920])

    # ══════════════════════════════════════════════════════════
    #  MAIN UI SETUP
    # ══════════════════════════════════════════════════════════
    def _setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(6, 6, 6, 6)
        root.setSpacing(4)

        top = QHBoxLayout()
        title = QLabel()
        title.setFont(QFont('Segoe UI', 15, QFont.Weight.Bold))
        self._tr(title.setText, 'Stock Management', 'اسٹاک مینجمنٹ')
        _tb_css = (
            'QPushButton{font-size:10px;padding:2px 6px;border-radius:4px;border:none;background:#2c3e50;color:#fff;}'
            'QPushButton:hover{background:#34495e;}'
            'QPushButton:pressed{background:#1a252f;}')

        self.theme_toggle_btn = QPushButton()
        self._tr(self.theme_toggle_btn.setText, 'Dark Mode', 'ڈارک موڈ')
        self.theme_toggle_btn.setFixedWidth(130)
        self.theme_toggle_btn.setStyleSheet(_tb_css)
        self.theme_toggle_btn.clicked.connect(self.toggle_theme)
        self.branding_btn = QPushButton()
        self.branding_btn.setFixedWidth(130)
        self._tr(self.branding_btn.setText, 'Shop Branding', 'دکان کی برانڈنگ')
        self.branding_btn.setStyleSheet(_tb_css)
        self.branding_btn.clicked.connect(self._open_branding_dialog)

        # Product Fields Manager button
        self.fields_manager_btn = QPushButton()
        self.fields_manager_btn.setFixedWidth(220)
        self.fields_manager_btn.setStyleSheet(_tb_css)
        self._tr(self.fields_manager_btn.setText, 'Product Fields Manager', 'پروڈکٹ فیلڈز مینیجر')
        self.fields_manager_btn.clicked.connect(self._show_fields_manager)

        # Language toggle button
        self.lang_toggle_btn = QPushButton()
        self.lang_toggle_btn.setFixedWidth(90)
        self.lang_toggle_btn.setStyleSheet(_tb_css)
        self.lang_toggle_btn.clicked.connect(self._toggle_ui_language)
        self._update_lang_button_text()

        # Shop Type selector
        self.shop_type_combo = QComboBox()
        self.shop_type_combo.setMinimumWidth(180)
        font12 = QFont('Segoe UI', 10)
        self.shop_type_combo.setFont(font12)
        current_st = self.fm.get_shop_type()
        for st_key, st_names in SHOP_TYPES.items():
            label = self._t(st_names['en'], st_names['ur'])
            self.shop_type_combo.addItem(label, st_key)
            if st_key == current_st:
                self.shop_type_combo.setCurrentIndex(self.shop_type_combo.count() - 1)
        self.shop_type_combo.currentIndexChanged.connect(self._on_shop_type_changed)

        shop_type_label = QLabel()
        self._tr(shop_type_label.setText, 'Shop Type', 'دکان کی قسم')
        top.addWidget(title)
        top.addStretch()
        top.addWidget(shop_type_label)
        top.addWidget(self.shop_type_combo)
        top.addWidget(self.fields_manager_btn)
        top.addWidget(self.lang_toggle_btn)
        top.addWidget(self.branding_btn)
        top.addWidget(self.theme_toggle_btn)
        root.addLayout(top)

        self.main_tabs = QTabWidget()
        self.stock_tab = QWidget()
        self.dashboard_tab = QWidget()
        self._build_stock_tab()
        self._build_dashboard_tab()
        self.main_tabs.addTab(self.stock_tab, 'Stock Management')
        self.main_tabs.addTab(self.dashboard_tab, 'Dashboard')
        root.addWidget(self.main_tabs)

    def _show_fields_manager(self):
        dlg = ProductFieldsManagerDialog(self)
        dlg.fields_changed.connect(self._on_fields_changed)
        dlg.exec()

    def _on_fields_changed(self):
        # Rebuild the product entry form to reflect the new enabled-field state.
        # Table columns are a fixed summary set and do not depend on which
        # fields are enabled — full product details live in ProductDetailPanel.
        self._rebuild_form_panel()
        self._save_column_settings()
        if self.all_products:
            self._update_table(self.filtered_products or self.all_products)

    def _rebuild_form_panel(self):
        form_scroll = self._collapsible_form._child.findChild(QScrollArea)
        if form_scroll:
            old = form_scroll.takeWidget()
            if old:
                old.setParent(None)
                old.deleteLater()
            self._form_widgets = {}
            self._form_scroll = form_scroll
            form_scroll.setWidget(self._create_dynamic_form())
        self._rebuild_nav_widgets()
        self._setup_barcode_scanner()
        self._apply_all_autocompletes()
        self._focus_first_field()

    def _focus_first_field(self):
        for w in self._nav_widgets:
            if w.isVisible() and w.isEnabled():
                w.setFocus()
                return

    def _open_branding_dialog(self):
        dlg = ShopBrandingDialog(self.shop_info, self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.shop_info = dlg.get_data()

    # ══════════════════════════════════════════════════════════
    #  STOCK TAB  (with Dynamic Form & Advanced Filters)
    # ══════════════════════════════════════════════════════════
    def _build_stock_tab(self):
        lay = QVBoxLayout(self.stock_tab)
        lay.setSpacing(4)

        self.stock_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.stock_splitter.setHandleWidth(6)
        self.stock_splitter.setChildrenCollapsible(False)

        form_panel = self._build_form_panel()
        self._collapsible_form = CollapsiblePanel(form_panel, self._t('Form', 'فارم'))

        self.stock_splitter.addWidget(self._collapsible_form)
        self.stock_splitter.addWidget(self._build_list_panel())
        self.stock_splitter.setSizes([0, 920])
        self._collapsible_form._expanded = False
        self._collapsible_form._child_wrap.setVisible(False)
        self._collapsible_form._refresh_label()
        self._collapsible_form.toggled.connect(
            lambda expanded: self.stock_splitter.setSizes([230, 690] if expanded else [0, 920]))
        self.stock_splitter.splitterMoved.connect(self._save_splitter_sizes)
        lay.addWidget(self.stock_splitter, 1)

        # Feature buttons row
        feat = QHBoxLayout()
        feat.setSpacing(3)
        _feat_css = (
            'QPushButton{font-size:10px;padding:2px 6px;border-radius:3px;border:none;background:#2c3e50;color:#fff;}'
            'QPushButton:hover{background:#34495e;}'
            'QPushButton:pressed{background:#1a252f;}')
        self.transfer_btn = QPushButton()
        self._tr(self.transfer_btn.setText, 'Transfer', 'تبادلہ')
        self.transfer_btn.setMinimumHeight(28)
        self.transfer_btn.setStyleSheet(_feat_css)
        feat.addWidget(self.transfer_btn)

        self.import_btn = QPushButton()
        self._tr(self.import_btn.setText, 'Import  (Ctrl+I)', 'درآمد  (Ctrl+I)')
        self.import_btn.setToolTip('Ctrl+I')
        self.import_btn.setMinimumHeight(28)
        self.import_btn.setStyleSheet(_feat_css)
        feat.addWidget(self.import_btn)

        self.export_btn = QPushButton()
        self._tr(self.export_btn.setText, 'Export  (Ctrl+E)', 'برآمد  (Ctrl+E)')
        self.export_btn.setToolTip('Ctrl+E')
        self.export_btn.setMinimumHeight(28)
        self.export_btn.setStyleSheet(_feat_css)
        feat.addWidget(self.export_btn)

        self.lowstock_alert_btn = QPushButton()
        self._tr(self.lowstock_alert_btn.setText, 'Low Stock', 'کم اسٹاک')
        self.lowstock_alert_btn.setMinimumHeight(28)
        self.lowstock_alert_btn.setStyleSheet(_feat_css)
        feat.addWidget(self.lowstock_alert_btn)

        self.refresh_btn = QPushButton()
        self._tr(self.refresh_btn.setText, 'Refresh  (F5)', 'تازہ کریں  (F5)')
        self.refresh_btn.setToolTip('F5')
        self.refresh_btn.setMinimumHeight(28)
        self.refresh_btn.setStyleSheet(_feat_css)
        feat.addWidget(self.refresh_btn)

        self.delete_btn = QPushButton()
        self._tr(self.delete_btn.setText, 'Delete  (Delete)', 'حذف کریں  (Delete)')
        self.delete_btn.setToolTip('Delete')
        self.delete_btn.setMinimumHeight(28)
        self.delete_btn.setStyleSheet(_feat_css)
        feat.addWidget(self.delete_btn)

        self.batch_label_btn = QPushButton()
        self._tr(self.batch_label_btn.setText, 'Labels  (Ctrl+L)', 'لیبل  (Ctrl+L)')
        self.batch_label_btn.setToolTip('Ctrl+L')
        self.batch_label_btn.setMinimumHeight(28)
        self.batch_label_btn.setStyleSheet(_feat_css)
        feat.addWidget(self.batch_label_btn)

        self.bulk_update_btn = QPushButton()
        self._tr(self.bulk_update_btn.setText, 'Bulk Update', 'یکساں اپ ڈیٹ')
        self.bulk_update_btn.setMinimumHeight(28)
        self.bulk_update_btn.setStyleSheet(_feat_css)
        feat.addWidget(self.bulk_update_btn)

        self.backup_btn = QPushButton()
        self._tr(self.backup_btn.setText, 'Backup', 'بیک اپ')
        self.backup_btn.setMinimumHeight(28)
        self.backup_btn.setStyleSheet(_feat_css)
        feat.addWidget(self.backup_btn)

        self.shortcuts_btn = QPushButton()
        self._tr(self.shortcuts_btn.setText, 'Shortcuts', 'شارٹ کٹس')
        self.shortcuts_btn.setMinimumHeight(28)
        self.shortcuts_btn.setStyleSheet(_feat_css)
        self.shortcuts_btn.clicked.connect(self._show_shortcuts_dialog)
        feat.addWidget(self.shortcuts_btn)
        lay.addLayout(feat)

        self.history_btn = QPushButton()
        self._tr(self.history_btn.setText, 'History', 'تاریخ')
        self.history_btn.setMinimumHeight(28)
        self.history_btn.setStyleSheet(_feat_css)
        self.history_btn.setEnabled(False)
        self.history_btn.setToolTip(self._t('History is available in the History tab above', 'ہسٹری اوپر والے ٹیب میں دستیاب ہے'))
        self.bulk_update_btn.clicked.connect(self._show_bulk_update_dialog)
        self.backup_btn.clicked.connect(self._show_backup_dialog)
        self.batch_label_btn.clicked.connect(self._show_batch_label_dialog)

    # ── DYNAMIC FORM PANEL ───────────────────────────────────
    def _build_form_panel(self) -> QWidget:
        panel = QWidget()
        outer = QVBoxLayout(panel)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(_sb_always_on())
        scroll.setVerticalScrollBarPolicy(_sb_always_on())
        scroll.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        scroll.setStyleSheet(self._scrollbar_css())

        form_widget = self._create_dynamic_form()
        scroll.setWidget(form_widget)
        outer.addWidget(scroll)
        return panel

    def _create_dynamic_form(self) -> QWidget:
        """Create the product form dynamically based on enabled fields.

        Layout: Each row contains a vertical label stack (English on first line,
        Urdu on second line) on the left, and the input control on the right,
        on the same row as the Urdu label. This narrows the form panel.
        """
        form_widget = QWidget()
        form_widget.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        fl = QGridLayout(form_widget)
        fl.setVerticalSpacing(1)
        fl.setHorizontalSpacing(4)
        fl.setContentsMargins(2, 2, 2, 2)

        fm = get_field_manager()
        enabled = fm.get_enabled_fields()
        row = 0

        # Reset the widget map so disabled fields are removed cleanly
        self._form_widgets = {}

        def make_lineedit(placeholder=''):
            w = QLineEdit()
            w.setPlaceholderText(placeholder)
            w.setMinimumHeight(20)
            w.setMaximumHeight(20)
            w.setStyleSheet('font-size:9px; padding:1px 2px;')
            return w

        def make_float_spin():
            w = QLineEdit()
            w.setPlaceholderText('0.00')
            w.setMinimumHeight(20)
            w.setMaximumHeight(20)
            w.setStyleSheet('font-size:9px; padding:1px 2px;')
            w.setValidator(QDoubleValidator(0.0, 99_999_999.0, 2))
            return w

        def make_int_spin():
            w = QLineEdit()
            w.setPlaceholderText('0')
            w.setMinimumHeight(20)
            w.setMaximumHeight(20)
            w.setStyleSheet('font-size:9px; padding:1px 2px;')
            w.setValidator(QDoubleValidator(0, 99_999_999, 0))
            return w

        def make_label_stack(text):
            """Single-line label showing the current language text."""
            stack = QWidget()
            v = QVBoxLayout(stack)
            v.setContentsMargins(0, 0, 0, 0)
            v.setSpacing(0)
            lbl = QLabel(text)
            lbl.setStyleSheet('font-size:9px; color:#222; font-weight:bold;')
            lbl.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            v.addWidget(lbl)
            stack.setMinimumHeight(24)
            stack.setMaximumHeight(24)
            return stack

        def make_boolean_stack(en, ur):
            """Boolean row: a single-language label on the left, checkbox on the right."""
            wrap = QWidget()
            h = QHBoxLayout(wrap)
            h.setContentsMargins(0, 0, 0, 0)
            h.setSpacing(4)
            h.addWidget(make_label_stack(self._t(en, ur)))
            cb = QCheckBox()
            cb.setChecked(False)
            h.addWidget(cb, 1)
            wrap.setMinimumHeight(24)
            wrap.setMaximumHeight(24)
            return wrap, cb

        def make_textarea(en, ur, placeholder=''):
            stack = make_label_stack(self._t(en, ur))
            te = QTextEdit()
            te.setPlaceholderText(placeholder or self._t(en, ur))
            te.setMaximumHeight(60)
            te.setMinimumHeight(40)
            te.setStyleSheet('font-size:9px; padding:1px 2px;')
            return stack, te

        # Build form rows for each enabled field
        for key, defn in enabled.items():
            ftype = defn['type']
            label_en = defn.get('label_en', defn.get('label', ''))
            label_ur = defn.get('label_ur', '')
            cur_label = self._label_for(defn)

            if ftype == fm.TYPE_DATE:
                stack = make_label_stack(cur_label)
                fl.addWidget(stack, row, 0)
                w = QDateEdit()
                w.setCalendarPopup(True)
                w.setDate(QDate.currentDate().addYears(1))
                w.setDisplayFormat('dd/MM/yyyy')
                w.setMinimumHeight(32)
                w.setMaximumHeight(32)
                w.setToolTip(cur_label)
                self._form_widgets[key] = w
                fl.addWidget(w, row, 1)
                row += 1
            elif ftype == fm.TYPE_TEXT:
                stack, w = make_textarea(label_en, label_ur, cur_label)
                fl.addWidget(stack, row, 0)
                w.setToolTip(cur_label)
                self._form_widgets[key] = w
                fl.addWidget(w, row, 1)
                row += 1
            elif ftype == fm.TYPE_IMAGE:
                # Image is handled separately at the bottom
                continue
            elif ftype == fm.TYPE_LIST:
                stack = make_label_stack(cur_label)
                fl.addWidget(stack, row, 0)
                w = make_lineedit(self._t('Comma-separated values', 'کوما سے الگ کردہ اقدار'))
                w.setToolTip(cur_label)
                self._form_widgets[key] = w
                fl.addWidget(w, row, 1)
                row += 1
            elif ftype == fm.TYPE_BOOLEAN:
                wrap, cb = make_boolean_stack(label_en, label_ur)
                self._form_widgets[key] = cb
                cb.setToolTip(cur_label)
                fl.addWidget(wrap, row, 0, 1, 2)
                row += 1
            elif ftype == fm.TYPE_FLOAT:
                stack = make_label_stack(cur_label)
                fl.addWidget(stack, row, 0)
                w = make_float_spin()
                w.setToolTip(cur_label)
                self._form_widgets[key] = w
                fl.addWidget(w, row, 1)
                if key in ['purchase_price', 'retail_price', 'wholesale_price',
                           'tax_percentage', 'discount_percentage']:
                    w.textChanged.connect(self._auto_calculate_financials)
                row += 1
            elif ftype == fm.TYPE_INTEGER:
                stack = make_label_stack(cur_label)
                fl.addWidget(stack, row, 0)
                w = make_int_spin()
                w.setToolTip(cur_label)
                self._form_widgets[key] = w
                fl.addWidget(w, row, 1)
                row += 1
            else:  # TYPE_STRING and default
                stack = make_label_stack(cur_label)
                fl.addWidget(stack, row, 0)
                w = make_lineedit(cur_label)
                w.setToolTip(cur_label)
                self._form_widgets[key] = w
                if key == 'barcode':
                    bc_row = QWidget()
                    bch = QHBoxLayout(bc_row)
                    bch.setContentsMargins(0, 0, 0, 0)
                    bch.setSpacing(4)
                    bch.addWidget(w, 1)
                    self.barcode_scan_btn = QPushButton()
                    self._tr(self.barcode_scan_btn.setText, '📷 Scan/Add', '📷 اسکین/شامل')
                    self.barcode_scan_btn.setToolTip(self._t('Scan or type a barcode', 'بارکوڈ اسکین یا ٹائپ کریں'))
                    self.barcode_scan_btn.clicked.connect(self._focus_barcode_for_scan)
                    bch.addWidget(self.barcode_scan_btn)
                    fl.addWidget(bc_row, row, 1)
                elif key == 'supplier_name':
                    fl.addWidget(w, row, 1)
                    w.editingFinished.connect(self._autofill_supplier)
                    comp = w.completer()
                    if comp:
                        comp.activated.connect(lambda _t: self._autofill_supplier())
                else:
                    fl.addWidget(w, row, 1)
                row += 1

        # Special: Expiry enable checkbox + date (if expiry_date is enabled)
        if 'expiry_date' in enabled:
            stack = make_label_stack(self._t('Expiry Enable', 'میعاد فعال'))
            fl.addWidget(stack, row, 0)
            exp_row = QWidget()
            eh = QHBoxLayout(exp_row)
            eh.setContentsMargins(0, 0, 0, 0)
            eh.setSpacing(4)
            self.expiry_checkbox = QCheckBox()
            self._tr(self.expiry_checkbox.setText, 'Enable', 'فعال')
            self.expiry_checkbox.setChecked(True)
            eh.addWidget(self.expiry_checkbox)
            expiry_widget = self._form_widgets.get('expiry_date')
            if expiry_widget:
                self.expiry_checkbox.toggled.connect(expiry_widget.setEnabled)
                eh.addWidget(expiry_widget, 1)
            else:
                eh.addStretch(1)
            exp_row.setMinimumHeight(32)
            exp_row.setMaximumHeight(32)
            fl.addWidget(exp_row, row, 1)
            row += 1

        # Image upload row (if product_image enabled)
        if 'product_image' in enabled:
            stack = make_label_stack(self._t('Image', 'تصویر'))
            fl.addWidget(stack, row, 0)
            img_row = QWidget()
            ih = QHBoxLayout(img_row)
            ih.setContentsMargins(0, 0, 0, 0)
            ih.setSpacing(2)
            self.image_path = QLineEdit()
            self.image_path.setReadOnly(True)
            self.image_path.setMinimumHeight(28)
            self.image_path.setMaximumHeight(28)
            self.image_path.setStyleSheet('font-size:8px;')

            def _ico(name):
                base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                name_only = name.rsplit('.', 1)[0]
                for folder in ['Assist/icon', 'assets/icons']:
                    for ext in ['.svg', '.png', '.ico']:
                        p = os.path.join(base, folder, name_only + ext)
                        if os.path.isfile(p):
                            return QIcon(p)
                return QIcon()

            _img_btn = (
                'QPushButton{border:none;border-radius:4px;min-width:26px;min-height:26px;max-width:26px;max-height:26px;}'
                'QPushButton:hover{background:#e0e4e8;border:1px solid #ccc;}'
                'QPushButton:pressed{background:#c8ccd0;}')

            self.upload_image_btn = QPushButton()
            self.upload_image_btn.setFixedSize(26, 26)
            self.upload_image_btn.setIcon(_ico('upload.ico'))
            self.upload_image_btn.setIconSize(QSize(18, 18))
            self.upload_image_btn.setToolTip(self._t('Upload Image  (Ctrl+U)', 'تصویر اپ لوڈ  (Ctrl+U)'))
            self.upload_image_btn.setStyleSheet(_img_btn)
            self.upload_image_btn.clicked.connect(self.show_image_upload)
            self._clear_image_btn = QPushButton()
            self._clear_image_btn.setFixedSize(26, 26)
            self._clear_image_btn.setIcon(_ico('delete.ico'))
            self._clear_image_btn.setIconSize(QSize(18, 18))
            self._clear_image_btn.setToolTip(self._t('Remove image', 'تصویر ہٹائیں'))
            self._clear_image_btn.setStyleSheet(_img_btn)
            self._clear_image_btn.clicked.connect(lambda: self.image_path.clear())
            ih.addWidget(self.image_path, 1)
            ih.addWidget(self.upload_image_btn)
            ih.addWidget(self._clear_image_btn)
            img_row.setMinimumHeight(32)
            img_row.setMaximumHeight(32)
            fl.addWidget(img_row, row, 1)
            row += 1
        else:
            self.image_path = QLineEdit()
            self.image_path.setVisible(False)
            self.upload_image_btn = QPushButton()
            self.upload_image_btn.setVisible(False)
            self._clear_image_btn = QPushButton()
            self._clear_image_btn.setVisible(False)

        # Action buttons row — icon-only with tooltips
        btn_row = QHBoxLayout()
        btn_row.setSpacing(4)

        _act_css = (
            'QPushButton{font-size:1px;border:none;border-radius:4px;min-width:28px;min-height:28px;max-width:28px;max-height:28px;}'
            'QPushButton:hover{background:#e0e4e8;border:1px solid #ccc;}'
            'QPushButton:pressed{background:#c8ccd0;}')

        self.save_btn = QPushButton()
        self.save_btn.setToolTip('Save  (Ctrl+S)\nمحفوظ کریں')
        self.save_btn.setStyleSheet(_act_css)
        self.save_btn.clicked.connect(lambda: self.product_saved.emit(self.get_form_data()))

        self.edit_btn = QPushButton()
        self.edit_btn.setToolTip('Update  (Enter)\nاپ ڈیٹ')
        self.edit_btn.setStyleSheet(_act_css)
        self.edit_btn.clicked.connect(lambda: self.product_updated.emit(self.get_form_data()))

        self.cancel_btn = QPushButton()
        self.cancel_btn.setToolTip('Cancel  (Ctrl+N)\nمنسوخ کریں')
        self.cancel_btn.setStyleSheet(_act_css)
        self.cancel_btn.clicked.connect(self.clear_form)

        btn_row.addWidget(self.save_btn)
        btn_row.addWidget(self.edit_btn)
        btn_row.addWidget(self.cancel_btn)
        fl.addLayout(btn_row, row, 0, 1, 2)

        # Make the input column expand to fill available width
        fl.setColumnStretch(0, 0)
        fl.setColumnStretch(1, 1)

        self._rebuild_nav_widgets()
        self._apply_all_autocompletes()
        # Ensure supplier_name auto-fill is connected (regardless of field type)
        sup_w = self._form_widgets.get('supplier_name')
        if isinstance(sup_w, QLineEdit):
            sup_w.editingFinished.connect(self._autofill_supplier)
            comp = sup_w.completer()
            if comp:
                comp.activated.connect(lambda _t: self._autofill_supplier())
        return form_widget

    # ── Auto-calculation: Tax, Profit, Cost Price ────────────
    def _auto_calculate_financials(self):
        """Auto-calculate tax, cost price, profit when pricing fields change."""
        fm = get_field_manager()
        if not fm.is_enabled('purchase_price'):
            return

        purchase_widget = self._form_widgets.get('purchase_price')
        retail_widget = self._form_widgets.get('retail_price')
        wholesale_widget = self._form_widgets.get('wholesale_price')
        tax_widget = self._form_widgets.get('tax_percentage')
        discount_widget = self._form_widgets.get('discount_percentage')

        try:
            purchase = float(purchase_widget.text() or 0) if purchase_widget else 0
            retail = float(retail_widget.text() or 0) if retail_widget else 0
            wholesale = float(wholesale_widget.text() or 0) if wholesale_widget else 0
            tax_pct = float(tax_widget.text() or 0) if tax_widget else 0
            discount_pct = float(discount_widget.text() or 0) if discount_widget else 0
        except ValueError:
            return

        tax_amount = fm.calculate_tax_amount(purchase, tax_pct)
        cost_price = fm.calculate_cost_price(purchase, tax_amount)
        profit = fm.calculate_profit(retail, cost_price)
        profit_pct = fm.calculate_profit_percentage(profit, cost_price)
        ws_profit = fm.calculate_wholesale_profit(wholesale, cost_price)
        ws_profit_pct = fm.calculate_profit_percentage(ws_profit, cost_price)
        discount_amt = fm.calculate_discount_amount(retail, discount_pct)
        final_price = fm.calculate_final_sale_price(retail, discount_amt)

        # Update computed fields if they exist and are enabled
        updates = {
            'tax_amount': tax_amount,
            'cost_price': cost_price,
            'profit': profit,
            'profit_percentage': profit_pct,
            'wholesale_profit': ws_profit,
            'wholesale_profit_percentage': ws_profit_pct,
            'discount': discount_amt,
            'final_sale_price': final_price,
        }

        for key, value in updates.items():
            w = self._form_widgets.get(key)
            if w and fm.is_enabled(key):
                w.setText(f'{value:.2f}')

    # ── LIST PANEL (with Advanced Filters) ───────────────────
    def _build_list_panel(self) -> QWidget:
        panel = QWidget()
        lay = QVBoxLayout(panel)
        lay.setSpacing(4)

        # Advanced Filters Row
        filters_grp = QGroupBox()
        self._tr(filters_grp.setTitle, 'Advanced Filters', 'جدید فلٹرز')
        filters_grp.setStyleSheet(
            'QGroupBox{font-size:10px; font-weight:bold; color:#2c3e50; padding-top:4px;}'
            'QGroupBox::title{subcontrol-origin:margin; left:6px; padding:0 4px;}')
        flt_main = QVBoxLayout(filters_grp)
        flt_main.setSpacing(4)
        flt_main.setContentsMargins(6, 8, 6, 6)

        # Row 1: Category, Brand, Supplier, Stock Status
        flt_row1 = QHBoxLayout()
        flt_row1.setSpacing(4)

        self.filter_category = QComboBox()
        self.filter_category.addItem(self._t('All Categories', 'تمام اقسام'), 'All Categories')
        self.filter_category.setMaximumWidth(140)
        cat_label = QLabel()
        self._tr(cat_label.setText, 'Category:', 'قسم:')
        flt_row1.addWidget(cat_label)
        flt_row1.addWidget(self.filter_category)

        self.filter_brand = QComboBox()
        self.filter_brand.addItem(self._t('All Brands', 'تمام برانڈز'), 'All Brands')
        self.filter_brand.setMaximumWidth(120)
        brand_label = QLabel()
        self._tr(brand_label.setText, 'Brand:', 'برانڈ:')
        flt_row1.addWidget(brand_label)
        flt_row1.addWidget(self.filter_brand)

        self.filter_supplier = QComboBox()
        self.filter_supplier.addItem(self._t('All Suppliers', 'تمام سپلائرز'), 'All Suppliers')
        self.filter_supplier.setMaximumWidth(140)
        sup_label = QLabel()
        self._tr(sup_label.setText, 'Supplier:', 'سپلائر:')
        flt_row1.addWidget(sup_label)
        flt_row1.addWidget(self.filter_supplier)

        self.filter_stock_status = QComboBox()
        for en, ur, key in [
            ('All Stock', 'تمام اسٹاک', 'All Stock'),
            ('In Stock', 'اسٹاک میں', 'In Stock'),
            ('Low Stock', 'کم اسٹاک', 'Low Stock'),
            ('Out of Stock', 'ختم شدہ', 'Out of Stock'),
        ]:
            self.filter_stock_status.addItem(self._t(en, ur), key)
        self.filter_stock_status.setMaximumWidth(120)
        stk_label = QLabel()
        self._tr(stk_label.setText, 'Stock:', 'اسٹاک:')
        flt_row1.addWidget(stk_label)
        flt_row1.addWidget(self.filter_stock_status)

        self.filter_expiry_status = QComboBox()
        for en, ur, key in [
            ('All Expiry', 'تمام میعادیں', 'All Expiry'),
            ('OK', 'ٹھیک', 'OK'),
            ('Expiring Soon', 'ختم ہونے والی', 'Expiring Soon'),
            ('Expired', 'ختم شدہ', 'Expired'),
        ]:
            self.filter_expiry_status.addItem(self._t(en, ur), key)
        self.filter_expiry_status.setMaximumWidth(130)
        exp_label = QLabel()
        self._tr(exp_label.setText, 'Expiry:', 'میعاد:')
        flt_row1.addWidget(exp_label)
        flt_row1.addWidget(self.filter_expiry_status)

        flt_row1.addStretch()
        flt_main.addLayout(flt_row1)

        # Row 2: Profit Range, Date Range, Location, Compatible Model
        flt_row2 = QHBoxLayout()
        flt_row2.setSpacing(4)

        self.filter_profit_min = QLineEdit()
        self._tr(self.filter_profit_min.setPlaceholderText, 'Min Profit', 'کم از کم منافع')
        self.filter_profit_min.setMaximumWidth(80)
        self.filter_profit_max = QLineEdit()
        self._tr(self.filter_profit_max.setPlaceholderText, 'Max Profit', 'زیادہ سے زیادہ منافع')
        self.filter_profit_max.setMaximumWidth(80)
        profit_label = QLabel()
        self._tr(profit_label.setText, 'Profit:', 'منافع:')
        flt_row2.addWidget(profit_label)
        flt_row2.addWidget(self.filter_profit_min)
        flt_row2.addWidget(self.filter_profit_max)

        self.filter_location = QComboBox()
        self.filter_location.addItem(self._t('All Locations', 'تمام مقامات'), 'All Locations')
        self.filter_location.setMaximumWidth(130)
        loc_label = QLabel()
        self._tr(loc_label.setText, 'Location:', 'مقام:')
        flt_row2.addWidget(loc_label)
        flt_row2.addWidget(self.filter_location)

        self.filter_model = QLineEdit()
        self._tr(self.filter_model.setPlaceholderText, 'Model / Compatible', 'ماڈل / مطابق')
        self.filter_model.setMaximumWidth(140)
        model_label = QLabel()
        self._tr(model_label.setText, 'Model:', 'ماڈل:')
        flt_row2.addWidget(model_label)
        flt_row2.addWidget(self.filter_model)

        self.clear_filters_btn = QPushButton()
        self._tr(self.clear_filters_btn.setText, 'Clear All', 'سب صاف کریں')
        self.clear_filters_btn.setFixedWidth(70)
        self.clear_filters_btn.setStyleSheet(
            'QPushButton{font-size:9px;border-radius:3px;border:1px solid transparent;}'
            'QPushButton:hover{background:#e0e4e8;border:1px solid #aab;}'
            'QPushButton:pressed{background:#c8ccd0;}')
        self.clear_filters_btn.clicked.connect(self._clear_filters)
        flt_row2.addWidget(self.clear_filters_btn)
        flt_row2.addStretch()
        flt_main.addLayout(flt_row2)

        lay.addWidget(filters_grp)

        # Connect filter signals
        self.filter_category.currentTextChanged.connect(self._apply_filters)
        self.filter_brand.currentTextChanged.connect(self._apply_filters)
        self.filter_supplier.currentTextChanged.connect(self._apply_filters)
        self.filter_stock_status.currentTextChanged.connect(self._apply_filters)
        self.filter_expiry_status.currentTextChanged.connect(self._apply_filters)
        self.filter_profit_min.textChanged.connect(self._apply_filters)
        self.filter_profit_max.textChanged.connect(self._apply_filters)
        self.filter_location.currentTextChanged.connect(self._apply_filters)
        self.filter_model.textChanged.connect(self._apply_filters)

        # Search Row
        srch_row = QHBoxLayout()
        srch_row.setSpacing(6)
        search_label = QLabel()
        self._tr(search_label.setText, 'Search:', 'تلاش:')
        srch_row.addWidget(search_label)
        self.search_name = QLineEdit()
        self._tr(self.search_name.setPlaceholderText, 'Smart Search - Name, Barcode, Serial, SKU, Model...', 'سمارٹ تلاش - نام، بارکوڈ، سیریل، SKU، ماڈل...')
        self.search_name.setMinimumHeight(30)
        self.search_name.textChanged.connect(self._on_smart_search)
        self.search_name.returnPressed.connect(self._on_search_barcode_scanned)
        srch_row.addWidget(self.search_name, 1)

        self.search_barcode = QLineEdit()
        self._tr(self.search_barcode.setPlaceholderText, 'Barcode...', 'بارکوڈ...')
        self.search_barcode.setMinimumHeight(30)
        self.search_barcode.setMaximumWidth(150)
        self.search_barcode.returnPressed.connect(self._on_search_barcode_scanned)
        srch_row.addWidget(self.search_barcode)

        self.search_serial = QLineEdit()
        self._tr(self.search_serial.setPlaceholderText, 'Serial...', 'سیریل...')
        self.search_serial.setMinimumHeight(30)
        self.search_serial.setMaximumWidth(140)
        srch_row.addWidget(self.search_serial)

        # Expiry alerts button
        self.expiry_alerts_btn = QPushButton()
        self._tr(self.expiry_alerts_btn.setText, 'Expiry Alerts', 'میعاد کے الرٹس')
        self.expiry_alerts_btn.setMinimumHeight(30)
        self.expiry_alerts_btn.setMaximumWidth(110)
        self.expiry_alerts_btn.setStyleSheet(
            'QPushButton{font-weight:bold;font-size:9px;border-radius:3px;border:none;background:#2c3e50;color:#fff;}'
            'QPushButton:hover{background:#34495e;}'
            'QPushButton:pressed{background:#1a252f;}')
        self.expiry_alerts_btn.clicked.connect(self._show_expiry_dialog)
        srch_row.addWidget(self.expiry_alerts_btn)

        srch_row.addStretch()
        lay.addLayout(srch_row)

        # View toggle
        view_row = QHBoxLayout()
        view_row.setSpacing(6)
        view_label = QLabel()
        self._tr(view_label.setText, 'View:', 'منظر:')
        view_row.addWidget(view_label)
        self._view_table_btn = QPushButton()
        self._tr(self._view_table_btn.setText, 'Table', 'ٹیبل')
        self._view_image_btn = QPushButton()
        self._tr(self._view_image_btn.setText, 'Images', 'تصاویر')
        self._view_table_btn.setCheckable(True)
        self._view_image_btn.setCheckable(True)
        self._view_table_btn.setChecked(True)
        self._view_table_btn.setFixedHeight(26)
        self._view_image_btn.setFixedHeight(26)
        _vcs = (
            'QPushButton:checked{font-weight:bold;background:#34495e;border:none;}'
            'QPushButton{border-radius:3px;border:none;background:#2c3e50;color:#fff;}'
            'QPushButton:hover{background:#34495e;}'
            'QPushButton:pressed{background:#1a252f;}')
        self._view_table_btn.setStyleSheet(_vcs)
        self._view_image_btn.setStyleSheet(_vcs)
        self._view_history_btn = QPushButton()
        self._tr(self._view_history_btn.setText, 'History', 'ہسٹری')
        self._view_history_btn.setCheckable(True)
        self._view_history_btn.setFixedHeight(26)
        self._view_history_btn.setStyleSheet(_vcs)
        self._view_history_btn.clicked.connect(lambda: self._set_view('history'))
        self._view_table_btn.clicked.connect(lambda: self._set_view('table'))
        self._view_image_btn.clicked.connect(lambda: self._set_view('image'))
        view_row.addWidget(self._view_table_btn)
        view_row.addWidget(self._view_image_btn)
        view_row.addWidget(self._view_history_btn)
        view_row.addStretch()
        lay.addLayout(view_row)

        # Stacked widget: Table / Image Grid
        self._view_stack = QStackedWidget()

        # Table view
        tbl_widget = QWidget()
        tbl_lay = QVBoxLayout(tbl_widget)
        tbl_lay.setContentsMargins(0, 0, 0, 0)
        self.products_table = PersistentScrollTable()
        self.products_table.setMinimumWidth(500)
        self.products_table.setMinimumHeight(240)
        self.products_table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.products_table.setStyleSheet(
            'QTableWidget{gridline-color:#ddd;font-size:11px;}\n'
            'QTableWidget::item{padding:3px 5px;}\n'
            'QHeaderView::section{background:#2c3e50;color:#ffffff;font-weight:bold;padding:5px 4px;'
            'border-bottom:2px solid #1a252f;border-right:1px solid #3d5166;}'
            'QHeaderView::section:hover{background:#34495e;}'
            'QTableCornerButton::section{background:#2c3e50;border-bottom:2px solid #1a252f;border-right:1px solid #3d5166;}'
            + self._scrollbar_css())
        self.products_table.verticalHeader().setStyleSheet(
            'QHeaderView::section{background:#ecf0f1;color:#2c3e50;font-weight:bold;'
            'border-bottom:1px solid #bdc3c7;border-right:2px solid #bdc3c7;padding:2px 4px;}')

        self._setup_table_columns()
        self.products_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.products_table.setAlternatingRowColors(True)
        self.products_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.products_table.setSelectionMode(QTableWidget.SelectionMode.ExtendedSelection)
        self.products_table.verticalHeader().setDefaultSectionSize(48)
        self.products_table.cellDoubleClicked.connect(self._on_table_double_click)

        tbl_lay.addWidget(self.products_table)
        self._view_stack.addWidget(tbl_widget)

        # Image grid view (with selection bar)
        img_widget = QWidget()
        img_lay = QVBoxLayout(img_widget)
        img_lay.setContentsMargins(0, 0, 0, 0)
        img_lay.setSpacing(0)
        self._image_grid = ProductImageGrid()
        self._image_grid.product_activated.connect(self._show_detail_panel)
        img_lay.addWidget(self._image_grid, 1)
        self._image_sel_bar = QWidget()
        self._image_sel_bar.setVisible(False)
        isl = QHBoxLayout(self._image_sel_bar)
        isl.setContentsMargins(4, 2, 4, 2)
        img_sel_lbl = QLabel()
        self._tr(img_sel_lbl.setText, 'Selected', 'منتخب')
        img_sel_lbl.setStyleSheet('font-size:9px;color:#555;')
        isl.addWidget(img_sel_lbl)
        self._image_sel_count = QLabel('0')
        self._image_sel_count.setStyleSheet('font-size:9px;font-weight:bold;color:#2c3e50;')
        isl.addWidget(self._image_sel_count)
        isl.addStretch()
        self._image_table_btn = QPushButton()
        self._tr(self._image_table_btn.setText, 'Table', 'ٹیبل')
        self._image_table_btn.setFixedSize(80, 26)
        self._image_table_btn.setStyleSheet(
            'QPushButton{font-size:9px;padding:2px 6px;border-radius:3px;border:none;background:#2c3e50;color:#fff;font-weight:bold;}'
            'QPushButton:hover{background:#34495e;}'
            'QPushButton:pressed{background:#1a252f;}')
        self._image_table_btn.clicked.connect(self._show_image_selection_table)
        isl.addWidget(self._image_table_btn)
        img_lay.addWidget(self._image_sel_bar)
        self._image_grid.selection_changed.connect(self._on_image_selection_changed)
        self._view_stack.addWidget(img_widget)

        # History page (index 2) with toolbar
        hist_widget = QWidget()
        hist_lay = QVBoxLayout(hist_widget)
        hist_lay.setContentsMargins(0, 0, 0, 0)
        hist_bar = QHBoxLayout()
        hist_bar.setContentsMargins(8, 6, 8, 6)
        hist_bar.setSpacing(10)
        hist_title = QLabel()
        self._tr(hist_title.setText, 'Stock History', 'اسٹاک ہسٹری')
        hist_title.setStyleSheet('font-weight:bold;font-size:13px;')
        hist_bar.addWidget(hist_title)
        hist_bar.addStretch(1)
        hist_flt_lbl = QLabel()
        self._tr(hist_flt_lbl.setText, 'Type:', 'قسم:')
        hist_bar.addWidget(hist_flt_lbl)
        self.history_type_filter = QComboBox()
        self.history_type_filter.setMinimumWidth(120)
        self.history_type_filter.addItem(self._t('All', 'سب'), None)
        self.history_type_filter.addItem(self._t('In', 'آمد'), 'IN')
        self.history_type_filter.addItem(self._t('Out', 'اخراج'), 'OUT')
        self.history_type_filter.currentIndexChanged.connect(
            lambda: self.history_refresh_requested.emit())
        hist_bar.addWidget(self.history_type_filter)
        _hb_css = (
            'QPushButton{font-size:10px;padding:2px 6px;border-radius:3px;border:none;background:#2c3e50;color:#fff;}'
            'QPushButton:hover{background:#34495e;}'
            'QPushButton:pressed{background:#1a252f;}')
        self.history_refresh_btn = QPushButton()
        self._tr(self.history_refresh_btn.setText, 'Refresh', 'تازہ کریں')
        self.history_refresh_btn.setMinimumHeight(28)
        self.history_refresh_btn.setStyleSheet(_hb_css)
        self.history_refresh_btn.clicked.connect(
            lambda: self.history_refresh_requested.emit())
        hist_bar.addWidget(self.history_refresh_btn)
        self.history_print_btn = QPushButton()
        self._tr(self.history_print_btn.setText, 'Print', 'پرنٹ')
        self.history_print_btn.setMinimumHeight(28)
        self.history_print_btn.setStyleSheet(_hb_css)
        self.history_print_btn.clicked.connect(self._print_history_table)
        hist_bar.addWidget(self.history_print_btn)
        hist_lay.addLayout(hist_bar)
        self.history_table = QTableWidget()
        self.history_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.history_table.setColumnCount(6)
        self.history_table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.history_table.setStyleSheet(
            'QTableWidget{gridline-color:#ddd;font-size:10px;}'
            'QHeaderView::section{background:#2c3e50;color:#fff;font-weight:bold;padding:4px 6px;}'
            + self._scrollbar_css())
        self.history_table.setAlternatingRowColors(True)
        self.history_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.history_table.verticalHeader().setDefaultSectionSize(28)
        self.history_table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        hist_lay.addWidget(self.history_table, 1)

        # History selection bar
        self._history_sel_bar = QWidget()
        self._history_sel_bar.setVisible(False)
        hsl = QHBoxLayout(self._history_sel_bar)
        hsl.setContentsMargins(4, 2, 4, 2)
        his_lbl = QLabel()
        self._tr(his_lbl.setText, 'Selected', 'منتخب')
        his_lbl.setStyleSheet('font-size:9px;color:#555;')
        hsl.addWidget(his_lbl)
        self._history_sel_count = QLabel('0')
        self._history_sel_count.setStyleSheet('font-size:9px;font-weight:bold;color:#2c3e50;')
        hsl.addWidget(self._history_sel_count)
        hsl.addStretch()
        self._history_table_btn = QPushButton()
        self._tr(self._history_table_btn.setText, 'Table', 'ٹیبل')
        self._history_table_btn.setFixedSize(80, 26)
        self._history_table_btn.setStyleSheet(
            'QPushButton{font-size:9px;padding:2px 6px;border-radius:3px;border:none;background:#2c3e50;color:#fff;font-weight:bold;}'
            'QPushButton:hover{background:#34495e;}'
            'QPushButton:pressed{background:#1a252f;}')
        self._history_table_btn.clicked.connect(self._show_history_selection_table)
        hsl.addWidget(self._history_table_btn)
        hist_lay.addWidget(self._history_sel_bar)
        self.history_table.itemSelectionChanged.connect(self._on_history_selection_changed)

        self._view_stack.addWidget(hist_widget)

        lay.addWidget(self._view_stack, 1)

        # Selection action bar (hidden by default, shown when items selected)
        self._sel_bar = QWidget()
        self._sel_bar.setVisible(False)
        sel_lay = QHBoxLayout(self._sel_bar)
        sel_lay.setContentsMargins(0, 2, 0, 2)
        sel_label = QLabel()
        self._tr(sel_label.setText, 'Selected', 'منتخب کردہ')
        sel_label.setStyleSheet('font-size:9px;color:#555;')
        sel_lay.addWidget(sel_label)
        self._sel_count = QLabel('0')
        self._sel_count.setStyleSheet('font-size:9px;font-weight:bold;color:#2c3e50;')
        sel_lay.addWidget(self._sel_count)
        sel_lay.addStretch()
        self._selection_btn = QPushButton()
        self._tr(self._selection_btn.setText, 'Table', 'ٹیبل')
        self._selection_btn.setFixedSize(80, 26)
        self._selection_btn.setStyleSheet(
            'QPushButton{font-size:9px;padding:2px 6px;border-radius:3px;border:none;background:#2c3e50;color:#fff;font-weight:bold;}'
            'QPushButton:hover{background:#34495e;}'
            'QPushButton:pressed{background:#1a252f;}')
        self._selection_btn.clicked.connect(self._show_selection_table)
        sel_lay.addWidget(self._selection_btn)
        lay.addWidget(self._sel_bar)
        self.products_table.itemSelectionChanged.connect(self._on_selection_changed)

        # Return group
        ret_grp = QGroupBox()
        self._tr(ret_grp.setTitle, 'Return Item', 'واپسی کا سامان')
        rg = QHBoxLayout(ret_grp)
        pid_label = QLabel()
        self._tr(pid_label.setText, 'Product ID:', 'پروڈکٹ آئی ڈی:')
        rg.addWidget(pid_label)
        self.return_product_id = QSpinBox()
        self.return_product_id.setRange(0, 999_999)
        rg.addWidget(self.return_product_id)
        qty_label = QLabel()
        self._tr(qty_label.setText, 'Qty:', 'مقدار:')
        rg.addWidget(qty_label)
        self.return_qty = QSpinBox()
        self.return_qty.setRange(0, 99_999)
        rg.addWidget(self.return_qty)
        self.return_btn = QPushButton()
        self._tr(self.return_btn.setText, 'Process  (Ctrl+P)', 'کارروائی  (Ctrl+P)')
        self.return_btn.setToolTip('Ctrl+P')
        self.return_btn.setStyleSheet(
            'QPushButton{font-size:10px;padding:2px 6px;border-radius:3px;border:none;background:#2c3e50;color:#fff;}'
            'QPushButton:hover{background:#34495e;}'
            'QPushButton:pressed{background:#1a252f;}')
        rg.addWidget(self.return_btn)
        lay.addWidget(ret_grp)

        return panel

    def _bilingual(self, defn):
        en = defn.get('label_en', defn.get('label', ''))
        ur = defn.get('label_ur', '')
        return self._t(en, ur) if ur else en

    # Fixed set of summary columns used by the table view. The full product
    # information is always available through the Product Details dialog
    # (double-click a row or image card).
    SUMMARY_COLUMNS = [
        ('id', 'ID', 'آئی ڈی', True),
        ('product_name', 'Product Name', 'پروڈکٹ کا نام', True),
        ('category', 'Category', 'کیٹگری', True),
        ('brand', 'Brand', 'برانڈ', True),
        ('barcode', 'Barcode', 'بارکوڈ', True),
        ('stock_quantity', 'Stock', 'اسٹاک', True),
        ('retail_price', 'Retail', 'پرچون قیمت', True),
        ('wholesale_price', 'Wholesale', 'ہول سیل قیمت', True),
        ('warranty_or_expiry', 'Warranty / Expiry', 'وارنٹی / ایکسپائری', True),
    ]

    def _setup_table_columns(self):
        """Configure the (fixed) summary columns used by the table view."""
        self._table_columns = [(key, en, ur, visible) for key, en, ur, visible in self.SUMMARY_COLUMNS]
        for key, _en, _ur, visible in self.SUMMARY_COLUMNS:
            self._column_visible[key] = visible   # fixed summary set always overrides stale settings
        self._rebuild_table_columns()

    def _rebuild_table_columns(self):
        """Rebuild the table header based on current columns and visibility."""
        visible_cols = [(k, self._t(en, ur)) for k, en, ur, _ in self._table_columns if self._column_visible.get(k, True)]
        self.products_table.setColumnCount(len(visible_cols))
        headers = [label for _, label in visible_cols]
        self.products_table.setHorizontalHeaderLabels(headers)

        hdr = self.products_table.horizontalHeader()
        hdr.setStretchLastSection(False)
        _stretch_keys = {'product_name', 'category', 'brand', 'barcode', 'warranty_or_expiry'}
        for i, (key, _) in enumerate(visible_cols):
            if key in _stretch_keys:
                hdr.setSectionResizeMode(i, QHeaderView.ResizeMode.Stretch)
            else:
                hdr.setSectionResizeMode(i, QHeaderView.ResizeMode.ResizeToContents)

        self._visible_col_map = {key: idx for idx, (key, _) in enumerate(visible_cols)}

    def _set_view(self, mode: str):
        if mode == 'table':
            self._view_table_btn.setChecked(True)
            self._view_image_btn.setChecked(False)
            self._view_history_btn.setChecked(False)
            self._view_stack.setCurrentIndex(0)
        elif mode == 'image':
            self._view_table_btn.setChecked(False)
            self._view_image_btn.setChecked(True)
            self._view_history_btn.setChecked(False)
            self._view_stack.setCurrentIndex(1)
            self._image_grid.set_products(self.filtered_products or self.all_products)
        elif mode == 'history':
            self._view_table_btn.setChecked(False)
            self._view_image_btn.setChecked(False)
            self._view_history_btn.setChecked(True)
            self._view_stack.setCurrentIndex(2)
            self.history_refresh_requested.emit()

    # ── Smart Search ─────────────────────────────────────────
    def _on_smart_search(self, text):
        """Perform smart search across all enabled fields."""
        if not text.strip():
            self.filtered_products = self.all_products[:]
            self._apply_filters()
            return

        results = SmartSearchWorker.search(self.all_products, text, self.fm)
        self.filtered_products = results
        self._update_table(results)

    # ── Advanced Filters ─────────────────────────────────────
    def _apply_filters(self):
        if not self.all_products:
            return

        fm = get_field_manager()
        filt = self.all_products[:]

        cat = self.filter_category.currentData()
        if cat != 'All Categories':
            filt = [p for p in filt if p.get('category') == cat]

        brand = self.filter_brand.currentData()
        if brand != 'All Brands':
            filt = [p for p in filt if p.get('brand') == brand]

        sup = self.filter_supplier.currentData()
        if sup != 'All Suppliers':
            filt = [p for p in filt if p.get('supplier') == sup]

        stock_status = self.filter_stock_status.currentData()
        if stock_status != 'All Stock':
            if stock_status == 'In Stock':
                filt = [p for p in filt if (p.get('stock_quantity', 0) or 0) > 0]
            elif stock_status == 'Low Stock':
                filt = [p for p in filt if 0 < (p.get('stock_quantity', 0) or 0) <=
                        (p.get('low_stock') or p.get('low_stock_alert', 5) or 5)]
            elif stock_status == 'Out of Stock':
                filt = [p for p in filt if (p.get('stock_quantity', 0) or 0) <= 0]

        expiry_status = self.filter_expiry_status.currentData()
        if expiry_status != 'All Expiry':
            filtered_by_expiry = []
            for p in filt:
                status = fm.check_expiry_status(str(p.get('expiry_date', '')),
                                                p.get('expiry_alert_days', 30))
                if expiry_status == 'OK' and status in ['ok', 'no_date']:
                    filtered_by_expiry.append(p)
                elif expiry_status == 'Expiring Soon' and status == 'expiring_soon':
                    filtered_by_expiry.append(p)
                elif expiry_status == 'Expired' and status == 'expired':
                    filtered_by_expiry.append(p)
            filt = filtered_by_expiry

        loc = self.filter_location.currentData()
        if loc != 'All Locations':
            filt = [p for p in filt if loc in str(p.get('location', ''))]

        model_filter = self.filter_model.text().strip().lower()
        if model_filter:
            filtered_by_model = []
            for p in filt:
                for field in ['model', 'compatible_models', 'alternative_models',
                              'product_name', 'name', 'category']:
                    val = str(p.get(field, '')).lower()
                    if model_filter in val:
                        filtered_by_model.append(p)
                        break
            filt = filtered_by_model

        # Profit range filter
        profit_min = self.filter_profit_min.text().strip()
        profit_max = self.filter_profit_max.text().strip()
        if profit_min or profit_max:
            filtered_by_profit = []
            for p in filt:
                purchase = p.get('purchase_price', 0) or 0
                retail = p.get('retail_price') or p.get('sale_price', 0) or 0
                tax_pct = p.get('tax_percentage', 0) or 0
                tax = fm.calculate_tax_amount(purchase, tax_pct)
                cost = fm.calculate_cost_price(purchase, tax)
                profit = fm.calculate_profit(retail, cost)
                include = True
                if profit_min:
                    try:
                        if profit < float(profit_min):
                            include = False
                    except ValueError:
                        pass
                if profit_max:
                    try:
                        if profit > float(profit_max):
                            include = False
                    except ValueError:
                        pass
                if include:
                    filtered_by_profit.append(p)
            filt = filtered_by_profit

        self.filtered_products = filt
        self._update_table(filt)

    def _clear_filters(self):
        self.filter_category.setCurrentIndex(0)
        self.filter_brand.setCurrentIndex(0)
        self.filter_supplier.setCurrentIndex(0)
        self.filter_stock_status.setCurrentIndex(0)
        self.filter_expiry_status.setCurrentIndex(0)
        self.filter_location.setCurrentIndex(0)
        self.filter_model.clear()
        self.filter_profit_min.clear()
        self.filter_profit_max.clear()
        self.search_name.clear()
        self.search_barcode.clear()
        self.search_serial.clear()

    def _rebuild_advanced_filters(self):
        """Rebuild filter combo boxes when fields change."""
        # Will be repopulated when products are loaded
        pass

    # ── Selection bar ─────────────────────────────────────────
    def _on_selection_changed(self):
        count = len(self.products_table.selectedItems())
        if self._sel_bar:
            self._sel_bar.setVisible(count > 0)
            self._sel_count.setText(str(count))

    def _on_history_selection_changed(self):
        count = len(self.history_table.selectedItems())
        if self._history_sel_bar:
            self._history_sel_bar.setVisible(count > 0)
            self._history_sel_count.setText(str(count))

    def _show_history_selection_table(self):
        rows = set()
        for item in self.history_table.selectedItems():
            rows.add(item.row())
        if not rows:
            return
        # History rows are separate from products, use them directly
        from views.stock_dialogs import TablePrintDialog
        dialog = TablePrintDialog([], self)
        # Reuse dialog but populate with history data
        dialog.setWindowTitle(self._t('History Selection', 'ہسٹری انتخاب'))
        headers = []
        for c in range(self.history_table.columnCount()):
            h = self.history_table.horizontalHeaderItem(c)
            if h:
                headers.append(h.text())
        dialog._col_keys = [(f'col{i}', h) for i, h in enumerate(headers)]
        dialog._col_checkboxes = []
        cb_row = dialog.findChild(QGroupBox)
        if cb_row:
            cb_lay = cb_row.findChildren(QCheckBox)
            for cb in cb_lay:
                cb.setChecked(True)
                cb.toggled.disconnect()
                cb.toggled.connect(lambda: dialog._rebuild_table())
                dialog._col_checkboxes.append(cb)
        dialog._rebuild_table()
        # Override table data with history data
        dialog.table.setRowCount(len(rows))

    def _on_image_selection_changed(self, selected_ids):
        count = len(selected_ids)
        if self._image_sel_bar:
            self._image_sel_bar.setVisible(count > 0)
            self._image_sel_count.setText(str(count))

    def _show_image_selection_table(self):
        selected_ids = self._image_grid._selected_ids
        if not selected_ids:
            return
        selected = [p for p in self.all_products if p.get('id') in selected_ids]
        if not selected:
            return
        from views.stock_dialogs import TablePrintDialog
        dialog = TablePrintDialog(selected, self)
        dialog.exec()
        for r, row in enumerate(sorted(rows)):
            for c in range(self.history_table.columnCount()):
                it = self.history_table.item(row, c)
                if it:
                    dialog.table.setItem(r, c, QTableWidgetItem(it.text()))
        dialog.exec()

    # ── Print Selected ───────────────────────────────────────
    def _show_selection_table(self):
        rows = set()
        for item in self.products_table.selectedItems():
            rows.add(item.row())
        if not rows:
            QMessageBox.warning(self, self._t('No Selection', 'کوئی انتخاب نہیں'),
                                self._t('Please select products to print.', 'براہ کرم پرنٹ کرنے کے لیے پروڈکٹس منتخب کریں۔'))
            return
        selected = []
        for row in rows:
            pid_item = self.products_table.item(row, 0)
            if pid_item:
                try:
                    pid = int(pid_item.text())
                    prod = next((p for p in self.all_products if p.get('id') == pid), None)
                    if prod:
                        selected.append(prod)
                except (ValueError, TypeError):
                    pass
        if not selected:
            return
        from views.stock_dialogs import TablePrintDialog
        dialog = TablePrintDialog(selected, self)
        dialog.exec()

    # ── Table Population (Dynamic) ───────────────────────────
    def _on_table_double_click(self, row, col):
        pid_item = self.products_table.item(row, 0)
        if not pid_item:
            return
        try:
            pid = int(pid_item.text())
        except (ValueError, TypeError):
            return
        prod = next((p for p in self.all_products if p.get('id') == pid), None)
        if prod:
            self._show_detail_panel(prod)

    def _show_detail_panel(self, product: dict):
        panel = ProductDetailPanel(product, self)
        panel.edit_requested.connect(self.product_edit_requested.emit)
        panel.save_requested.connect(self.product_edit_requested.emit)
        panel.delete_requested.connect(lambda _id: self.product_deleted.emit(_id))
        panel.print_requested.connect(self._print_single_label)
        self._detail_panel = panel
        panel.show()
        panel.raise_()
        panel.activateWindow()

    def _show_expiry_dialog(self):
        fm = get_field_manager()
        expired = []
        expiring_soon = []
        for p in self.all_products:
            status = fm.check_expiry_status(str(p.get('expiry_date', '')),
                                            p.get('expiry_alert_days', 30))
            if status == 'expired':
                try:
                    exp = datetime.strptime(str(p['expiry_date']).split()[0], '%Y-%m-%d')
                    days = (datetime.now().date() - exp.date()).days
                except Exception:
                    days = '?'
                prod_copy = dict(p)
                prod_copy['days_overdue'] = days
                expired.append(prod_copy)
            elif status == 'expiring_soon':
                try:
                    exp = datetime.strptime(str(p['expiry_date']).split()[0], '%Y-%m-%d')
                    days = (exp.date() - datetime.now().date()).days
                except Exception:
                    days = '?'
                prod_copy = dict(p)
                prod_copy['days_left'] = days
                expiring_soon.append(prod_copy)

        dlg = ExpiryNotificationDialog(expired, expiring_soon, self)
        dlg.exec()

    def _check_expiry_alerts(self):
        fm = get_field_manager()
        expired_count = 0
        expiring_count = 0
        for p in self.all_products:
            status = fm.check_expiry_status(str(p.get('expiry_date', '')),
                                            p.get('expiry_alert_days', 30))
            if status == 'expired':
                expired_count += 1
            elif status == 'expiring_soon':
                expiring_count += 1

        _ea_css = (
            'QPushButton{font-weight:bold;font-size:9px;border-radius:3px;border:none;background:#2c3e50;color:#fff;}'
            'QPushButton:hover{background:#34495e;}'
            'QPushButton:pressed{background:#1a252f;}')
        if expired_count > 0 or expiring_count > 0:
            self.expiry_alerts_btn.setText(f"{self._t('Alerts', 'الرٹس')} ({expired_count + expiring_count})")
            self.expiry_alerts_btn.setStyleSheet(_ea_css)
        else:
            self.expiry_alerts_btn.setText(self._t('Expiry Alerts', 'میعاد کے الرٹس'))
            self.expiry_alerts_btn.setStyleSheet(_ea_css)

    def populate_filter_combos(self, products):
        cats = sorted({p.get('category', '') for p in products if p.get('category')})
        sups = sorted({p.get('supplier', '') for p in products if p.get('supplier')})
        brands = sorted({p.get('brand', '') for p in products if p.get('brand')})
        locs = sorted({p.get('location', '') for p in products if p.get('location')})

        self.filter_category.blockSignals(True)
        self.filter_category.clear()
        self.filter_category.addItem(self._t('All Categories', 'تمام اقسام'), 'All Categories')
        for c in cats:
            self.filter_category.addItem(c, c)
        self.filter_category.blockSignals(False)

        self.filter_brand.blockSignals(True)
        self.filter_brand.clear()
        self.filter_brand.addItem(self._t('All Brands', 'تمام برانڈز'), 'All Brands')
        for b in brands:
            self.filter_brand.addItem(b, b)
        self.filter_brand.blockSignals(False)

        self.filter_supplier.blockSignals(True)
        self.filter_supplier.clear()
        self.filter_supplier.addItem(self._t('All Suppliers', 'تمام سپلائرز'), 'All Suppliers')
        for s in sups:
            self.filter_supplier.addItem(s, s)
        self.filter_supplier.blockSignals(False)

        self.filter_location.blockSignals(True)
        self.filter_location.clear()
        self.filter_location.addItem(self._t('All Locations', 'تمام مقامات'), 'All Locations')
        for loc in locs:
            self.filter_location.addItem(loc, loc)
        self.filter_location.blockSignals(False)

    def _update_table(self, products):
        fm = get_field_manager()
        visible_cols = [(k, self._t(en, ur)) for k, en, ur, _ in self._table_columns if self._column_visible.get(k, True)]
        self.products_table.setRowCount(len(products))

        for row, prod in enumerate(products):
            for col_idx, (key, label) in enumerate(visible_cols):
                if key == 'actions':
                    continue  # Actions handled separately

                if key == 'warranty_or_expiry':
                    exp = str(prod.get('expiry_date') or '').strip()
                    war = str(prod.get('warranty_period') or prod.get('warranty') or '').strip()
                    if exp and exp not in ('0', '0.0', '0.00'):
                        cell_text = exp
                    elif war and war not in ('0', '0.0', '0.00'):
                        cell_text = war
                    else:
                        cell_text = '-'
                    item = QTableWidgetItem(cell_text)
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    self.products_table.setItem(row, col_idx, item)
                    continue

                field_def = fm.get_field(key)
                db_field = field_def['db_field'] if field_def else key
                val = prod.get(db_field, '')
                if val in (None, ''):
                    _aliases = {
                        'retail_price': ['retail_price', 'sale_price'],
                        'wholesale_price': ['wholesale_price'],
                        'product_name': ['product_name', 'name'],
                        'serial_number': ['serial_number', 'code'],
                        'stock_quantity': ['stock_quantity', 'stock'],
                        'barcode': ['barcode'],
                        'category': ['category'],
                        'brand': ['brand'],
                    }
                    for _k in _aliases.get(key, []):
                        if prod.get(_k) not in (None, ''):
                            val = prod.get(_k)
                            break

                # Format based on type
                if field_def:
                    if field_def['type'] == fm.TYPE_FLOAT:
                        try:
                            val = f'{float(val):.2f}'
                        except (ValueError, TypeError):
                            val = str(val)
                    elif field_def['type'] == fm.TYPE_INTEGER:
                        try:
                            val = f'{int(float(val))}'
                        except (ValueError, TypeError):
                            val = str(val)
                    elif field_def['type'] == fm.TYPE_BOOLEAN:
                        val = 'Yes' if val else 'No'
                    else:
                        val = str(val) if val is not None else ''
                else:
                    val = str(val) if val is not None else ''

                item = QTableWidgetItem(val)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.products_table.setItem(row, col_idx, item)

                # Color indicators
                if key == 'stock_quantity':
                    stock = prod.get('stock_quantity', 0) or 0
                    low = prod.get('low_stock') or prod.get('low_stock_alert', 5) or 5
                    fg, bg = fm.get_stock_color(stock, low)
                    item.setForeground(fg)
                    if bg:
                        item.setBackground(bg)

                if key in ('retail_price', 'wholesale_price', 'purchase_price'):
                    # no-op: prices are plain
                    pass

            # Image column
            if 'product_image' in self._visible_col_map:
                img_lbl = QLabel()
                img_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
                img_path = (prod.get('image_path') or prod.get('image') or '').strip()
                _img_loaded = False
                if img_path:
                    _candidates = [img_path]
                    if not os.path.isabs(img_path):
                        _candidates.append(os.path.join(os.getcwd(), img_path))
                    for _c in _candidates:
                        if os.path.isfile(_c):
                            _pix = QPixmap(_c)
                            if not _pix.isNull():
                                _pix = _pix.scaled(
                                    44, 44,
                                    Qt.AspectRatioMode.KeepAspectRatio,
                                    Qt.TransformationMode.SmoothTransformation
                                )
                                img_lbl.setPixmap(_pix)
                                _img_loaded = True
                                break
                if not _img_loaded:
                    img_lbl.setText('No Img')
                    img_lbl.setStyleSheet('color:#bbb;font-size:9px;')
                self.products_table.setCellWidget(row, self._visible_col_map['product_image'], img_lbl)

            # Actions column — removed; actions live in detail dialog only

        # True content-based auto-fit
        self.products_table.resizeRowsToContents()

        # Update image grid if visible
        if self._view_stack.currentIndex() == 1:
            self._image_grid.set_products(products)

    def set_products_table(self, products, store_full=True):
        if store_full:
            self.all_products = products[:]
            self.populate_filter_combos(products)
            self._apply_filters()
            self._check_expiry_alerts()
        else:
            self._update_table(products)

    def set_history_table(self, rows):
        headers = [self._t('Date', 'تاریخ'), self._t('Product', 'پروڈکٹ'),
                   self._t('Type', 'قسم'), self._t('Qty', 'مقدار'),
                   self._t('Balance', 'بقایا'), self._t('Reason', 'وجہ')]
        self.history_table.setColumnCount(6)
        self.history_table.setHorizontalHeaderLabels(headers)
        self.history_table.setRowCount(len(rows))
        for r, m in enumerate(rows):
            direction = m.get('direction', '')
            type_txt = self._t('In', 'آمد') if direction == 'IN' else self._t('Out', 'اخراج')
            vals = [str(m.get('created_at', '')), str(m.get('product_name', '')),
                    type_txt, str(m.get('change_qty', '')),
                    str(m.get('balance_after', '') if m.get('balance_after') is not None else ''),
                    str(m.get('reason', ''))]
            for c, v in enumerate(vals):
                it = QTableWidgetItem(v)
                it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.history_table.setItem(r, c, it)
        hdr = self.history_table.horizontalHeader()
        hdr.setStretchLastSection(True)
        # Proportional sizing: Date 150, Product 180, Type 60, Qty 60, Balance 70, Reason stretch
        widths = [150, 180, 60, 60, 70, 40]
        for i, w in enumerate(widths):
            if i < self.history_table.columnCount() - 1:
                hdr.setSectionResizeMode(i, QHeaderView.ResizeMode.Interactive)
                self.history_table.setColumnWidth(i, w)
        # Hide vertical header for cleaner look
        self.history_table.verticalHeader().setVisible(False)

    def _print_history_table(self):
        try:
            printer = QPrinter()
            dlg = QPrintDialog(printer, self)
            if dlg.exec() != QDialog.DialogCode.Accepted:
                return
            from PySide6.QtGui import QTextDocument
            html = ['<html><body><h3>Stock History</h3><table border="1" cellpadding="4" style="border-collapse:collapse;font-size:10px;">']
            html.append('<tr style="background:#2c3e50;color:#fff;">')
            for c in range(self.history_table.columnCount()):
                h = self.history_table.horizontalHeaderItem(c)
                html.append(f'<th>{h.text() if h else ""}</th>')
            html.append('</tr>')
            for r in range(self.history_table.rowCount()):
                html.append('<tr>')
                for c in range(self.history_table.columnCount()):
                    it = self.history_table.item(r, c)
                    html.append(f'<td>{it.text() if it else ""}</td>')
                html.append('</tr>')
            html.append('</table></body></html>')
            doc = QTextDocument()
            doc.setHtml(''.join(html))
            doc.print_(printer)
        except Exception as e:
            QMessageBox.warning(self, 'Print Error', str(e))

    # ══════════════════════════════════════════════════════════
    #  ENHANCED DASHBOARD TAB
    # ══════════════════════════════════════════════════════════
    def _build_dashboard_tab(self):
        lay = QVBoxLayout(self.dashboard_tab)
        lay.setSpacing(8)

        # KPI Cards - Row 1
        kpi1 = QHBoxLayout()
        kpi1.setSpacing(8)

        self.kpi_total_products = QLabel('Total Products: --')
        self.kpi_total_stock = QLabel('Total Stock: --')
        self.kpi_inventory_value = QLabel('Stock Value: --')
        self.kpi_purchase_value = QLabel('Purchase Value: --')
        self.kpi_retail_value = QLabel('Retail Value: --')

        for lbl in (self.kpi_total_products, self.kpi_total_stock,
                    self.kpi_inventory_value, self.kpi_purchase_value,
                    self.kpi_retail_value):
            lbl.setFrameStyle(QFrame.Shape.Panel.value)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setMinimumHeight(60)
            lbl.setStyleSheet('font-size:11pt;font-weight:bold;background:#f8f9fa;border-radius:6px;border:1px solid #dee2e6;')
            kpi1.addWidget(lbl)
        lay.addLayout(kpi1)

        # KPI Cards - Row 2
        kpi2 = QHBoxLayout()
        kpi2.setSpacing(8)

        self.kpi_profit_potential = QLabel('Profit Potential: --')
        self.kpi_ws_profit = QLabel('Wholesale Profit: --')
        self.kpi_low_stock = QLabel('Low Stock: --')
        self.kpi_out_of_stock = QLabel('Out of Stock: --')
        self.kpi_expiring = QLabel('Expiring Soon: --')
        self.kpi_expired = QLabel('Expired: --')

        for lbl in (self.kpi_profit_potential, self.kpi_ws_profit,
                    self.kpi_low_stock, self.kpi_out_of_stock,
                    self.kpi_expiring, self.kpi_expired):
            lbl.setFrameStyle(QFrame.Shape.Panel.value)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setMinimumHeight(60)
            lbl.setStyleSheet('font-size:11pt;font-weight:bold;background:#f8f9fa;border-radius:6px;border:1px solid #dee2e6;')
            kpi2.addWidget(lbl)
        lay.addLayout(kpi2)

        # Charts + Tables
        ct = QHBoxLayout()
        ct.setSpacing(8)

        # Left: Category chart
        left = QVBoxLayout()
        left.addWidget(QLabel('Products by Category'))
        self.chart_view = QChartView()
        self.chart_view.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.chart_view.setMinimumHeight(200)
        left.addWidget(self.chart_view)

        # Most profitable products table
        left.addWidget(QLabel('Most Profitable Products'))
        self.profit_table = QTableWidget()
        self.profit_table.setColumnCount(4)
        self.profit_table.setHorizontalHeaderLabels(['ID', 'Name', 'Profit', 'Profit %'])
        self.profit_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.profit_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.profit_table.setMaximumHeight(150)
        self.profit_table.setAlternatingRowColors(True)
        left.addWidget(self.profit_table)
        ct.addLayout(left, 1)

        # Right: Low stock + Expiring
        right = QVBoxLayout()
        right.addWidget(QLabel('Low Stock Products'))
        self.low_stock_table = QTableWidget()
        self.low_stock_table.setColumnCount(4)
        self.low_stock_table.setHorizontalHeaderLabels(['ID', 'Name', 'Stock', 'Min'])
        self.low_stock_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.low_stock_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.low_stock_table.setMaximumHeight(150)
        self.low_stock_table.setAlternatingRowColors(True)
        right.addWidget(self.low_stock_table)

        right.addWidget(QLabel('Expiring / Expired Products'))
        self.expiry_dashboard_table = QTableWidget()
        self.expiry_dashboard_table.setColumnCount(4)
        self.expiry_dashboard_table.setHorizontalHeaderLabels(['ID', 'Name', 'Expiry', 'Status'])
        self.expiry_dashboard_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.expiry_dashboard_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.expiry_dashboard_table.setMaximumHeight(150)
        self.expiry_dashboard_table.setAlternatingRowColors(True)
        right.addWidget(self.expiry_dashboard_table)
        ct.addLayout(right, 1)
        lay.addLayout(ct, 1)

        self.refresh_dashboard_btn = QPushButton()
        self._tr(self.refresh_dashboard_btn.setText, 'Refresh Dashboard', 'ڈیش بورڈ تازہ کریں')
        self.refresh_dashboard_btn.setStyleSheet(
            'QPushButton{font-size:10px;padding:4px 12px;border-radius:3px;border:none;background:#2c3e50;color:#fff;}'
            'QPushButton:hover{background:#34495e;}'
            'QPushButton:pressed{background:#1a252f;}')
        self.refresh_dashboard_btn.clicked.connect(self._refresh_dashboard_data)
        lay.addWidget(self.refresh_dashboard_btn)

    def update_dashboard(self, total_products, low_stock_count,
                         inventory_value, category_data,
                         low_stock_products=None):
        fm = get_field_manager()
        self.kpi_total_products.setText(f'Total Products: {total_products}')
        self.kpi_low_stock.setText(f'Low Stock: {low_stock_count}')
        self.kpi_inventory_value.setText(f'Stock Value: Rs. {inventory_value:,.2f}')

        # Category pie chart
        series = QPieSeries()
        for cat, cnt in category_data.items():
            if cnt > 0:
                series.append(f'{cat} ({cnt})', cnt)
        chart = QChart()
        chart.addSeries(series)
        chart.setTitle('Products by Category')
        chart.setAnimationOptions(QChart.AnimationOption.SeriesAnimations)
        self.chart_view.setChart(chart)

        # Low stock table
        self.low_stock_table.setRowCount(len(low_stock_products or []))
        for row, p in enumerate(low_stock_products or []):
            self.low_stock_table.setItem(row, 0, QTableWidgetItem(str(p.get('id', ''))))
            self.low_stock_table.setItem(row, 1, QTableWidgetItem(p.get('name', '')))
            self.low_stock_table.setItem(row, 2, QTableWidgetItem(str(p.get('stock_quantity', 0))))
            self.low_stock_table.setItem(row, 3, QTableWidgetItem(str(p.get('low_stock_alert', 5))))

        # Calculate enhanced KPIs
        total_stock = sum((p.get('stock_quantity', 0) or 0) for p in self.all_products)
        purchase_total = sum((p.get('purchase_price', 0) or 0) * (p.get('stock_quantity', 0) or 0)
                             for p in self.all_products)
        retail_total = sum((p.get('retail_price') or p.get('sale_price', 0) or 0) *
                           (p.get('stock_quantity', 0) or 0) for p in self.all_products)

        profit_potential = 0
        ws_profit_total = 0
        out_of_stock = 0
        expired_count = 0
        expiring_count = 0
        product_profits = []

        for p in self.all_products:
            stock = p.get('stock_quantity', 0) or 0
            purchase = p.get('purchase_price', 0) or 0
            retail = p.get('retail_price') or p.get('sale_price', 0) or 0
            wholesale = p.get('wholesale_price', 0) or 0
            tax_pct = p.get('tax_percentage', 0) or 0

            tax = fm.calculate_tax_amount(purchase, tax_pct)
            cost = fm.calculate_cost_price(purchase, tax)
            profit = fm.calculate_profit(retail, cost)
            profit_pct = fm.calculate_profit_percentage(profit, cost)
            ws_profit = fm.calculate_wholesale_profit(wholesale, cost)

            profit_potential += profit * stock
            ws_profit_total += ws_profit * stock

            if stock <= 0:
                out_of_stock += 1

            status = fm.check_expiry_status(str(p.get('expiry_date', '')),
                                            p.get('expiry_alert_days', 30))
            if status == 'expired':
                expired_count += 1
            elif status == 'expiring_soon':
                expiring_count += 1

            product_profits.append({
                'id': p.get('id', ''),
                'name': p.get('name', ''),
                'profit': profit,
                'profit_pct': profit_pct,
                'stock': stock
            })

        self.kpi_total_stock.setText(f'Total Stock: {total_stock:,}')
        self.kpi_purchase_value.setText(f'Purchase Value: Rs. {purchase_total:,.2f}')
        self.kpi_retail_value.setText(f'Retail Value: Rs. {retail_total:,.2f}')
        self.kpi_profit_potential.setText(f'Profit Potential: Rs. {profit_potential:,.2f}')
        self.kpi_ws_profit.setText(f'Wholesale Profit: Rs. {ws_profit_total:,.2f}')
        self.kpi_out_of_stock.setText(f'Out of Stock: {out_of_stock}')
        self.kpi_expiring.setText(f'Expiring Soon: {expiring_count}')
        self.kpi_expired.setText(f'Expired: {expired_count}')

        # Color the alert cards
        if expired_count > 0:
            self.kpi_expired.setStyleSheet('font-size:11pt;font-weight:bold;background:#e74c3c;color:white;border-radius:6px;')
        else:
            self.kpi_expired.setStyleSheet('font-size:11pt;font-weight:bold;background:#f8f9fa;border-radius:6px;border:1px solid #dee2e6;')

        if expiring_count > 0:
            self.kpi_expiring.setStyleSheet('font-size:11pt;font-weight:bold;background:#f1c40f;border-radius:6px;')
        else:
            self.kpi_expiring.setStyleSheet('font-size:11pt;font-weight:bold;background:#f8f9fa;border-radius:6px;border:1px solid #dee2e6;')

        # Most profitable products
        product_profits.sort(key=lambda x: x['profit'] * x['stock'], reverse=True)
        self.profit_table.setRowCount(min(10, len(product_profits)))
        for row, pp in enumerate(product_profits[:10]):
            self.profit_table.setItem(row, 0, QTableWidgetItem(str(pp['id'])))
            self.profit_table.setItem(row, 1, QTableWidgetItem(pp['name']))
            profit_item = QTableWidgetItem(f'Rs. {pp["profit"]:,.2f}')
            profit_item.setForeground(fm.get_profit_color(pp['profit']))
            self.profit_table.setItem(row, 2, profit_item)
            self.profit_table.setItem(row, 3, QTableWidgetItem(f'{pp["profit_pct"]:.1f}%'))

        # Expiry dashboard table
        expiry_items = []
        for p in self.all_products:
            status = fm.check_expiry_status(str(p.get('expiry_date', '')),
                                            p.get('expiry_alert_days', 30))
            if status in ('expired', 'expiring_soon'):
                expiry_items.append(p)

        self.expiry_dashboard_table.setRowCount(len(expiry_items))
        for row, p in enumerate(expiry_items):
            self.expiry_dashboard_table.setItem(row, 0, QTableWidgetItem(str(p.get('id', ''))))
            self.expiry_dashboard_table.setItem(row, 1, QTableWidgetItem(p.get('name', '')))
            self.expiry_dashboard_table.setItem(row, 2, QTableWidgetItem(str(p.get('expiry_date', ''))))
            status = fm.check_expiry_status(str(p.get('expiry_date', '')),
                                            p.get('expiry_alert_days', 30))
            status_item = QTableWidgetItem(status.replace('_', ' ').title())
            fg, bg = fm.get_expiry_colors(status)
            if fg and bg:
                status_item.setForeground(fg)
                status_item.setBackground(bg)
            self.expiry_dashboard_table.setItem(row, 3, status_item)

    def _refresh_dashboard_data(self):
        self.refresh_dashboard_needed.emit()

    # ══════════════════════════════════════════════════════════
    #  DIALOGS (Enhanced for Dynamic Fields)
    # ══════════════════════════════════════════════════════════
    def _show_batch_label_dialog(self, products=None):
        if products is None:
            products = self.filtered_products or self.all_products
        if not products:
            QMessageBox.warning(self, 'No Products', 'No products available for label printing.')
            return
        dlg = AdvancedLabelDialog(products, self, self.shop_info)
        dlg.batch_print_requested.connect(self._handle_batch_print_request)
        dlg.exec()

    def _handle_batch_print_request(self, request: str):
        if request == 'all':
            products = self.all_products
        elif request == 'selected':
            rows = {i.row() for i in self.products_table.selectedItems()}
            if not rows:
                QMessageBox.warning(self, 'No Selection', 'Please select products from the table first.')
                return
            products = []
            for row in rows:
                item = self.products_table.item(row, 0)
                if item:
                    pid = int(item.text())
                    for p in self.all_products:
                        if p.get('id') == pid:
                            products.append(p)
                            break
        elif request == 'category':
            cats = sorted({p.get('category', '') for p in self.all_products if p.get('category')})
            if not cats:
                QMessageBox.warning(self, 'No Categories', 'No categories found.')
                return
            cat, ok = QInputDialog.getItem(self, 'Category', 'Select:', cats, 0, False)
            if not (ok and cat):
                return
            products = [p for p in self.all_products if p.get('category') == cat]
        else:
            products = self.all_products

        if products:
            AdvancedLabelDialog(products, self, self.shop_info).exec()

    def show_stock_transfer_dialog(self):
        dlg = QDialog(self)
        dlg.setWindowTitle('Stock Transfer')
        lay = QFormLayout(dlg)
        from_p = QSpinBox(); from_p.setRange(1, 999_999); from_p.setPrefix('ID: ')
        to_p = QSpinBox(); to_p.setRange(1, 999_999); to_p.setPrefix('ID: ')
        qty = QSpinBox(); qty.setRange(1, 99_999)
        reason = QLineEdit()
        lay.addRow('From:', from_p)
        lay.addRow('To:', to_p)
        lay.addRow('Qty:', qty)
        lay.addRow('Reason:', reason)
        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        lay.addRow(btns)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.stock_transfer.emit({
                'from_product': from_p.value(),
                'to_product': to_p.value(),
                'quantity': qty.value(),
                'reason': reason.text()
            })

    def show_import_dialog(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Import', '',
                                               'CSV Files (*.csv);;Excel Files (*.xlsx *.xls)')
        if path:
            if path.lower().endswith('.xlsx') or path.lower().endswith('.xls'):
                self._import_excel(path)
                return
            with open(path, encoding='utf-8') as f:
                headers = next(csv.reader(f))
            dlg = FieldMappingDialog(headers, self)
            if dlg.exec():
                self.import_with_mapping.emit(path, dlg.get_mapping())

    def _import_excel(self, path):
        if not EXCEL_AVAILABLE:
            QMessageBox.warning(self, 'Excel Not Available',
                                'Please install openpyxl: pip install openpyxl')
            return
        try:
            wb = openpyxl.load_workbook(path)
            ws = wb.active
            headers = [str(cell.value) for cell in ws[1] if cell.value]
            dlg = FieldMappingDialog(headers, self)
            if dlg.exec():
                # Convert to CSV and import
                csv_path = path.rsplit('.', 1)[0] + '_converted.csv'
                with open(csv_path, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    for row in ws.iter_rows(values_only=True):
                        writer.writerow(row)
                self.import_with_mapping.emit(csv_path, dlg.get_mapping())
        except Exception as e:
            QMessageBox.warning(self, 'Import Error', str(e))

    def show_export_dialog(self):
        fm = get_field_manager()
        dlg = QDialog(self)
        dlg.setWindowTitle('Export Options')
        dlg.setMinimumWidth(500)
        lay = QVBoxLayout(dlg)
        lay.addWidget(QLabel('Select fields to export:'))

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_widget = QWidget()
        fields_layout = QVBoxLayout(scroll_widget)

        # Select All / None
        sel_all = QPushButton('Select All')
        sel_none = QPushButton('Select None')
        sel_all.clicked.connect(lambda: [cb.setChecked(True) for cb, _ in cbs.values()])
        sel_none.clicked.connect(lambda: [cb.setChecked(False) for cb, _ in cbs.values()])
        sel_row = QHBoxLayout()
        sel_row.addWidget(sel_all)
        sel_row.addWidget(sel_none)
        sel_row.addStretch()
        lay.addLayout(sel_row)

        cbs = {}
        for key, defn in sorted(fm.get_enabled_fields().items(), key=lambda x: x[1].get('label_en', x[1].get('label', ''))):
            label = defn.get('label_en', defn.get('label', key))
            cb = QCheckBox(f"{label} ({key})")
            cb.setChecked(True)
            cbs[key] = (cb, defn['db_field'])
            fields_layout.addWidget(cb)

        scroll.setWidget(scroll_widget)
        lay.addWidget(scroll)

        # Export format
        fmt_row = QHBoxLayout()
        fmt_row.addWidget(QLabel('Format:'))
        fmt_combo = QComboBox()
        fmt_combo.addItems(['CSV', 'Excel', 'JSON', 'PDF'])
        fmt_row.addWidget(fmt_combo)
        fmt_row.addStretch()
        lay.addLayout(fmt_row)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        lay.addWidget(btns)

        if dlg.exec():
            selected = [(key, db_key) for key, (cb, db_key) in cbs.items() if cb.isChecked()]
            fmt = fmt_combo.currentText()

            if fmt == 'CSV':
                path, _ = QFileDialog.getSaveFileName(self, 'Export CSV', 'products.csv', 'CSV Files (*.csv)')
                if path:
                    self.export_with_options.emit(path, [db_key for _, db_key in selected])
            elif fmt == 'Excel':
                path, _ = QFileDialog.getSaveFileName(self, 'Export Excel', 'products.xlsx', 'Excel Files (*.xlsx)')
                if path:
                    self._export_excel(path, selected)
            elif fmt == 'JSON':
                path, _ = QFileDialog.getSaveFileName(self, 'Export JSON', 'products.json', 'JSON Files (*.json)')
                if path:
                    self._export_json(path, selected)
            elif fmt == 'PDF':
                path, _ = QFileDialog.getSaveFileName(self, 'Export PDF', 'products.pdf', 'PDF Files (*.pdf)')
                if path:
                    self._export_pdf_table(path, selected)

    def _export_excel(self, path, selected_fields):
        try:
            if not EXCEL_AVAILABLE:
                QMessageBox.warning(self, 'Error', 'Install openpyxl: pip install openpyxl')
                return
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = 'Products'
            headers = [label for _, label in self._table_columns if label != 'Actions']
            ws.append(headers)
            for prod in self.filtered_products or self.all_products:
                row = []
                for key, _ in self._table_columns:
                    if key == 'actions':
                        continue
                    field_def = self.fm.get_field(key)
                    db_field = field_def['db_field'] if field_def else key
                    val = prod.get(db_field, '')
                    row.append(val)
                ws.append(row)
            wb.save(path)
            QMessageBox.information(self, 'Export', f'Saved: {path}')
        except Exception as e:
            QMessageBox.warning(self, 'Export Error', str(e))

    def _export_json(self, path, selected_fields):
        try:
            products = self.filtered_products or self.all_products
            db_keys = [db for _, db in selected_fields]
            data = []
            for p in products:
                entry = {}
                for db_key in db_keys:
                    entry[db_key] = p.get(db_key, '')
                data.append(entry)
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False, default=str)
            QMessageBox.information(self, 'Export', f'Saved: {path}')
        except Exception as e:
            QMessageBox.warning(self, 'Export Error', str(e))

    def _export_pdf_table(self, path, selected_fields):
        try:
            pr = QPrinter(QPrinter.PrinterMode.HighResolution)
            pr.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
            pr.setOutputFileName(path)
            pr.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
            painter = QPainter(pr)

            # Simple PDF export with header and rows
            y = 50
            painter.setFont(QFont('Helvetica', 14, QFont.Weight.Bold))
            painter.drawText(50, y, 'Product Export')
            y += 40

            painter.setFont(QFont('Helvetica', 8))
            products = self.filtered_products or self.all_products
            for prod in products[:500]:  # Limit to 500 for PDF
                line = f"ID: {prod.get('id', '')} | Name: {prod.get('name', '')} | "
                line += f"Stock: {prod.get('stock_quantity', 0)} | "
                line += f"Retail: {prod.get('retail_price') or prod.get('sale_price', 0)}"
                painter.drawText(50, y, line)
                y += 15
                if y > 800:
                    pr.newPage()
                    y = 50
            painter.end()
            QMessageBox.information(self, 'Export', f'Saved: {path}')
        except Exception as e:
            QMessageBox.warning(self, 'Export Error', str(e))

    def _show_bulk_update_dialog(self):
        dlg = QDialog(self)
        dlg.setWindowTitle('Bulk Update')
        lay = QFormLayout(dlg)
        action = QComboBox()
        action.addItems([
            'Increase Retail Price by %',
            'Decrease Retail Price by %',
            'Set Stock to',
            'Add to Stock',
            'Update Tax %',
            'Update Discount %',
            'Update Category',
            'Update Brand',
            'Update Location',
            'Update Expiry Alert Days',
        ])
        lay.addRow('Action:', action)
        val = QDoubleSpinBox()
        val.setRange(-100, 10_000); val.setSuffix('%')
        lay.addRow('Value:', val)
        cat_flt = QLineEdit()
        cat_flt.setPlaceholderText('Leave empty = all')
        lay.addRow('Category Filter:', cat_flt)
        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        lay.addRow(btns)
        if dlg.exec():
            self.batch_update.emit({
                'action': action.currentText(),
                'value': val.value(),
                'category': cat_flt.text() or None
            })

    def _show_backup_dialog(self):
        path, _ = QFileDialog.getSaveFileName(self, 'Backup', 'backup.db',
                                              'Database Files (*.db);;All Files (*)')
        if path:
            self.backup_database.emit(path)

    def show_stock_history_dialog(self):
        dlg = QDialog(self)
        dlg.setWindowTitle('Stock History')
        lay = QVBoxLayout(dlg)
        lay.addWidget(QLabel('Enter Product ID:'))
        pid = QSpinBox(); pid.setRange(0, 999_999)
        lay.addWidget(pid)
        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        lay.addWidget(btns)
        if dlg.exec():
            self.stock_history.emit(pid.value())

    def show_low_stock_alert(self):
        self.low_stock_alert.emit()

    def _auto_check_low_stock(self):
        self.auto_low_stock_check.emit()

    def _print_single_label(self, pid):
        prod = next((p for p in (self.all_products or []) if p.get('id') == pid), None)
        if prod:
            self._show_batch_label_dialog(products=[prod])

    def show_image_upload(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Select Image', '',
                                              'Images (*.png *.jpg *.jpeg *.bmp)')
        if path:
            try:
                import shutil
                img_dir = os.path.join(os.getcwd(), 'product_images')
                os.makedirs(img_dir, exist_ok=True)
                ext = os.path.splitext(path)[1].lower()
                pid_part = str(self.current_product_id) if self.current_product_id is not None else 'new'
                ts = datetime.now().strftime('%Y%m%d_%H%M%S')
                dst_name = f'product_{pid_part}_{ts}{ext}'
                dst_path = os.path.join(img_dir, dst_name)
                shutil.copy2(path, dst_path)
                saved_path = dst_path
            except Exception:
                saved_path = path

            self.image_path.setText(saved_path)
            if self.all_products and self.current_product_id is not None:
                for _p in self.all_products:
                    if _p.get('id') == self.current_product_id:
                        _p['image'] = saved_path
                        break
                self._apply_filters()

    # ── Theme toggle ─────────────────────────────────────────
    def toggle_theme(self):
        if self.current_theme == 'light':
            self.current_theme = 'dark'
            self.theme_toggle_btn.setText(self._t('Light Mode', 'لائٹ موڈ'))
            self.setStyleSheet(self._dark_css())
            self.theme_changed.emit('dark')
        else:
            self.current_theme = 'light'
            self.theme_toggle_btn.setText(self._t('Dark Mode', 'ڈارک موڈ'))
            self.setStyleSheet('')
            self.theme_changed.emit('light')

    @staticmethod
    def _dark_css() -> str:
        return """
        QWidget{background:#2b2b2b;color:#f0f0f0;}
        QLineEdit,QTextEdit,QSpinBox,QDoubleSpinBox,QComboBox,QDateEdit{
            background:#3c3c3c;color:#fff;border:1px solid #555;}
        QTableWidget{background:#3c3c3c;alternate-background-color:#454545;gridline-color:#555;}
        QTableWidget::item{color:#f0f0f0;}
        QHeaderView::section{background:#4a4a4a;color:white;}
        QGroupBox{border:1px solid #666;margin-top:10px;color:#f0f0f0;}
        QGroupBox::title{subcontrol-origin:margin;left:10px;padding:0 5px;color:#f0f0f0;}
        QGroupBox QLabel{color:#f0f0f0;}
        QLabel,QTabWidget::pane{color:#f0f0f0;}
        QTabBar::tab{background:#3c3c3c;color:#bbb;padding:6px 16px;border:1px solid #555;border-bottom:none;border-top-left-radius:4px;border-top-right-radius:4px;}
        QTabBar::tab:selected{background:#2b2b2b;color:#fff;}
        QTabBar::tab:hover{background:#4a4a4a;}
        QScrollBar:vertical{width:8px;background:#2b2b2b;border-radius:4px;}
        QScrollBar::handle:vertical{background:#555;border-radius:4px;min-height:24px;}
        QScrollBar::handle:vertical:hover{background:#3498db;}
        QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0;}
        QScrollBar:horizontal{height:8px;background:#2b2b2b;border-radius:4px;}
        QScrollBar::handle:horizontal{background:#555;border-radius:4px;min-width:24px;}
        QScrollBar::handle:horizontal:hover{background:#3498db;}
        QScrollBar::add-line:horizontal,QScrollBar::sub-line:horizontal{width:0;}
        """

    # ── Scrollbar CSS ────────────────────────────────────────
    @staticmethod
    def _scrollbar_css() -> str:
        return """
        QScrollBar:vertical{width:8px;background:#f0f0f0;border-radius:4px;}
        QScrollBar::handle:vertical{background:#b0b0b0;border-radius:4px;min-height:24px;}
        QScrollBar::handle:vertical:hover{background:#3498db;}
        QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0;}
        QScrollBar:horizontal{height:8px;background:#f0f0f0;border-radius:4px;}
        QScrollBar::handle:horizontal{background:#b0b0b0;border-radius:4px;min-width:24px;}
        QScrollBar::handle:horizontal:hover{background:#3498db;}
        QScrollBar::add-line:horizontal,QScrollBar::sub-line:horizontal{width:0;}
        """

    def resizeEvent(self, event: QResizeEvent):
        super().resizeEvent(event)
        if hasattr(self, 'products_table'):
            self.products_table._enforce_scrollbars()
        always = _sb_always_on()
        for sa in self.findChildren(QScrollArea):
            sa.setHorizontalScrollBarPolicy(always)
            sa.setVerticalScrollBarPolicy(always)

    # ══════════════════════════════════════════════════════════
    #  FORM DATA (Dynamic - reads all enabled fields)
    # ══════════════════════════════════════════════════════════
    # Aliases map a dynamic field db_field name to all the legacy keys that
    # might hold the same value (so products saved by older versions of the
    # app still load correctly into the dynamic form).
    _FIELD_ALIASES = {
        'name':           ('name',),
        'serial':         ('serial', 'code'),
        'code':           ('code', 'serial'),
        'barcode':        ('barcode',),
        'purchase_price': ('purchase_price',),
        'retail_price':   ('retail_price', 'sale_price'),
        'sale_price':     ('sale_price', 'retail_price'),
        'wholesale_price':('wholesale_price',),
        'stock_quantity': ('stock_quantity', 'stock'),
        'low_stock':      ('low_stock', 'low_stock_alert'),
        'low_stock_alert':('low_stock_alert', 'low_stock'),
        'batch_no':       ('batch_no', 'batch'),
        'batch_number':   ('batch_number', 'batch_no', 'batch'),
        'batch':          ('batch', 'batch_no', 'batch_number'),
        'expiry_date':    ('expiry_date', 'expiry'),
        'expiry':         ('expiry', 'expiry_date'),
        'supplier':       ('supplier', 'supplier_name'),
        'supplier_name':  ('supplier_name', 'supplier'),
        'supplier_phone': ('supplier_phone',),
        'warranty':       ('warranty', 'warranty_period'),
        'warranty_period':('warranty_period', 'warranty'),
        'category':       ('category',),
        'location':       ('location',),
        'description':    ('description',),
        'notes':          ('notes',),
        'image':          ('image', 'image_path'),
        'image_path':     ('image_path', 'image'),
    }

    def set_form_data(self, data: dict):
        self.current_product_id = data.get('id')
        fm = get_field_manager()

        for key, defn in fm.get_enabled_fields().items():
            w = self._form_widgets.get(key)
            if not w:
                continue

            db_field = defn['db_field']
            value = data.get(db_field)

            # Try legacy aliases
            if value is None:
                aliases = self._FIELD_ALIASES.get(db_field, (db_field,))
                for alias in aliases:
                    value = data.get(alias)
                    if value is not None:
                        break

            ftype = defn['type']
            if ftype == fm.TYPE_DATE:
                if value:
                    parsed = self._parse_date(value)
                    if parsed:
                        w.setDate(parsed)
                    else:
                        w.setDate(QDate.currentDate().addYears(1))
                else:
                    w.setDate(QDate.currentDate().addYears(1))
            elif ftype == fm.TYPE_BOOLEAN:
                w.setChecked(self._to_bool(value))
            elif ftype == fm.TYPE_TEXT:
                w.setPlainText(str(value or ''))
            elif ftype == fm.TYPE_FLOAT:
                try:
                    w.setText(f'{float(value or 0):.2f}')
                except (ValueError, TypeError):
                    w.setText('0.00')
            elif ftype == fm.TYPE_INTEGER:
                try:
                    w.setText(f'{int(float(value or 0))}')
                except (ValueError, TypeError):
                    w.setText('0')
            else:
                w.setText(str(value or ''))

        # Handle legacy expiry checkbox
        if 'expiry_date' in fm.get_enabled_fields() and hasattr(self, 'expiry_checkbox'):
            exp_val = data.get('expiry_date') or data.get('expiry')
            self.expiry_checkbox.setChecked(bool(exp_val))

        # Handle image — try image_path first, then image, then cached
        new_img = (data.get('image_path') or data.get('image') or '').strip()
        if new_img:
            self.image_path.setText(new_img)
        else:
            if self.current_product_id is not None:
                for _p in self.all_products:
                    if _p.get('id') == self.current_product_id:
                        cached_img = (_p.get('image_path') or _p.get('image') or '').strip()
                        if cached_img:
                            self.image_path.setText(cached_img)
                        break

    @staticmethod
    def _parse_date(value):
        """Parse a date string in common formats and return a QDate, or None."""
        if value is None or value == '':
            return None
        s = str(value).strip().split()[0]  # drop time portion
        for fmt in ('yyyy-MM-dd', 'dd/MM/yyyy', 'yyyy/MM/dd', 'dd-MM-yyyy', 'MM/dd/yyyy'):
            qd = QDate.fromString(s, fmt)
            if qd.isValid():
                return qd
        return None

    @staticmethod
    def _to_bool(value):
        if value is None or value == '':
            return False
        if isinstance(value, bool):
            return value
        if isinstance(value, (int, float)):
            return value != 0
        s = str(value).strip().lower()
        return s in ('1', 'true', 'yes', 'y', 't', 'on', 'enabled', 'ہاں')

    def clear_form(self):
        fm = get_field_manager()
        for key, defn in fm.get_enabled_fields().items():
            w = self._form_widgets.get(key)
            if not w:
                continue
            ftype = defn['type']
            if ftype == fm.TYPE_DATE:
                w.setDate(QDate.currentDate().addYears(1))
            elif ftype == fm.TYPE_BOOLEAN:
                w.setChecked(False)
            elif ftype == fm.TYPE_TEXT:
                w.setPlainText('')
            else:
                w.setText('')

        # Defaults
        if hasattr(self, 'expiry_checkbox'):
            self.expiry_checkbox.setChecked(True)
        if hasattr(self, 'image_path'):
            self.image_path.clear()
        self.current_product_id = None

    def get_form_data(self) -> dict:
        fm = get_field_manager()
        data = {}

        for key, defn in fm.get_enabled_fields().items():
            w = self._form_widgets.get(key)
            if not w:
                continue

            db_field = defn['db_field']
            ftype = defn['type']

            if ftype == fm.TYPE_DATE:
                if hasattr(self, 'expiry_checkbox') and not self.expiry_checkbox.isChecked() and key == 'expiry_date':
                    data[db_field] = ''
                else:
                    data[db_field] = w.date().toString('yyyy-MM-dd')
            elif ftype == fm.TYPE_BOOLEAN:
                data[db_field] = w.isChecked()
            elif ftype == fm.TYPE_TEXT:
                data[db_field] = w.toPlainText()
            elif ftype == fm.TYPE_FLOAT:
                try:
                    data[db_field] = float(w.text() or 0)
                except ValueError:
                    data[db_field] = 0.0
            elif ftype == fm.TYPE_INTEGER:
                try:
                    data[db_field] = int(float(w.text() or 0))
                except ValueError:
                    data[db_field] = 0
            else:
                data[db_field] = w.text()

        data['id'] = self.current_product_id

        # Image
        if hasattr(self, 'image_path'):
            data['image'] = self.image_path.text()
            data['image_path'] = self.image_path.text()

        # Legacy field mappings for backward compatibility
        legacy = {
            'name': data.get(fm.get_field('product_name')['db_field'], '') if fm.is_enabled('product_name') else '',
            'code': data.get(fm.get_field('serial_number')['db_field'], '') if fm.is_enabled('serial_number') else '',
            'barcode': data.get('barcode', ''),
            'purchase_price': data.get('purchase_price', 0),
            'retail_price': data.get('retail_price', 0),
            'wholesale_price': data.get('wholesale_price', 0),
            'stock': data.get(fm.get_field('stock_quantity')['db_field'], 0) if fm.is_enabled('stock_quantity') else 0,
            'low_stock': data.get(fm.get_field('low_stock_alert')['db_field'], 5) if fm.is_enabled('low_stock_alert') else 5,
            'supplier': data.get(fm.get_field('supplier_name')['db_field'], '') if fm.is_enabled('supplier_name') else '',
            'supplier_phone': data.get('supplier_phone', ''),
            'warranty': data.get(fm.get_field('warranty_period')['db_field'], 0) if fm.is_enabled('warranty_period') else 0,
            'category': data.get('category', ''),
            'batch': data.get(fm.get_field('batch_number')['db_field'], '') if fm.is_enabled('batch_number') else '',
            'expiry': data.get(fm.get_field('expiry_date')['db_field'], '') if fm.is_enabled('expiry_date') else '',
            'location': data.get('location', ''),
        }
        data.update(legacy)

        # Auto-calculate financials
        purchase = data.get('purchase_price', 0) or 0
        retail = data.get('retail_price', 0) or 0
        wholesale = data.get('wholesale_price', 0) or 0
        tax_pct = data.get('tax_percentage', 0) or 0
        discount_pct = data.get('discount_percentage', 0) or 0

        if fm.is_enabled('tax_amount') and tax_pct > 0:
            data['tax_amount'] = fm.calculate_tax_amount(purchase, tax_pct)
        if fm.is_enabled('cost_price'):
            tax = fm.calculate_tax_amount(purchase, tax_pct)
            data['cost_price'] = fm.calculate_cost_price(purchase, tax)
        if fm.is_enabled('profit'):
            tax = fm.calculate_tax_amount(purchase, tax_pct)
            cost = fm.calculate_cost_price(purchase, tax)
            data['profit'] = fm.calculate_profit(retail, cost)
        if fm.is_enabled('profit_percentage'):
            tax = fm.calculate_tax_amount(purchase, tax_pct)
            cost = fm.calculate_cost_price(purchase, tax)
            profit = fm.calculate_profit(retail, cost)
            data['profit_percentage'] = fm.calculate_profit_percentage(profit, cost)
        if fm.is_enabled('wholesale_profit'):
            tax = fm.calculate_tax_amount(purchase, tax_pct)
            cost = fm.calculate_cost_price(purchase, tax)
            data['wholesale_profit'] = fm.calculate_wholesale_profit(wholesale, cost)
        if fm.is_enabled('final_sale_price') and discount_pct > 0:
            discount = fm.calculate_discount_amount(retail, discount_pct)
            data['final_sale_price'] = fm.calculate_final_sale_price(retail, discount)

        return data

    # ══════════════════════════════════════════════════════════
    #  CONTROLLER BINDING (ALL preserved)
    # ══════════════════════════════════════════════════════════
    def bind_controller(self, controller):
        self.refresh_btn.clicked.connect(controller.refresh)
        self.delete_btn.clicked.connect(controller.delete_selected)
        self.import_btn.clicked.connect(self.show_import_dialog)
        self.export_btn.clicked.connect(self.show_export_dialog)
        self.transfer_btn.clicked.connect(self.show_stock_transfer_dialog)
        self.history_btn.clicked.connect(self.show_stock_history_dialog)
        self.lowstock_alert_btn.clicked.connect(self.show_low_stock_alert)
        self.barcode_scanned.connect(controller.barcode_scanned)
        self.product_edit_requested.connect(controller.load_product)
        self.import_with_mapping.connect(controller.import_products_with_mapping)
        self.export_with_options.connect(controller.export_products_with_options)
        self.batch_update.connect(controller.batch_update_products)
        self.backup_database.connect(controller.backup_database)
        self.theme_changed.connect(controller.on_theme_changed)
        self.refresh_dashboard_needed.connect(controller.refresh_dashboard)
        self.auto_low_stock_check.connect(controller.auto_check_low_stock)
        self.batch_print_requested.connect(controller.handle_batch_print)
        self.search_name.textChanged.connect(self._on_smart_search)
        self.search_barcode.textChanged.connect(lambda t: controller.search_products('barcode', t))
        self.search_serial.textChanged.connect(lambda t: controller.search_products('serial', t))
        self.return_btn.clicked.connect(
            lambda: controller.process_return(self.return_product_id.value(), self.return_qty.value()))
        self.stock_transfer.connect(controller.transfer_stock)

    # ── Legacy public aliases ─────────────────────────────────
    def setup_ui(self):
        pass

    def auto_check_low_stock(self):
        self._auto_check_low_stock()

    def show_bulk_update_dialog(self):
        self._show_bulk_update_dialog()

    def show_backup_dialog(self):
        self._show_backup_dialog()

    def show_batch_label_dialog(self):
        self._show_batch_label_dialog()


# ═══════════════════════════════════════════════════════════════════
#  END OF FILE
# ═══════════════════════════════════════════════════════════════════