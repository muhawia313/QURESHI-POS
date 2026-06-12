# views/stock_dialogs.py - All pop-up/modal windows for the Stock UI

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

# ── Icon helper ───────────────────────────────────────────
def _dlg_ico(name):
    from common.icon_utils import get_icon
    return get_icon(name)

def _dlg_set_icon(btn, name):
    from common.icon_utils import set_icon
    set_icon(btn, name)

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


from views.stock_theme import apply_unified_theme, UNIFIED_QSS, _sb_as_needed, _sb_always_on
from views.stock_helpers import get_field_manager, ShopBrandingManager, SHOP_TYPES, DynamicFieldManager

class ShopBrandingDialog(QDialog):
    def __init__(self, current: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Shop Branding Settings')
        self.setMinimumWidth(440)
        self.data = dict(current)
        self._build_ui()

    def _build_ui(self):
        lay = QVBoxLayout(self)
        lay.setSpacing(14)
        logo_grp = QGroupBox('Shop Logo')
        lg = QHBoxLayout(logo_grp)
        self._logo_preview = QLabel()
        self._logo_preview.setFixedSize(80, 80)
        self._logo_preview.setStyleSheet('border:1px solid #ccc; background:#f5f5f5;')
        self._logo_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._logo_preview.setText('No\nLogo')
        self._refresh_logo_preview()
        lg.addWidget(self._logo_preview)
        btn_col = QVBoxLayout()
        up_btn = QPushButton(' Upload Logo')
        _dlg_set_icon(up_btn, 'upload')
        up_btn.setStyleSheet(
            'QPushButton{background:#27ae60;color:#fff;font-weight:bold;border:none;border-radius:4px;padding:4px 8px;}'
            'QPushButton:hover{background:#2ecc71;}'
            'QPushButton:pressed{background:#1e8449;}')
        up_btn.clicked.connect(self._upload_logo)
        clr_btn = QPushButton(' Remove Logo')
        _dlg_set_icon(clr_btn, 'delete')
        clr_btn.setStyleSheet(
            'QPushButton{background:#e74c3c;color:#fff;font-weight:bold;border:none;border-radius:4px;padding:4px 8px;}'
            'QPushButton:hover{background:#ec7063;}'
            'QPushButton:pressed{background:#c0392b;}')
        clr_btn.clicked.connect(self._clear_logo)
        btn_col.addWidget(up_btn)
        btn_col.addWidget(clr_btn)
        btn_col.addStretch()
        lg.addLayout(btn_col)
        lay.addWidget(logo_grp)
        form = QFormLayout()
        self._name_edit = QLineEdit(self.data.get('name', ''))
        self._address_edit = QLineEdit(self.data.get('address', ''))
        self._phone_edit = QLineEdit(self.data.get('phone', ''))
        for w in (self._name_edit, self._address_edit, self._phone_edit):
            w.setMinimumHeight(34)
        form.addRow('Shop Name:', self._name_edit)
        form.addRow('Address:', self._address_edit)
        form.addRow('Phone Number:', self._phone_edit)
        lay.addLayout(form)
        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        btns.button(QDialogButtonBox.StandardButton.Save).setIcon(_dlg_ico('save'))
        btns.button(QDialogButtonBox.StandardButton.Cancel).setIcon(_dlg_ico('cancel'))
        btns.accepted.connect(self._save)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)

    def _refresh_logo_preview(self):
        path = self.data.get('logo', '')
        if path and os.path.isfile(path):
            pix = QPixmap(path).scaled(76, 76, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self._logo_preview.setPixmap(pix)
            self._logo_preview.setText('')
        else:
            self._logo_preview.clear()
            self._logo_preview.setText('No\nLogo')

    def _upload_logo(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Select Logo', '', 'Images (*.png *.jpg *.jpeg *.bmp *.svg)')
        if path:
            self.data['logo'] = path
            self._refresh_logo_preview()

    def _clear_logo(self):
        self.data['logo'] = ''
        self._refresh_logo_preview()

    def _save(self):
        self.data['name'] = self._name_edit.text().strip()
        self.data['address'] = self._address_edit.text().strip()
        self.data['phone'] = self._phone_edit.text().strip()
        ShopBrandingManager.save(self.data)
        self.accept()

    def get_data(self) -> dict:
        return self.data


# ═══════════════════════════════════════════════════════════════
#  PRODUCT FIELDS MANAGER DIALOG
# ═══════════════════════════════════════════════════════════════
class ProductFieldsManagerDialog(QDialog):
    """Bilingual dialog showing only fields for the current shop type."""

    fields_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        shop = SHOP_TYPES.get(get_field_manager().get_shop_type(), {})
        shop_en = shop.get('en', 'General')
        shop_ur = shop.get('ur', '')
        self.setWindowTitle(f'Product Fields Manager - {shop_en} / {shop_ur}')
        self.setMinimumSize(800, 700)
        self.fm = get_field_manager()
        self._category_checkboxes = {}
        self._field_checkboxes = {}
        self._build_ui()

    def _bilingual_label(self, defn):
        en = defn.get('label_en', defn.get('label', ''))
        ur = defn.get('label_ur', '')
        return f"{en} / {ur}" if ur else en

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setSpacing(8)

        hdr = QLabel('Enable or disable fields for current shop type.')
        hdr.setStyleSheet('color:#666; font-size:11px; padding:4px;')
        hdr.setWordWrap(True)
        root.addWidget(hdr)

        btn_bar = QHBoxLayout()
        select_all_btn = QPushButton('Select All / سب منتخب')
        _dlg_set_icon(select_all_btn, 'select-all')
        select_all_btn.clicked.connect(self._select_all)
        deselect_all_btn = QPushButton('Deselect All / سب ہٹا')
        _dlg_set_icon(deselect_all_btn, 'select-none')
        deselect_all_btn.clicked.connect(self._deselect_all)
        reset_btn = QPushButton('Reset / ڈیفالٹ')
        _dlg_set_icon(reset_btn, 'refresh')
        reset_btn.clicked.connect(self._reset_defaults)
        add_custom_btn = QPushButton('+ Add Custom / حسب ضرورت')
        _dlg_set_icon(add_custom_btn, 'add')
        add_custom_btn.setStyleSheet('background:#27ae60; color:white; font-weight:bold; border-radius:4px;')
        add_custom_btn.clicked.connect(self._add_custom_field)
        btn_bar.addWidget(select_all_btn)
        btn_bar.addWidget(deselect_all_btn)
        btn_bar.addWidget(reset_btn)
        btn_bar.addStretch()
        btn_bar.addWidget(add_custom_btn)
        root.addLayout(btn_bar)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(_sb_as_needed())
        scroll.setVerticalScrollBarPolicy(_sb_always_on())

        container = QWidget()
        grid = QGridLayout(container)
        grid.setSpacing(12)

        categories = self.fm.get_fields_by_category(shop_filter=True)
        row = 0
        for cat_name, fields in categories.items():
            if not fields:
                continue
            grp = QGroupBox(cat_name)
            grp.setStyleSheet(
                'QGroupBox{font-weight:bold; color:#2c3e50; border:1px solid #bdc3c7; '
                'border-radius:4px; margin-top:8px; padding-top:4px;}'
                'QGroupBox::title{subcontrol-origin:margin; left:8px; padding:0 4px;}')
            gl = QGridLayout(grp)
            gl.setSpacing(4)
            cat_cb = QCheckBox('Enable All / سب فعال')
            cat_cb.setStyleSheet('font-weight:bold; color:#2980b9;')
            cat_cb.stateChanged.connect(lambda state, c=cat_name: self._toggle_category(c, state))
            gl.addWidget(cat_cb, 0, 0, 1, 2)
            self._category_checkboxes[cat_name] = cat_cb

            col = 0
            f_row = 1
            for key in sorted(fields, key=lambda k: fields[k].get('label_en', k)):
                defn = fields[key]
                cb = QCheckBox(self._bilingual_label(defn))
                cb.setChecked(self.fm.is_enabled(key))
                cb.setProperty('field_key', key)
                cb.toggled.connect(lambda checked, k=key: self._on_field_toggled(k, checked))
                self._field_checkboxes[key] = cb
                gl.addWidget(cb, f_row, col)
                col += 1
                if col >= 2:
                    col = 0
                    f_row += 1
            grid.addWidget(grp, row, 0)
            row += 1

        custom_fields = [f for f in self.fm._custom_fields]
        if custom_fields:
            custom_grp = QGroupBox('Custom Fields / حسب ضرورت فیلڈز')
            custom_grp.setStyleSheet(
                'QGroupBox{font-weight:bold; color:#8e44ad; border:1px solid #9b59b6; '
                'border-radius:4px; margin-top:8px; padding-top:4px;}')
            cgl = QVBoxLayout(custom_grp)
            for cf in custom_fields:
                hw = QHBoxLayout()
                cb = QCheckBox(self._bilingual_label(cf))
                cb.setChecked(self.fm.is_enabled(cf['key']))
                cb.toggled.connect(lambda checked, k=cf['key']: self._on_field_toggled(k, checked))
                self._field_checkboxes[cf['key']] = cb
                hw.addWidget(cb)
                del_btn = QPushButton('Remove / ہٹائیں')
                del_btn.setFixedWidth(90)
                del_btn.setStyleSheet(
                    'QPushButton{background:#e74c3c;color:white;font-size:10px;border:none;border-radius:3px;}'
                    'QPushButton:hover{background:#ec7063;}'
                    'QPushButton:pressed{background:#c0392b;}')
                del_btn.clicked.connect(lambda _, k=cf['key']: self._remove_custom_field(k))
                hw.addWidget(del_btn)
                cgl.addLayout(hw)
            grid.addWidget(custom_grp, row, 0)

        scroll.setWidget(container)
        root.addWidget(scroll, 1)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self._save_and_close)
        btns.rejected.connect(self.reject)
        root.addWidget(btns)

    def _toggle_category(self, cat_name, state):
        categories = self.fm.get_fields_by_category(shop_filter=True)
        if cat_name in categories:
            for key in categories[cat_name]:
                if key in self._field_checkboxes:
                    self._field_checkboxes[key].setChecked(state == Qt.CheckState.Checked)

    def _on_field_toggled(self, key, checked):
        self.fm.set_enabled(key, checked)

    def _select_all(self):
        for cb in self._field_checkboxes.values():
            cb.setChecked(True)

    def _deselect_all(self):
        for cb in self._field_checkboxes.values():
            cb.setChecked(False)

    def _reset_defaults(self):
        self.fm.reset_to_defaults()
        for key, cb in self._field_checkboxes.items():
            cb.setChecked(self.fm.is_enabled(key))

    def _add_custom_field(self):
        label, ok = QInputDialog.getText(self, 'Add Custom Field / حسب ضرورت فیلڈ', 'Field Label / فیلڈ کا نام:')
        if ok and label.strip():
            types = ['string', 'text', 'integer', 'float', 'date', 'list']
            ftype, ok2 = QInputDialog.getItem(self, 'Field Type / فیلڈ کی قسم', 'Select type / قسم منتخب:', types, 0, False)
            if ok2:
                key = self.fm.add_custom_field(label.strip(), ftype)
                self.fields_changed.emit()
                while self.layout().count():
                    item = self.layout().takeAt(0)
                    if item.widget():
                        item.widget().deleteLater()
                self._category_checkboxes.clear()
                self._field_checkboxes.clear()
                self._build_ui()

    def _remove_custom_field(self, key):
        reply = QMessageBox.question(self, 'Remove Field', 'Remove this custom field?',
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self.fm.remove_custom_field(key)
            self.fields_changed.emit()
            while self.layout().count():
                item = self.layout().takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
            self._category_checkboxes.clear()
            self._field_checkboxes.clear()
            self._build_ui()

    def _save_and_close(self):
        self.fields_changed.emit()
        self.accept()


# ═══════════════════════════════════════════════════════════════
#  COLUMN MANAGER DIALOG
# ═══════════════════════════════════════════════════════════════
class ColumnManagerDialog(QDialog):
    """Dialog to show/hide/reorder table columns."""

    columns_changed = Signal()

    def __init__(self, current_columns, visible_map, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Table Column Manager')
        self.setMinimumWidth(400)
        self.current_columns = current_columns[:]  # [(key, label), ...]
        self.visible_map = dict(visible_map)
        self._build_ui()

    def _build_ui(self):
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel('Check to show, uncheck to hide. Use Up/Down to reorder.'))

        self._list = QListWidget()
        self._list.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        for key, label in self.current_columns:
            item = QListWidgetItem(label)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
            item.setCheckState(Qt.CheckState.Checked if self.visible_map.get(key, True) else Qt.CheckState.Unchecked)
            item.setData(Qt.ItemDataRole.UserRole, key)
            self._list.addItem(item)
        lay.addWidget(self._list)

        btn_row = QHBoxLayout()
        up_btn = QPushButton('Move Up')
        up_btn.clicked.connect(self._move_up)
        down_btn = QPushButton('Move Down')
        down_btn.clicked.connect(self._move_down)
        btn_row.addWidget(up_btn)
        btn_row.addWidget(down_btn)
        btn_row.addStretch()
        lay.addLayout(btn_row)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)

    def _move_up(self):
        row = self._list.currentRow()
        if row > 0:
            item = self._list.takeItem(row)
            self._list.insertItem(row - 1, item)
            self._list.setCurrentRow(row - 1)

    def _move_down(self):
        row = self._list.currentRow()
        if row < self._list.count() - 1:
            item = self._list.takeItem(row)
            self._list.insertItem(row + 1, item)
            self._list.setCurrentRow(row + 1)

    def get_result(self):
        columns = []
        visible = {}
        for i in range(self._list.count()):
            item = self._list.item(i)
            key = item.data(Qt.ItemDataRole.UserRole)
            columns.append((key, item.text()))
            visible[key] = item.checkState() == Qt.CheckState.Checked
        return columns, visible


# ═══════════════════════════════════════════════════════════════
#  BARCODE RENDERER
# ═══════════════════════════════════════════════════════════════
class BarcodeRenderer:
    @staticmethod
    def render(barcode_value: str, max_width_px: int, max_height_px: int, dpi: int = 300):
        if not barcode_value or not BARCODE_AVAILABLE or not PIL_AVAILABLE:
            return None
        try:
            val = barcode_value.strip()
            if len(val) == 13 and val.isdigit():
                bc_cls = barcode.get_barcode_class('ean13')
            elif len(val) == 12 and val.isdigit():
                bc_cls = barcode.get_barcode_class('upca')
            else:
                bc_cls = barcode.get_barcode_class('code128')

            num_modules = BarcodeRenderer._estimate_modules(bc_cls, val)
            total_modules = num_modules + 20
            max_width_mm = max_width_px * 25.4 / dpi
            ideal_mw = max_width_mm / total_modules
            module_width = max(0.264, min(ideal_mw, 0.50))
            bar_height_mm = max(5.0, module_width * 12)
            max_height_mm = max_height_px * 25.4 / dpi
            if bar_height_mm > max_height_mm * 0.75:
                bar_height_mm = max_height_mm * 0.75

            writer = ImageWriter()
            options = {
                'module_width': module_width,
                'module_height': bar_height_mm,
                'quiet_zone': 6.5,
                'font_size': 0,
                'text_distance': 0,
                'background': 'white',
                'foreground': 'black',
                'write_text': False,
                'dpi': dpi,
            }
            bc_instance = bc_cls(val, writer=writer)
            buf = BytesIO()
            bc_instance.write(buf, options=options)
            buf.seek(0)

            pil_img = Image.open(buf).convert('RGB')
            img_w, img_h = pil_img.size
            scale = min(max_width_px / img_w, max_height_px / img_h, 1.0)
            if scale < 1.0:
                pil_img = pil_img.resize((int(img_w * scale), int(img_h * scale)), Image.Resampling.NEAREST)

            data = pil_img.tobytes('raw', 'RGB')
            qi = QImage(data, pil_img.width, pil_img.height, pil_img.width * 3, QImage.Format.Format_RGB888)
            return QPixmap.fromImage(qi)
        except Exception as exc:
            print(f'[BarcodeRenderer] error: {exc}')
            return None

    @staticmethod
    def _estimate_modules(bc_cls, value: str) -> int:
        try:
            if 'ean13' in str(bc_cls).lower(): return 95
            if 'upca' in str(bc_cls).lower(): return 95
            return len(value) * 11 + 35
        except Exception:
            return 100


# ═══════════════════════════════════════════════════════════════
#  QR RENDERER
# ═══════════════════════════════════════════════════════════════
class QRRenderer:
    @staticmethod
    def render(data: str, size_px: int):
        if not QR_AVAILABLE or not data:
            return None
        try:
            qr = qrcode.QRCode(box_size=4, border=2)
            qr.add_data(data)
            qr.make(fit=True)
            pil_img = qr.make_image(fill_color='black', back_color='white').convert('RGB')
            pil_img = pil_img.resize((size_px, size_px), Image.Resampling.LANCZOS)
            raw = pil_img.tobytes('raw', 'RGB')
            qi = QImage(raw, pil_img.width, pil_img.height, pil_img.width * 3, QImage.Format.Format_RGB888)
            return QPixmap.fromImage(qi)
        except Exception as exc:
            print(f'[QRRenderer] error: {exc}')
            return None



# ═══════════════════════════════════════════════════════════════
#  LABEL PAINTER  -  Professional Retail Sticker Layout
# ═══════════════════════════════════════════════════════════════
class LabelPainter:
    MARGIN_RATIO = 0.030
    RULE_WIDTH = 0.5
    RULE_COLOR = QColor('#cccccc')

    def __init__(self, options: dict, shop_info: dict, dpi: int = 96):
        self.opt = options
        self.shop_info = shop_info
        self.dpi = dpi

    def draw(self, painter: QPainter, rect: QRectF, product: dict):
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)

        W = rect.width()
        H = rect.height()
        M = max(2.0, W * self.MARGIN_RATIO)

        painter.setPen(QPen(QColor('#000000'), 0.8))
        painter.setBrush(QBrush(Qt.GlobalColor.white))
        painter.drawRect(rect)

        inner = QRectF(rect.x() + M, rect.y() + M, W - 2 * M, H - 2 * M)
        sections = self._plan_sections(inner.width(), inner.height(), product)
        if not sections:
            painter.restore()
            return

        y = inner.y()
        for idx, (name, h) in enumerate(sections):
            if h <= 0:
                continue
            sec_rect = QRectF(inner.x(), y, inner.width(), h)
            self._draw_section(painter, name, sec_rect, product)
            y += h
            if idx < len(sections) - 1:
                rx = inner.x() + inner.width() * 0.04
                ry = y + 0.5
                painter.setPen(QPen(self.RULE_COLOR, self.RULE_WIDTH))
                painter.drawLine(int(rx), int(ry), int(inner.x() + inner.width() * 0.96), int(ry))
                y += 1

        painter.restore()

    def _plan_sections(self, ww, wh, product):
        fm = get_field_manager()
        blueprint = []
        # Header
        if self.opt.get('show_shop_name') or self.opt.get('show_logo') or self.opt.get('show_date'):
            blueprint.append(('header', 0.10, True))
        # Dynamic fields
        label_field_map = [
            ('show_product_name', 'product_name', 'product'),
            ('show_sku', 'sku', 'sku'),
            ('show_category', 'category', 'category'),
            ('show_barcode', 'barcode', 'barcode'),
            ('show_qr', 'qr_code', 'qr'),
            ('show_sale_price', 'retail_price', 'price'),
        ]
        for opt_key, field_key, section_name in label_field_map:
            if self.opt.get(opt_key) and fm.is_enabled(field_key):
                if section_name == 'product' and product.get(fm.get_field('product_name')['db_field']):
                    blueprint.append((section_name, 0.10, True))
                elif section_name == 'sku' and (product.get('code') or product.get('barcode')):
                    blueprint.append((section_name, 0.07, True))
                elif section_name == 'category' and product.get('category'):
                    blueprint.append((section_name, 0.07, True))
                elif section_name == 'barcode' and product.get('barcode'):
                    blueprint.append((section_name, 0.43, True))
                elif section_name == 'qr' and product.get('barcode'):
                    blueprint.append((section_name, 0.20, True))
                elif section_name == 'price':
                    blueprint.append((section_name, 0.10, True))

        # Custom field selections
        for key in self.opt.get('show_custom_fields', []):
            if fm.is_enabled(key) and product.get(fm.get_field(key)['db_field']):
                blueprint.append((f'custom_{key}', 0.07, True))

        active = [(n, w) for n, w, enabled in blueprint if enabled]
        if not active:
            return []
        total_w = sum(w for _, w in active)
        rule_count = len(active) - 1
        available = wh - rule_count
        return [(name, available * (w / total_w)) for name, w in active]

    def _draw_section(self, painter, name, rect, product):
        if name.startswith('custom_'):
            field_key = name.replace('custom_', '')
            self._draw_custom_field(painter, rect, product, field_key)
            return
        dispatch = {
            'header': self._draw_header,
            'product': self._draw_product_name,
            'sku': self._draw_sku,
            'category': self._draw_category,
            'barcode': self._draw_barcode,
            'qr': self._draw_qr,
            'price': self._draw_price,
        }
        if name in dispatch:
            dispatch[name](painter, rect, product)

    def _draw_header(self, painter, rect, product):
        H = rect.height(); x = rect.x(); y = rect.y(); W = rect.width()
        date_str = ''
        if self.opt.get('show_date'):
            date_str = datetime.now().strftime('%d/%m/%Y')
        date_w = 0.0
        if date_str:
            date_pt = max(4, int(H * 0.28))
            date_font = QFont('Helvetica', date_pt)
            painter.setFont(date_font)
            fm = QFontMetrics(date_font)
            date_w = fm.horizontalAdvance(date_str) + 4
            painter.setPen(QColor('#666666'))
            painter.drawText(QRectF(x + W - date_w, y, date_w, H),
                             Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, date_str)

        logo_w = 0.0
        has_logo = (self.opt.get('show_logo') and self.shop_info.get('logo') and os.path.isfile(self.shop_info['logo']))
        if has_logo:
            logo_size = int(H * 0.88)
            pix = QPixmap(self.shop_info['logo']).scaled(logo_size, logo_size,
                Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            py = y + (H - pix.height()) / 2
            painter.drawPixmap(int(x), int(py), pix)
            logo_w = pix.width() + 4

        if self.opt.get('show_shop_name') and self.shop_info.get('name'):
            avail_w = W - logo_w - date_w - 4
            name_pt = max(5, int(H * 0.36))
            name_font = QFont('Helvetica', name_pt, QFont.Weight.Bold)
            painter.setFont(name_font)
            painter.setPen(QColor('#000000'))
            name_h = H * 0.55
            painter.drawText(QRectF(x + logo_w, y, avail_w, name_h),
                             Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.shop_info['name'])
            sub_parts = []
            if self.shop_info.get('address'): sub_parts.append(self.shop_info['address'])
            if self.shop_info.get('phone'): sub_parts.append(self.shop_info['phone'])
            if sub_parts:
                sub_pt = max(4, int(H * 0.22))
                sub_font = QFont('Helvetica', sub_pt)
                painter.setFont(sub_font)
                painter.setPen(QColor('#555555'))
                painter.drawText(QRectF(x + logo_w, y + name_h, avail_w, H - name_h),
                                 Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, ' | '.join(sub_parts))

    def _draw_product_name(self, painter, rect, product):
        fm = get_field_manager()
        name = product.get(fm.get_field('product_name')['db_field'], '')
        if not name:
            return
        pt = max(6, min(int(rect.height() * 0.50), 11))
        font = QFont('Helvetica', pt, QFont.Weight.Bold)
        painter.setFont(font)
        painter.setPen(QColor('#000000'))
        painter.drawText(rect, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextWordWrap, name[:50])

    def _draw_sku(self, painter, rect, product):
        sku = product.get('code') or product.get('barcode', '')
        if not sku:
            return
        pt = max(5, int(rect.height() * 0.42))
        font = QFont('Courier New', pt)
        painter.setFont(font)
        painter.setPen(QColor('#444444'))
        painter.drawText(rect, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter, f'SKU: {sku[:28]}')

    def _draw_category(self, painter, rect, product):
        cat = product.get('category', '')
        if not cat:
            return
        pt = max(5, int(rect.height() * 0.42))
        font = QFont('Helvetica', pt)
        painter.setFont(font)
        painter.setPen(QColor('#666666'))
        painter.drawText(rect, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter, f'Cat: {cat[:28]}')

    def _draw_barcode(self, painter, rect, product):
        val = product.get('barcode', '')
        if not val:
            return
        num_h = max(10, int(rect.height() * 0.15))
        bar_rect = QRectF(rect.x(), rect.y(), rect.width(), rect.height() - num_h)
        v_pad = bar_rect.height() * 0.03
        max_w = int(bar_rect.width() * 0.94)
        max_h = int(bar_rect.height() - 2 * v_pad)
        pix = BarcodeRenderer.render(val, max_w, max_h, dpi=self.dpi)
        if pix:
            px = rect.x() + (rect.width() - pix.width()) / 2
            py = bar_rect.y() + v_pad + (max_h - pix.height()) / 2
            painter.drawPixmap(int(px), int(py), pix)
        else:
            pt = max(6, int(bar_rect.height() * 0.28))
            font = QFont('Courier New', pt, QFont.Weight.Bold)
            painter.setFont(font)
            painter.setPen(QColor('#000000'))
            painter.drawText(bar_rect, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter, val)
        num_rect = QRectF(rect.x(), rect.y() + rect.height() - num_h, rect.width(), num_h)
        num_pt = max(5, int(num_h * 0.70))
        num_font = QFont('Courier New', num_pt)
        painter.setFont(num_font)
        painter.setPen(QColor('#000000'))
        painter.drawText(num_rect, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter, val)

    def _draw_qr(self, painter, rect, product):
        val = product.get('barcode', '')
        if not val:
            return
        size = int(min(rect.width(), rect.height()) * 0.90)
        pix = QRRenderer.render(val, size)
        if pix:
            px = rect.x() + (rect.width() - pix.width()) / 2
            py = rect.y() + (rect.height() - pix.height()) / 2
            painter.drawPixmap(int(px), int(py), pix)

    def _draw_price(self, painter, rect, product):
        price = product.get('sale_price') or product.get('retail_price') or 0
        price_str = f'Rs. {price:,.0f}'
        pt = max(7, min(int(rect.height() * 0.54), 14))
        font = QFont('Helvetica', pt, QFont.Weight.Bold)
        painter.setPen(QPen(QColor('#aaaaaa'), 0.3))
        painter.drawLine(int(rect.x() + rect.width() * 0.10), int(rect.y()),
                         int(rect.x() + rect.width() * 0.90), int(rect.y()))
        painter.setFont(font)
        painter.setPen(QColor('#000000'))
        painter.drawText(rect, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter, price_str)

    def _draw_custom_field(self, painter, rect, product, field_key):
        fm = get_field_manager()
        field = fm.get_field(field_key)
        if not field:
            return
        val = product.get(field['db_field'], '')
        if not val:
            return
        pt = max(5, int(rect.height() * 0.40))
        font = QFont('Helvetica', pt)
        painter.setFont(font)
        painter.setPen(QColor('#444444'))
        label = field.get('label_en', field.get('label', field_key))
        text = f'{label}: {str(val)[:35]}'
        painter.drawText(rect, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter, text)


# ═══════════════════════════════════════════════════════════════
#  ADVANCED LABEL DIALOG  (Enhanced with Dynamic Field Selection)
# ═══════════════════════════════════════════════════════════════
class AdvancedLabelDialog(QDialog):
    batch_print_requested = Signal(str)

    def __init__(self, products_data, parent=None, shop_info=None):
        super().__init__(parent)
        self.products_data = products_data
        self.shop_info = shop_info or ShopBrandingManager.load()
        self.fm = get_field_manager()
        self.setWindowTitle('Advanced Label Printing')
        self.setMinimumSize(1100, 750)
        self.resize(1200, 800)

        self.label_size = 'auto'
        self.print_type = 'sticker_roll'
        self.columns_a4 = 3
        self.roll_width_mm = 58

        # Default content options
        self.show_shop_name = True
        self.show_logo = bool(self.shop_info.get('logo'))
        self.show_product_name = True
        self.show_sku = True
        self.show_category = False
        self.show_sale_price = True
        self.show_purchase_price = False
        self.show_barcode = True
        self.show_qr = False
        self.show_date = False
        self.show_location = False
        self.show_custom_fields = []
        self.custom_text = ''

        # Load saved label settings
        self._load_label_settings()
        self._setup_ui()
        self._update_preview()

    def _load_label_settings(self):
        saved = self.fm.load_label_settings()
        if saved:
            for key in ['show_shop_name', 'show_logo', 'show_product_name', 'show_sku',
                        'show_category', 'show_sale_price', 'show_purchase_price',
                        'show_barcode', 'show_qr', 'show_date', 'show_location']:
                if key in saved:
                    setattr(self, key, saved[key])
            self.show_custom_fields = saved.get('show_custom_fields', [])
            self.custom_text = saved.get('custom_text', '')

    def _save_label_settings(self):
        settings = {
            'show_shop_name': self.show_shop_name,
            'show_logo': self.show_logo,
            'show_product_name': self.show_product_name,
            'show_sku': self.show_sku,
            'show_category': self.show_category,
            'show_sale_price': self.show_sale_price,
            'show_purchase_price': self.show_purchase_price,
            'show_barcode': self.show_barcode,
            'show_qr': self.show_qr,
            'show_date': self.show_date,
            'show_location': self.show_location,
            'show_custom_fields': self.show_custom_fields,
            'custom_text': self.custom_text,
        }
        self.fm.save_label_settings(settings)

    def _setup_ui(self):
        root = QHBoxLayout(self)
        root.setSpacing(10)

        ctrl_scroll = QScrollArea()
        ctrl_scroll.setWidgetResizable(True)
        ctrl_scroll.setFrameShape(QFrame.Shape.NoFrame)
        ctrl_scroll.setHorizontalScrollBarPolicy(_sb_as_needed())
        ctrl_scroll.setVerticalScrollBarPolicy(_sb_always_on())
        ctrl_scroll.setMinimumWidth(340)
        ctrl_scroll.setMaximumWidth(420)
        ctrl_scroll.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)

        ctrl_widget = QWidget()
        ctrl_layout = QVBoxLayout(ctrl_widget)
        ctrl_layout.setSpacing(10)

        branding_btn = QPushButton(' Shop Branding Settings')
        _dlg_set_icon(branding_btn, 'shop branding')
        branding_btn.setMinimumHeight(34)
        branding_btn.setStyleSheet(
            'QPushButton{background:#2980b9;color:white;font-weight:bold;border-radius:4px;border:none;}'
            'QPushButton:hover{background:#5dade2;}'
            'QPushButton:pressed{background:#1f618d;}')
        branding_btn.clicked.connect(self._open_branding_dialog)
        ctrl_layout.addWidget(branding_btn)

        # Size group
        size_grp = QGroupBox('Label Size')
        size_form = QFormLayout(size_grp)
        self.size_combo = QComboBox()
        self.size_combo.addItems([
            'Auto (Recommended)', '38 x 25 mm', '50 x 25 mm',
            '58 x 40 mm', '60 x 40 mm', '80 x 50 mm', 'Custom'
        ])
        self.size_combo.currentTextChanged.connect(self._on_size_changed)
        size_form.addRow('Size:', self.size_combo)

        self._custom_size_row = QWidget()
        csr = QHBoxLayout(self._custom_size_row)
        csr.setContentsMargins(0, 0, 0, 0)
        self._cw_spin = QDoubleSpinBox()
        self._cw_spin.setRange(20, 300); self._cw_spin.setValue(50)
        self._cw_spin.setSuffix(' mm'); self._cw_spin.valueChanged.connect(self._update_preview)
        self._ch_spin = QDoubleSpinBox()
        self._ch_spin.setRange(15, 300); self._ch_spin.setValue(30)
        self._ch_spin.setSuffix(' mm'); self._ch_spin.valueChanged.connect(self._update_preview)
        csr.addWidget(QLabel('W:')); csr.addWidget(self._cw_spin)
        csr.addWidget(QLabel('H:')); csr.addWidget(self._ch_spin)
        size_form.addRow('Custom:', self._custom_size_row)
        self._custom_size_row.setVisible(False)
        ctrl_layout.addWidget(size_grp)

        # Print type
        pt_grp = QGroupBox('Print Type')
        pt_lay = QVBoxLayout(pt_grp)
        self._roll_radio = QRadioButton('Sticker Roll')
        self._a4_radio = QRadioButton('A4 Sheet')
        self._roll_radio.setChecked(True)
        self._roll_radio.toggled.connect(self._on_print_type_changed)
        pt_lay.addWidget(self._roll_radio)
        pt_lay.addWidget(self._a4_radio)

        self._roll_options = QWidget()
        ro = QHBoxLayout(self._roll_options); ro.setContentsMargins(0, 0, 0, 0)
        ro.addWidget(QLabel('Roll width:'))
        self._roll_combo = QComboBox()
        self._roll_combo.addItems(['40 mm', '58 mm', '80 mm'])
        self._roll_combo.setCurrentText('58 mm')
        self._roll_combo.currentTextChanged.connect(self._update_preview)
        ro.addWidget(self._roll_combo)
        pt_lay.addWidget(self._roll_options)

        self._a4_options = QWidget()
        ao = QHBoxLayout(self._a4_options); ao.setContentsMargins(0, 0, 0, 0)
        ao.addWidget(QLabel('Columns:'))
        self._cols_spin = QSpinBox()
        self._cols_spin.setRange(1, 6); self._cols_spin.setValue(3)
        self._cols_spin.valueChanged.connect(self._update_preview)
        ao.addWidget(self._cols_spin)
        self._a4_options.setVisible(False)
        pt_lay.addWidget(self._a4_options)
        ctrl_layout.addWidget(pt_grp)

        # Content Options - Dynamic
        content_grp = QGroupBox('Content Options')
        cg_lay = QGridLayout(content_grp)
        toggles = [
            ('Shop Name', 'show_shop_name'),
            ('Logo', 'show_logo'),
            ('Product Name', 'show_product_name'),
            ('SKU / Code', 'show_sku'),
            ('Category', 'show_category'),
            ('Sale Price', 'show_sale_price'),
            ('Purchase Price', 'show_purchase_price'),
            ('Barcode', 'show_barcode'),
            ('QR Code', 'show_qr'),
            ('Date', 'show_date'),
            ('Location', 'show_location'),
        ]
        self._toggle_cbs = {}
        for i, (label, attr) in enumerate(toggles):
            cb = QCheckBox(label)
            cb.setChecked(getattr(self, attr))
            cb.toggled.connect(lambda checked, a=attr: self._on_toggle(a, checked))
            cg_lay.addWidget(cb, i // 2, i % 2)
            self._toggle_cbs[attr] = cb

        # Dynamic custom field checkboxes
        enabled_fields = self.fm.get_enabled_fields()
        self._custom_field_cbs = []
        custom_row = (len(toggles) + 1) // 2
        cf_col = 0
        for key, defn in enabled_fields.items():
            if key in ['show_shop_name', 'show_logo', 'show_product_name', 'show_sku',
                       'show_category', 'show_sale_price', 'show_purchase_price',
                       'show_barcode', 'show_qr', 'show_date', 'show_location']:
                continue
            if defn['type'] not in [self.fm.TYPE_IMAGE, self.fm.TYPE_BOOLEAN]:
                cb = QCheckBox(defn.get('label_en', defn.get('label', key)))
                cb.setChecked(key in self.show_custom_fields)
                cb.toggled.connect(lambda checked, k=key: self._on_custom_field_toggled(k, checked))
                cg_lay.addWidget(cb, custom_row, cf_col)
                self._custom_field_cbs.append((cb, key))
                cf_col += 1
                if cf_col >= 2:
                    cf_col = 0
                    custom_row += 1

        self._custom_text_edit = QTextEdit()
        self._custom_text_edit.setPlaceholderText('Custom text...')
        self._custom_text_edit.setMaximumHeight(48)
        self._custom_text_edit.setPlainText(self.custom_text)
        self._custom_text_edit.textChanged.connect(
            lambda: self._on_toggle('custom_text', self._custom_text_edit.toPlainText()))
        cg_lay.addWidget(QLabel('Custom:'), custom_row, 0)
        cg_lay.addWidget(self._custom_text_edit, custom_row, 1)
        ctrl_layout.addWidget(content_grp)

        # Batch Print
        batch_grp = QGroupBox('Batch Print')
        bg = QVBoxLayout(batch_grp)
        for label, key in [
            (' Print All Products', 'all'),
            (' Print Selected', 'selected'),
            (' Print by Category', 'category'),
            (' Print Search Results', 'search'),
        ]:
            btn = QPushButton(label); btn.setMinimumHeight(30)
            _dlg_set_icon(btn, 'print')
            btn.clicked.connect(lambda _, k=key: self.batch_print_requested.emit(k))
            bg.addWidget(btn)
        ctrl_layout.addWidget(batch_grp)

        # Export
        exp_grp = QGroupBox('Export / Print')
        eg = QHBoxLayout(exp_grp)
        for label, slot, ico in [
            (' PDF [P]', self._export_pdf, 'export'),
            (' PNG [F3]', self._export_png, 'image'),
            (' JPEG [J]', lambda: self._export_image('JPEG'), 'image'),
            (' Print [F4]', self._print_labels, 'print'),
        ]:
            btn = QPushButton(label); btn.setMinimumHeight(30)
            _dlg_set_icon(btn, ico)
            btn.clicked.connect(slot); eg.addWidget(btn)
        ctrl_layout.addWidget(exp_grp)
        ctrl_layout.addStretch()

        ctrl_scroll.setWidget(ctrl_widget)

        preview_grp = QGroupBox('Live Preview')
        prev_lay = QVBoxLayout(preview_grp)
        self._preview_lbl = QLabel()
        self._preview_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._preview_lbl.setMinimumSize(420, 420)
        self._preview_lbl.setStyleSheet('border:1px solid #aaa; background:#f7f7f7;')
        self._preview_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        prev_lay.addWidget(self._preview_lbl)

        root.addWidget(ctrl_scroll, 0)
        root.addWidget(preview_grp, 1)

        QShortcut(QKeySequence('F4'), self).activated.connect(self._print_labels)
        QShortcut(QKeySequence('P'), self).activated.connect(self._export_pdf)
        QShortcut(QKeySequence('J'), self).activated.connect(lambda: self._export_image('JPEG'))
        QShortcut(QKeySequence('F3'), self).activated.connect(self._export_png)

    def _on_custom_field_toggled(self, key, checked):
        if checked and key not in self.show_custom_fields:
            self.show_custom_fields.append(key)
        elif not checked and key in self.show_custom_fields:
            self.show_custom_fields.remove(key)
        self._update_preview()

    def _open_branding_dialog(self):
        dlg = ShopBrandingDialog(self.shop_info, self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.shop_info = dlg.get_data()
            self._update_preview()

    def _get_label_size_mm(self):
        t = self.size_combo.currentText()
        if t == 'Auto (Recommended)':
            if self.show_qr: return (80.0, 50.0)
            if self.show_barcode: return (58.0, 40.0)
            return (38.0, 25.0)
        if t == 'Custom':
            return (self._cw_spin.value(), self._ch_spin.value())
        try:
            parts = t.replace('mm', '').split('x')
            return (float(parts[0].strip()), float(parts[1].strip()))
        except Exception:
            return (58.0, 40.0)

    def _on_size_changed(self, text):
        self._custom_size_row.setVisible(text == 'Custom')
        self._update_preview()

    def _on_print_type_changed(self):
        is_roll = self._roll_radio.isChecked()
        self.print_type = 'sticker_roll' if is_roll else 'a4_sheet'
        self._roll_options.setVisible(is_roll)
        self._a4_options.setVisible(not is_roll)
        self._update_preview()

    def _on_toggle(self, attr, value):
        if attr == 'custom_text':
            self.custom_text = value
        else:
            setattr(self, attr, value)
        self._update_preview()

    def _make_painter_options(self):
        return {
            'show_shop_name': self.show_shop_name,
            'show_logo': self.show_logo,
            'show_product_name': self.show_product_name,
            'show_sku': self.show_sku,
            'show_category': self.show_category,
            'show_sale_price': self.show_sale_price,
            'show_purchase_price': self.show_purchase_price,
            'show_barcode': self.show_barcode,
            'show_qr': self.show_qr,
            'show_date': self.show_date,
            'show_location': self.show_location,
            'show_custom_fields': self.show_custom_fields,
            'custom_text': self.custom_text,
        }

    def _update_preview(self):
        if not self.products_data:
            self._preview_lbl.setText('No products to preview')
            return
        product = self.products_data[0]
        w_mm, h_mm = self._get_label_size_mm()
        dpi = 150
        w_px = max(100, int(w_mm * dpi / 25.4))
        h_px = max(60, int(h_mm * dpi / 25.4))

        img = QImage(w_px, h_px, QImage.Format.Format_ARGB32)
        img.fill(Qt.GlobalColor.white)
        painter = QPainter(img)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        LabelPainter(self._make_painter_options(), self.shop_info, dpi=dpi).draw(
            painter, QRectF(0, 0, w_px, h_px), product)
        painter.end()

        pix = QPixmap.fromImage(img)
        avail = self._preview_lbl.size()
        scaled = pix.scaled(avail, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self._preview_lbl.setPixmap(scaled)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_preview()

    def closeEvent(self, event):
        self._save_label_settings()
        super().closeEvent(event)

    def _render_to_printer(self, printer: QPrinter):
        p_rect = printer.pageRect(QPrinter.Unit.Point)
        pw, ph = p_rect.width(), p_rect.height()
        w_mm, h_mm = self._get_label_size_mm()
        lw = w_mm * 2.83465
        lh = h_mm * 2.83465

        if self.print_type == 'sticker_roll':
            roll_mm = int(self._roll_combo.currentText().split()[0])
            lw = roll_mm * 2.83465
            cols = 1
        else:
            cols = self._cols_spin.value()

        rows = max(1, int(ph // lh))
        total_w = cols * lw
        ml = (pw - total_w) / 2
        mt = (ph - rows * lh) / 2

        painter = QPainter(printer)
        dpi_print = printer.resolution()
        lp = LabelPainter(self._make_painter_options(), self.shop_info, dpi=dpi_print)

        page_products = self.products_data[:]
        while page_products:
            for row in range(rows):
                for col in range(cols):
                    if not page_products:
                        break
                    prod = page_products.pop(0)
                    x = ml + col * lw; y = mt + row * lh
                    lp.draw(painter, QRectF(x, y, lw, lh), prod)
                if not page_products:
                    break
            if page_products:
                printer.newPage()
        painter.end()

    def _export_pdf(self):
        path, _ = QFileDialog.getSaveFileName(self, 'Save PDF', 'labels.pdf', 'PDF Files (*.pdf)')
        if not path: return
        pr = QPrinter(QPrinter.PrinterMode.HighResolution)
        pr.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
        pr.setOutputFileName(path)
        pr.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        self._render_to_printer(pr)
        QMessageBox.information(self, 'PDF', f'Saved: {path}')

    def _export_png(self):
        self._export_image('PNG')

    def _export_image(self, fmt):
        d = 'stickers'; os.makedirs(d, exist_ok=True)
        prod = self.products_data[0] if self.products_data else {}
        name = prod.get('name', 'label').replace(' ', '_')
        ts = datetime.now().strftime('%Y%m%d_%H%M%S')
        ext = fmt.lower().replace('jpeg', 'jpg')
        path = os.path.join(d, f'{name}_{ts}.{ext}')

        w_mm, h_mm = self._get_label_size_mm()
        dpi = 300
        w_px = int(w_mm * dpi / 25.4)
        h_px = int(h_mm * dpi / 25.4)
        img = QImage(w_px, h_px, QImage.Format.Format_RGB32)
        img.fill(Qt.GlobalColor.white)
        p = QPainter(img)
        LabelPainter(self._make_painter_options(), self.shop_info, dpi=dpi).draw(
            p, QRectF(0, 0, w_px, h_px), prod)
        p.end()
        img.save(path)
        QMessageBox.information(self, fmt, f'Saved: {path}')

    def _print_labels(self):
        pr = QPrinter(QPrinter.PrinterMode.HighResolution)
        pr.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        dlg = QPrintDialog(pr, self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self._render_to_printer(pr)
            QMessageBox.information(self, 'Print', 'Labels sent to printer.')


# ═══════════════════════════════════════════════════════════════
#  FIELD MAPPING DIALOG  (Enhanced for Dynamic Fields)
# ═══════════════════════════════════════════════════════════════
class FieldMappingDialog(QDialog):
    def __init__(self, headers, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Map CSV Columns to Fields')
        self.setMinimumWidth(520)
        layout = QVBoxLayout(self)

        fm = get_field_manager()
        enabled = fm.get_enabled_fields()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setMinimumHeight(400)
        scroll_widget = QWidget()
        form = QFormLayout(scroll_widget)
        form.setSpacing(6)

        self.mappings = {}
        # Core fields first
        priority_order = [
            'product_name', 'product_code', 'sku', 'barcode', 'serial_number',
            'category', 'brand', 'model', 'sub_category', 'description',
            'tags', 'keywords', 'purchase_price', 'retail_price', 'wholesale_price',
            'tax_percentage', 'discount', 'stock_quantity', 'low_stock_alert',
            'reorder_level', 'unit', 'supplier_name', 'supplier_phone',
            'supplier_email', 'supplier_address', 'supplier_company',
            'warranty_period', 'warranty_type', 'location', 'warehouse',
            'shelf', 'batch_number', 'lot_number', 'expiry_date',
            'expiry_alert_days', 'manufacturing_date', 'manufacturer',
            'country_of_origin', 'mobile_color', 'compatible_models',
            'alternative_models', 'part_number', 'oem_number', 'quality_grade',
            'clothing_size', 'clothing_color', 'fabric', 'gender',
            'food_category', 'ingredients', 'calories', 'voltage', 'power_rating',
        ]

        for key in priority_order:
            if key in enabled:
                combo = QComboBox()
                combo.addItem('-- ignore --')
                combo.addItems(headers)
                self.mappings[key] = combo
                label = enabled[key].get('label_en', enabled[key].get('label', key))
                form.addRow(f"{label}:", combo)

        # Any remaining enabled fields
        for key, defn in sorted(enabled.items(), key=lambda x: x[1].get('label_en', x[1].get('label', ''))):
            if key not in self.mappings:
                combo = QComboBox()
                combo.addItem('-- ignore --')
                combo.addItems(headers)
                self.mappings[key] = combo
                label = defn.get('label_en', defn.get('label', key))
                form.addRow(f"{label}:", combo)

        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

    def get_mapping(self):
        return {f: c.currentText() for f, c in self.mappings.items() if c.currentText() != '-- ignore --'}


# ═══════════════════════════════════════════════════════════════
#  PRODUCT DETAIL PANEL  (Shows ALL saved fields, bilingual, scrollable)
# ═══════════════════════════════════════════════════════════════
class ProductDetailPanel(QDialog):
    """Bilingual, scrollable product details dialog. Shows every non-empty
    field stored for the product, regardless of which fields are currently
    enabled in the field manager. Information is never hidden because a
    table column is disabled."""

    edit_requested = Signal(int)
    save_requested = Signal(int)
    delete_requested = Signal(int)
    print_requested = Signal(int)


    def __init__(self, product: dict, parent=None):
        super().__init__(parent)
        self.product = product
        fm = get_field_manager()
        name_def = fm.get_field('product_name')
        title_name = product.get(name_def['db_field'] if name_def else 'name', 'Product Details')
        self.setWindowTitle(f'Product: {title_name}')
        self.setMinimumSize(560, 680)
        self.resize(620, 740)
        self.setModal(False)
        self._build_ui()

    def _bilingual_label(self, defn):
        en = defn.get('label_en', defn.get('label', ''))
        ur = defn.get('label_ur', '')
        if ur and ur != en:
            return f"{en}\n{ur}"
        return en

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Image header
        img_lbl = QLabel()
        img_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        img_lbl.setFixedHeight(180)
        img_lbl.setStyleSheet('background:#f0f0f0; border-bottom:1px solid #ddd;')
        img_path = (self.product.get('image_path') or self.product.get('image') or '').strip()
        _loaded = False
        if img_path:
            candidates = [img_path]
            if not os.path.isabs(img_path):
                candidates.append(os.path.join(os.getcwd(), img_path))
            for _c in candidates:
                if os.path.isfile(_c):
                    _pix = QPixmap(_c)
                    if not _pix.isNull():
                        _pix = _pix.scaled(self.width() - 40, 176, Qt.AspectRatioMode.KeepAspectRatio,
                                           Qt.TransformationMode.SmoothTransformation)
                        img_lbl.setPixmap(_pix)
                        _loaded = True
                        break
        if not _loaded:
            img_lbl.setText('No Image / کوئی تصویر نہیں')
            img_lbl.setStyleSheet('color:#aaa; background:#f5f5f5; font-size:14px; border-bottom:1px solid #ddd;')
        outer.addWidget(img_lbl)

        # Scrollable area with all fields
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(_sb_as_needed())
        scroll.setVerticalScrollBarPolicy(_sb_always_on())
        inner = QWidget()
        inner_layout = QVBoxLayout(inner)
        inner_layout.setContentsMargins(16, 12, 16, 12)
        inner_layout.setSpacing(8)

        # Title
        fm = get_field_manager()
        name_def = fm.get_field('product_name')
        name_key = name_def['db_field'] if name_def else 'name'
        title_text = self.product.get(name_key, 'Product')
        title = QLabel(title_text)
        title.setStyleSheet('font-size:16px; font-weight:bold; color:#2c3e50; padding:4px 0;')
        title.setWordWrap(True)
        inner_layout.addWidget(title)

        subtitle_text = f"ID: {self.product.get('id', '-')}"
        if self.product.get('barcode'):
            subtitle_text += f"   |   Barcode: {self.product.get('barcode')}"
        subtitle = QLabel(subtitle_text)
        subtitle.setStyleSheet('font-size:11px; color:#666; padding-bottom:6px;')
        inner_layout.addWidget(subtitle)

        sep = QFrame(); sep.setFrameShape(QFrame.Shape.HLine); sep.setFrameShadow(QFrame.Shadow.Sunken)
        inner_layout.addWidget(sep)

        # Group fields by category
        shop_fields = fm.get_fields_for_current_shop()
        categories = {}
        for key, defn in shop_fields.items():
            cat = defn.get('category', 'Other')
            categories.setdefault(cat, []).append((key, defn))

        # Always show ID first
        id_row = self._make_row('ID', 'آئی ڈی', str(self.product.get('id', '-')), 'id')
        inner_layout.addLayout(id_row)

        purchase = self.product.get('purchase_price', 0) or 0
        retail = self.product.get('retail_price') or self.product.get('sale_price', 0) or 0
        wholesale = self.product.get('wholesale_price', 0) or 0
        tax_pct = self.product.get('tax_percentage', 0) or 0
        tax_amount = fm.calculate_tax_amount(purchase, tax_pct)
        cost_price = fm.calculate_cost_price(purchase, tax_amount)
        profit = fm.calculate_profit(retail, cost_price)
        profit_pct = fm.calculate_profit_percentage(profit, cost_price)
        ws_profit = fm.calculate_wholesale_profit(wholesale, cost_price)

        # Iterate through all shop fields
        any_shown = False
        for cat_name in sorted(categories.keys()):
            fields = categories[cat_name]
            # Filter to only fields that have a meaningful value
            # (skip headings/rows for None/blank/'None'/zero-like text)
            def _is_meaningful(val, *, is_price_number_field: bool = False) -> bool:
                if val is None:
                    return False
                s = str(val).strip()
                if s == '' or s.lower() == 'none':
                    return False
                if is_price_number_field:
                    # Price/number fields: treat 0/0.0/0.00 as empty.
                    return s not in ('0', '0.0', '0.00')
                # Non-price fields: treat zero-like values only as empty.
                return not (s in ('0', '0.0', '0.00'))

            cat_present = []
            for key, defn in fields:
                db_field = defn['db_field']
                value = self.product.get(db_field)

                if value is None:
                    # Try legacy keys
                    legacy = {
                        'product_name': 'name', 'serial_number': 'serial',
                        'barcode': 'barcode', 'stock_quantity': 'stock',
                        'low_stock_alert': 'low_stock', 'batch_number': 'batch',
                        'expiry_date': 'expiry', 'supplier_name': 'supplier',
                        'warranty_period': 'warranty', 'product_code': 'code',
                    }.get(key)
                    if legacy:
                        value = self.product.get(legacy)

                is_price_number_field = key in (
                    'purchase_price', 'retail_price', 'wholesale_price',
                    'profit', 'profit_percentage', 'tax_amount', 'cost_price',
                    'wholesale_profit', 'wholesale_profit_percentage',
                    'tax_percentage', 'discount', 'discount_percentage',
                )

                if not _is_meaningful(value, is_price_number_field=is_price_number_field):
                    continue

                cat_present.append((key, defn, value))

            if not cat_present:
                continue

            any_shown = True
            cat_hdr = QLabel(f"  {cat_name}")

            cat_hdr.setStyleSheet(
                'background:#34495e;color:white;font-weight:bold;font-size:11px;'
                'padding:5px 8px;border-radius:3px;margin-top:6px;')
            inner_layout.addWidget(cat_hdr)

            for key, defn, value in cat_present:
                if defn['type'] == fm.TYPE_FLOAT:
                    try:
                        display = f"Rs. {float(value):,.2f}"
                    except (ValueError, TypeError):
                        display = str(value)
                elif defn['type'] == fm.TYPE_INTEGER:
                    try:
                        display = f"{int(float(value)):,}"
                    except (ValueError, TypeError):
                        display = str(value)
                elif defn['type'] == fm.TYPE_BOOLEAN:
                    display = 'Yes / ہاں' if value else 'No / نہیں'
                else:
                    display = str(value)

                row = self._make_field_row(defn, display, key, self.product, fm)
                inner_layout.addLayout(row)

        # Pricing & Profit (single block) — show only meaningful rows
        pricing_sep = QFrame(); pricing_sep.setFrameShape(QFrame.Shape.HLine); pricing_sep.setFrameShadow(QFrame.Shadow.Sunken)
        inner_layout.addWidget(pricing_sep)

        pricing_hdr = QLabel('  Pricing & Profit / قیمت و منافع')
        pricing_hdr.setStyleSheet(
            'background:#16a085;color:white;font-weight:bold;font-size:11px;'
            'padding:5px 8px;border-radius:3px;margin-top:6px;')
        inner_layout.addWidget(pricing_hdr)

        def _money_2(x):
            try:
                return f"Rs. {float(x):,.2f}"
            except Exception:
                return f"Rs. {x}"

        def _pct_2(x):
            try:
                return f"{float(x):.2f}%"
            except Exception:
                return f"{x}%"

        # Underlying numeric values (skip row when 0/empty)
        rows = [
            ('purchase_price', {'label_en': 'Purchase', 'label_ur': 'خرید قیمت'}, purchase),
            ('retail_price', {'label_en': 'Retail', 'label_ur': 'پرچون قیمت'}, retail),
            ('wholesale_price', {'label_en': 'Wholesale', 'label_ur': 'ہول سیل قیمت'}, wholesale),
            ('profit', {'label_en': 'Profit', 'label_ur': 'منافع'}, profit),
            ('profit_pct', {'label_en': 'Profit %', 'label_ur': 'منافع فیصد'}, profit_pct),
            ('ws_profit', {'label_en': 'Wholesale Profit', 'label_ur': 'ہول سیل منافع'}, ws_profit),
        ]

        any_pricing_row = False
        for key, labels, raw_val in rows:
            if raw_val is None:
                continue
            s = str(raw_val).strip()
            if s == '' or s.lower() == 'none' or s in ('0', '0.0', '0.00'):
                continue
            any_pricing_row = True

            if key == 'profit_pct':
                display = _pct_2(raw_val)
                inner_layout.addLayout(self._make_row(labels['label_en'], labels['label_ur'], display, key))
            elif key in ('profit', 'purchase_price', 'retail_price', 'wholesale_price', 'ws_profit'):
                display = _money_2(raw_val)
                inner_layout.addLayout(self._make_row(labels['label_en'], labels['label_ur'], display, key))

        # If all rows skipped, remove the whole pricing section.
        if not any_pricing_row:
            # Remove widgets added after sep (simple approach: hide header + rows by clearing them)
            # Keeping structure safe: do nothing if removal is complex.
            pass


        if not any_shown and (self.product.get('name') or self.product.get('id') is not None):
            inner_layout.addLayout(self._make_field_row(
                {'label_en': 'Name', 'label_ur': 'نام'},
                str(self.product.get('name', '')), None, None, fm))

        inner_layout.addStretch()
        scroll.setWidget(inner)
        outer.addWidget(scroll, 1)

        # Bottom pinned action bar — icon-only with tooltips + hover
        btn_bar = QHBoxLayout()
        btn_bar.setContentsMargins(16, 10, 16, 14)
        btn_bar.setSpacing(10)

        pid = int(self.product.get('id') or 0)

        _dbtn = lambda bg, hvg, prs: (
            f'QPushButton{{font-size:1px; font-weight:bold; border:none; border-radius:5px; '
            f'min-width:38px; min-height:36px; max-width:38px; max-height:36px; '
            f'background:{bg}; color:#fff;}}'
            f'QPushButton:hover{{background:{hvg};}}'
            f'QPushButton:pressed{{background:{prs};}}')

        edit_btn = QPushButton()
        _dlg_set_icon(edit_btn, 'edit')
        edit_btn.setToolTip('Edit / تبدیل کریں')
        edit_btn.setStyleSheet(_dbtn('#f39c12', '#f1c40f', '#d68910'))
        edit_btn.clicked.connect(lambda: (self.edit_requested.emit(pid), self.close()))

        save_btn = QPushButton()
        _dlg_set_icon(save_btn, 'save')
        save_btn.setToolTip('Save / محفوظ کریں')
        save_btn.setStyleSheet(_dbtn('#27ae60', '#2ecc71', '#1e8449'))
        save_btn.clicked.connect(lambda: self.save_requested.emit(pid))

        del_btn = QPushButton()
        _dlg_set_icon(del_btn, 'delete')
        del_btn.setToolTip('Delete / حذف کریں')
        del_btn.setStyleSheet(_dbtn('#e74c3c', '#ec7063', '#c0392b'))
        del_btn.clicked.connect(lambda: (self.delete_requested.emit(pid), self.close()))

        print_btn = QPushButton()
        _dlg_set_icon(print_btn, 'print')
        print_btn.setToolTip('Print Label / لیبل پرنٹ')
        print_btn.setStyleSheet(_dbtn('#2980b9', '#5dade2', '#1f618d'))
        print_btn.clicked.connect(lambda: self.print_requested.emit(pid))

        close_btn = QPushButton()
        _dlg_set_icon(close_btn, 'cancel')
        close_btn.setToolTip('Close / بند کریں')
        close_btn.setStyleSheet(_dbtn('#95a5a6', '#bdc3c7', '#7f8c8d'))
        close_btn.clicked.connect(self.close)

        btn_bar.addStretch(1)
        for b in (edit_btn, save_btn, del_btn, print_btn, close_btn):
            btn_bar.addWidget(b)

        container = QWidget()
        container.setLayout(btn_bar)
        container.setStyleSheet(
            'background:#eef2f7; border-top:2px solid #bdc3c7;')
        outer.addWidget(container)


    def _make_row(self, en, ur, value, key=None):
        """Create a simple row showing a label (EN/UR) and a value."""
        row = QHBoxLayout()
        lbl = QLabel(self._bilingual_label({'label_en': en, 'label_ur': ur}))
        lbl.setStyleSheet('color:#555; font-size:10px;')
        lbl.setMinimumWidth(160)
        val = QLabel(str(value))
        val.setStyleSheet('font-weight:600; font-size:12px;')
        val.setWordWrap(True)
        row.addWidget(lbl, 0)
        row.addWidget(val, 1)
        return row

    def _make_field_row(self, defn, display, key, product, fm,
                        text_color=None):
        """Create a row for a single product field. Allows custom color overrides."""
        row = QHBoxLayout()
        bilingual = self._bilingual_label(defn)
        lbl = QLabel(bilingual)
        lbl.setStyleSheet('color:#555; font-size:10px;')
        lbl.setMinimumWidth(160)
        val = QLabel(display)
        val.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        val.setWordWrap(True)

        style = 'font-weight:600; font-size:12px;'
        if text_color:
            style += f' color:{text_color};'
        elif key == 'stock_quantity' and product is not None:
            stock = product.get('stock_quantity', 0) or 0
            low = product.get('low_stock') or product.get('low_stock_alert', 5) or 5
            fg, bg = fm.get_stock_color(stock, low)
            style = f'font-weight:600; font-size:12px; color:{fg.name()};'
            if bg:
                style += f' background-color:{bg.name()}; border-radius:3px; padding:2px;'
        elif key == 'expiry_date' and product is not None:
            status = fm.check_expiry_status(str(product.get('expiry_date', '')),
                                            product.get('expiry_alert_days', 30))
            fg, bg = fm.get_expiry_colors(status)
            if fg and bg:
                style = f'font-weight:600; font-size:12px; color:{fg.name()}; background-color:{bg.name()}; border-radius:3px; padding:2px;'
        elif key in ('profit', 'profit_percentage') and product is not None:
            purchase = product.get('purchase_price', 0) or 0
            retail = product.get('retail_price') or product.get('sale_price', 0) or 0
            tax_pct = product.get('tax_percentage', 0) or 0
            tax = fm.calculate_tax_amount(purchase, tax_pct)
            cost = fm.calculate_cost_price(purchase, tax)
            profit = fm.calculate_profit(retail, cost)
            color = fm.get_profit_color(profit).name()
            style = f'font-weight:600; font-size:12px; color:{color};'

        val.setStyleSheet(style)
        row.addWidget(lbl, 0)
        row.addWidget(val, 1)
        return row


# ═══════════════════════════════════════════════════════════════
#  IMAGE GRID VIEW
# ═══════════════════════════════════════════════════════════════
class ExpiryNotificationDialog(QDialog):
    def __init__(self, expired_products, expiring_soon_products, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Expiry Alerts')
        self.setMinimumSize(600, 400)
        lay = QVBoxLayout(self)

        # Expired section
        expired_grp = QGroupBox(f'Expired Products ({len(expired_products)})')
        expired_grp.setStyleSheet('QGroupBox{color:#e74c3c; font-weight:bold;}')
        egl = QVBoxLayout(expired_grp)
        if expired_products:
            expired_table = QTableWidget(len(expired_products), 4)
            expired_table.setHorizontalHeaderLabels(['ID', 'Name', 'Expiry Date', 'Days Overdue'])
            expired_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
            for row, p in enumerate(expired_products):
                expired_table.setItem(row, 0, QTableWidgetItem(str(p.get('id', ''))))
                expired_table.setItem(row, 1, QTableWidgetItem(p.get('name', '')))
                expired_table.setItem(row, 2, QTableWidgetItem(str(p.get('expiry_date', ''))))
                expired_table.setItem(row, 3, QTableWidgetItem(str(p.get('days_overdue', ''))))
                # Red row
                for col in range(4):
                    item = expired_table.item(row, col)
                    if item:
                        item.setBackground(QColor('#ffeaea'))
                        item.setForeground(QColor('#e74c3c'))
            egl.addWidget(expired_table)
        else:
            egl.addWidget(QLabel('No expired products.'))
        lay.addWidget(expired_grp)

        # Expiring soon section
        soon_grp = QGroupBox(f'Expiring Soon ({len(expiring_soon_products)})')
        soon_grp.setStyleSheet('QGroupBox{color:#f39c12; font-weight:bold;}')
        sgl = QVBoxLayout(soon_grp)
        if expiring_soon_products:
            soon_table = QTableWidget(len(expiring_soon_products), 4)
            soon_table.setHorizontalHeaderLabels(['ID', 'Name', 'Expiry Date', 'Days Left'])
            soon_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
            for row, p in enumerate(expiring_soon_products):
                soon_table.setItem(row, 0, QTableWidgetItem(str(p.get('id', ''))))
                soon_table.setItem(row, 1, QTableWidgetItem(p.get('name', '')))
                soon_table.setItem(row, 2, QTableWidgetItem(str(p.get('expiry_date', ''))))
                soon_table.setItem(row, 3, QTableWidgetItem(str(p.get('days_left', ''))))
                for col in range(4):
                    item = soon_table.item(row, col)
                    if item:
                        item.setBackground(QColor('#fff8e1'))
            sgl.addWidget(soon_table)
        else:
            sgl.addWidget(QLabel('No products expiring soon.'))
        lay.addWidget(soon_grp)

        close_btn = QPushButton('Close')
        close_btn.setMinimumHeight(34)
        close_btn.setStyleSheet('background:#2980b9;color:white;font-weight:bold;border-radius:4px;')
        close_btn.clicked.connect(self.accept)
        lay.addWidget(close_btn)



# ═══════════════════════════════════════════════════════════════
#  TABLE PRINT DIALOG
# ═══════════════════════════════════════════════════════════════
class TablePrintDialog(QDialog):
    """Print/save selected products as a formatted table with column selection."""

    def __init__(self, products, parent=None):
        super().__init__(parent)
        self.products = products
        self._parent = parent
        t = parent._t if parent else (lambda en, ur: en)
        self.setWindowTitle(t('Selected Products Table', 'منتخب کردہ پروڈکٹس کی میز'))
        self.resize(780, 520)
        self.setMinimumSize(600, 400)

        lay = QVBoxLayout(self)
        lay.setSpacing(6)

        # Header with toggle for column panel
        hdr_row = QHBoxLayout()
        hdr = QLabel(t(f'{len(products)} product(s) selected', f'{len(products)} پروڈکٹ(س) منتخب'))
        hdr.setStyleSheet('font-weight:bold;font-size:12px;')
        hdr_row.addWidget(hdr)
        hdr_row.addStretch()
        self._toggle_cb_btn = QPushButton(t('Columns', 'کالم'))
        self._toggle_cb_btn.setFixedSize(70, 24)
        self._toggle_cb_btn.setStyleSheet('font-size:9px;background:#ecf0f1;border:1px solid #bdc3c7;border-radius:3px;')
        self._toggle_cb_btn.setCheckable(True)
        self._toggle_cb_btn.toggled.connect(self._toggle_column_panel)
        hdr_row.addWidget(self._toggle_cb_btn)
        lay.addLayout(hdr_row)

        # Column checkboxes panel (collapsed by default)
        self._cb_group = QGroupBox(t('Select columns', 'کالم منتخب کریں'))
        self._cb_group.setStyleSheet('font-size:10px;')
        self._cb_group.setVisible(False)
        cb_lay = QHBoxLayout(self._cb_group)
        self._col_checkboxes = []
        self._col_keys = self._get_column_keys()
        wrap = QWidget()
        wrap_lay = QVBoxLayout(wrap)
        wrap_lay.setContentsMargins(0, 0, 0, 0)
        wrap_lay.setSpacing(2)
        row_w = None
        for idx, (key, lbl) in enumerate(self._col_keys):
            if idx % 6 == 0:
                row_w = QHBoxLayout()
                row_w.setSpacing(8)
                wrap_lay.addLayout(row_w)
            cb = QCheckBox(lbl)
            # Auto-check only if this key has data in any selected product
            has_data = any(str(p.get(key, '')).strip() for p in self.products)
            cb.setChecked(has_data)
            cb.toggled.connect(lambda: self._rebuild_table())
            self._col_checkboxes.append(cb)
            row_w.addWidget(cb)
        cb_lay.addWidget(wrap)
        cb_lay.addStretch()
        lay.addWidget(self._cb_group)

        # Table
        self.table = QTableWidget()
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.verticalHeader().setDefaultSectionSize(28)
        self.table.setStyleSheet(
            'QTableWidget{gridline-color:#ddd;font-size:10px;}'
            'QHeaderView::section{background:#2c3e50;color:#fff;font-weight:bold;padding:4px 6px;}')
        self._rebuild_table()

        lay.addWidget(self.table, 1)

        # Buttons
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        save_btn = QPushButton(t('Save as CSV', 'CSV کے طور پر محفوظ کریں'))
        save_btn.setMinimumHeight(32)
        save_btn.setStyleSheet('background:#27ae60;color:#fff;font-weight:bold;border-radius:4px;padding:4px 16px;')
        save_btn.clicked.connect(self._save_csv)
        btn_row.addWidget(save_btn)
        print_btn = QPushButton(t('Print', 'پرنٹ'))
        print_btn.setMinimumHeight(32)
        print_btn.setStyleSheet('background:#2980b9;color:#fff;font-weight:bold;border-radius:4px;padding:4px 16px;')
        print_btn.clicked.connect(self._print_table)
        btn_row.addWidget(print_btn)
        close_btn = QPushButton(t('Close', 'بند کریں'))
        close_btn.setMinimumHeight(32)
        close_btn.setStyleSheet('background:#95a5a6;color:#fff;border-radius:4px;padding:4px 16px;')
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(close_btn)
        lay.addLayout(btn_row)

    def _toggle_column_panel(self, visible):
        self._cb_group.setVisible(visible)

    def _get_column_keys(self):
        """Collect all meaningful column keys from product data + dynamic form fields."""
        seen = set()
        cols = []
        std = [
            ('id', 'ID'), ('name', 'Name'), ('code', 'Serial'), ('barcode', 'Barcode'),
            ('category', 'Category'), ('brand', 'Brand'),
            ('stock_quantity', 'Stock'), ('purchase_price', 'Purchase'),
            ('retail_price', 'Retail'), ('wholesale_price', 'Wholesale'),
            ('supplier_name', 'Supplier'), ('supplier_phone', 'Supplier Phone'),
            ('supplier_address', 'Supplier Address'), ('supplier_email', 'Supplier Email'),
            ('supplier_city', 'City'), ('location', 'Location'),
            ('batch_number', 'Batch'), ('expiry_date', 'Expiry'),
            ('warranty_period', 'Warranty'), ('unit', 'Unit'),
            ('tax_percentage', 'Tax %'), ('discount_percentage', 'Discount %'),
            ('cost_price', 'Cost Price'), ('profit', 'Profit'),
            ('profit_percentage', 'Profit %'), ('wholesale_profit', 'WS Profit'),
            ('final_sale_price', 'Final Price'), ('low_stock_alert', 'Low Stock Alert'),
        ]
        for key, lbl in std:
            if key not in seen:
                seen.add(key)
                cols.append((key, lbl))
        for p in self.products:
            for k, v in p.items():
                if k not in seen and not k.startswith('_') and isinstance(v, (str, int, float)):
                    seen.add(k)
                    cols.append((k, k.replace('_', ' ').title()))
        return cols

    def _rebuild_table(self):
        active_cols = [(key, lbl) for (key, lbl), cb in zip(self._col_keys, self._col_checkboxes) if cb.isChecked()]
        self.table.setColumnCount(len(active_cols))
        self.table.setHorizontalHeaderLabels([lbl for _, lbl in active_cols])
        self.table.setRowCount(len(self.products))
        for r, p in enumerate(self.products):
            for c, (key, _) in enumerate(active_cols):
                val = str(p.get(key, ''))
                it = QTableWidgetItem(val)
                it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(r, c, it)
        hdr = self.table.horizontalHeader()
        hdr.setStretchLastSection(True)
        if active_cols:
            for i in range(len(active_cols) - 1):
                hdr.setSectionResizeMode(i, QHeaderView.ResizeMode.ResizeToContents)

    def _save_csv(self):
        path, _ = QFileDialog.getSaveFileName(self, 'Save CSV', '', 'CSV Files (*.csv)')
        if not path:
            return
        try:
            with open(path, 'w', newline='', encoding='utf-8-sig') as f:
                wr = csv.writer(f)
                wr.writerow([self.table.horizontalHeaderItem(c).text() for c in range(self.table.columnCount())])
                for r in range(self.table.rowCount()):
                    wr.writerow([self.table.item(r, c).text() if self.table.item(r, c) else '' for c in range(self.table.columnCount())])
            QMessageBox.information(self, 'Success', f'Saved to {path}')
        except Exception as e:
            QMessageBox.warning(self, 'Error', str(e))

    def _print_table(self):
        try:
            printer = QPrinter()
            dlg = QPrintDialog(printer, self)
            if dlg.exec() != QDialog.DialogCode.Accepted:
                return
            from PySide6.QtGui import QTextDocument
            html = ['<html><body><table border="1" cellpadding="4" style="border-collapse:collapse;font-size:10px;">']
            html.append('<tr style="background:#2c3e50;color:#fff;">')
            for c in range(self.table.columnCount()):
                h = self.table.horizontalHeaderItem(c)
                html.append(f'<th>{h.text() if h else ""}</th>')
            html.append('</tr>')
            for r in range(self.table.rowCount()):
                html.append('<tr>')
                for c in range(self.table.columnCount()):
                    it = self.table.item(r, c)
                    html.append(f'<td>{it.text() if it else ""}</td>')
                html.append('</tr>')
            html.append('</table></body></html>')
            doc = QTextDocument()
            doc.setHtml(''.join(html))
            doc.print_(printer)
        except Exception as e:
            QMessageBox.warning(self, 'Print Error', str(e))


# ═══════════════════════════════════════════════════════════════
#  MAIN STOCK VIEW  -  Enterprise Grade Dynamic Inventory System
# ═══════════════════════════════════════════════════════════════
