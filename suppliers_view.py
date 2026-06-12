# views/suppliers_view.py  -  Suppliers Management (Full UI)
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QGroupBox,
    QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QTextEdit, QSplitter, QFrame, QMessageBox,
    QFileDialog, QAbstractItemView, QScrollArea, QSizePolicy,
    QCompleter, QDialog, QStackedWidget
)
from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QFont, QColor, QPixmap, QIcon, QKeySequence, QShortcut
import os


def _ico(name):
    base = os.path.dirname(os.path.abspath(__file__))
    stem, _ = os.path.splitext(name)
    candidates = [stem + '.svg', stem + '.png', name]
    for cand in candidates:
        b2 = os.path.dirname(base)
        for p in [
            os.path.join(b2, 'Assist', 'icon', cand),
            os.path.join(base, 'assets', 'icons', cand),
            os.path.join(b2, 'assets', 'icons', cand),
            os.path.join(os.getcwd(), 'assets', 'icons', cand),
        ]:
            if os.path.isfile(p):
                return QIcon(p)
    return QIcon()


def _load_pix(path, w, h):
    if not path:
        return None
    path = path.strip()
    for c in [path, os.path.join(os.getcwd(), path)]:
        if os.path.isfile(c):
            pix = QPixmap(c)
            if not pix.isNull():
                return pix.scaled(w, h,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation)
    return None


class SupplierDetailPanel(QDialog):
    def __init__(self, sup: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f'Supplier: {sup.get("name","")}')
        self.setMinimumSize(400, 480)
        self.setModal(False)
        lay = QVBoxLayout(self)
        lay.setSpacing(0)
        img_lbl = QLabel()
        img_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        img_lbl.setFixedHeight(140)
        pix = _load_pix(sup.get('image_path',''), 380, 136)
        if pix:
            img_lbl.setPixmap(pix)
            img_lbl.setStyleSheet('background:#f0f0f0;border-bottom:1px solid #ddd;')
        else:
            img_lbl.setText('No Image')
            img_lbl.setStyleSheet('color:#aaa;background:#f5f5f5;font-size:14px;border-bottom:1px solid #ddd;')
        lay.addWidget(img_lbl)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        inner = QWidget()
        fl = QGridLayout(inner)
        fl.setSpacing(6)
        fl.setContentsMargins(12, 10, 12, 10)
        fields = [
            ('🏭 Name',    sup.get('name','')),
            ('📞 Phone',   sup.get('phone','')),
            ('👤 Contact', sup.get('contact_person','')),
            ('📧 Email',   sup.get('email','')),
            ('🏠 Address', sup.get('address','')),
            ('🔢 Tax No', sup.get('tax_no','')),
            ('🏦 Bank',    sup.get('bank_account','')),
            ('💰 Balance', f"Rs. {float(sup.get('balance') or 0):,.2f}"),
            ('📝 Notes',   sup.get('notes','')),
            ('📅 Added',   str(sup.get('created_at',''))),
        ]
        for r, (lbl, val) in enumerate(fields):
            l = QLabel(lbl)
            l.setStyleSheet('color:#666;font-size:10px;')
            v = QLabel(str(val) or '-')
            v.setStyleSheet('font-weight:600;font-size:11px;')
            v.setWordWrap(True)
            fl.addWidget(l, r, 0)
            fl.addWidget(v, r, 1)
        scroll.setWidget(inner)
        lay.addWidget(scroll, 1)
        cb = QPushButton('Close')
        cb.setMinimumHeight(32)
        cb.setStyleSheet('background:#e74c3c;color:white;border:none;border-radius:4px;font-weight:bold;')
        cb.clicked.connect(self.close)
        lay.addWidget(cb)


class SupplierImageGrid(QScrollArea):
    supplier_activated = Signal(dict)
    CARD_W = 160
    CARD_H = 200

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self._suppliers = []
        self._container = QWidget()
        self._grid = QGridLayout(self._container)
        self._grid.setSpacing(8)
        self._grid.setContentsMargins(8, 8, 8, 8)
        self.setWidget(self._container)

    def set_suppliers(self, suppliers):
        self._suppliers = suppliers
        self._rebuild()

    def _rebuild(self):
        while self._grid.count():
            item = self._grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        cols = max(1, self.viewport().width() // (self.CARD_W + 10))
        for idx, sup in enumerate(self._suppliers):
            self._grid.addWidget(self._make_card(sup), idx // cols, idx % cols)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._rebuild()

    def _make_card(self, sup):
        card = QFrame()
        card.setFixedSize(self.CARD_W, self.CARD_H)
        card.setStyleSheet(
            'QFrame{background:white;border:1px solid #e0e0e0;border-radius:8px;}'
            'QFrame:hover{border:1px solid #3498db;background:#f0f8ff;}')
        card.setCursor(Qt.CursorShape.PointingHandCursor)
        lay = QVBoxLayout(card)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(4)
        img_lbl = QLabel()
        img_lbl.setFixedHeight(100)
        img_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pix = _load_pix(sup.get('image_path',''), self.CARD_W-16, 96)
        if pix:
            img_lbl.setPixmap(pix)
            img_lbl.setStyleSheet('background:#f5f5f5;border-radius:6px;')
        else:
            img_lbl.setText('🏭')
            img_lbl.setStyleSheet('font-size:28px;background:#f5f5f5;border-radius:6px;')
        lay.addWidget(img_lbl)
        n = QLabel(sup.get('name','')[:22])
        n.setAlignment(Qt.AlignmentFlag.AlignCenter)
        n.setStyleSheet('font-weight:bold;font-size:10px;')
        n.setWordWrap(True)
        lay.addWidget(n)
        p = QLabel(sup.get('phone','') or '-')
        p.setAlignment(Qt.AlignmentFlag.AlignCenter)
        p.setStyleSheet('color:#2980b9;font-size:9px;')
        lay.addWidget(p)
        bal = float(sup.get('balance') or 0)
        b = QLabel(f'Rs. {bal:,.0f}')
        b.setAlignment(Qt.AlignmentFlag.AlignCenter)
        b.setStyleSheet(f'color:{"#e74c3c" if bal>0 else "#27ae60"};font-size:9px;font-weight:bold;')
        lay.addWidget(b)
        lay.addStretch()
        card.mouseDoubleClickEvent = lambda e, s=sup: self.supplier_activated.emit(s)
        return card


class SuppliersView(QWidget):
    supplier_saved    = Signal(dict)
    supplier_updated  = Signal(dict)
    supplier_deleted  = Signal(int)
    refresh_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_id    = None
        self.all_suppliers = []
        self._setup_ui()
        self._setup_shortcuts()

    # ================================================================ UI
    def _setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(6, 6, 6, 6)
        root.setSpacing(4)

        # Title bar
        top = QHBoxLayout()
        title = QLabel('🏭 Suppliers / سپلائرز')
        title.setFont(QFont('Segoe UI', 13, QFont.Weight.Bold))
        sc_btn = QPushButton('⌨️ Shortcuts')
        sc_btn.setFixedWidth(100)
        sc_btn.setStyleSheet('background:#8e44ad;color:white;border-radius:3px;font-size:10px;')
        sc_btn.clicked.connect(self._show_shortcuts)
        top.addWidget(title)
        top.addStretch()
        top.addWidget(sc_btn)
        root.addLayout(top)

        # Splitter  left=form  right=table
        self._splitter = QSplitter(Qt.Orientation.Horizontal)
        self._splitter.setHandleWidth(5)
        self._splitter.addWidget(self._build_form())
        self._splitter.addWidget(self._build_list())
        self._splitter.setSizes([230, 700])
        root.addWidget(self._splitter, 1)

        # Bottom action row
        bot = QHBoxLayout()
        bot.setSpacing(4)
        for icon_name, tooltip, attr, color in [
            ('refresh.svg', 'Refresh Data / ریفریش [F5]', 'refresh_btn', '#27ae60'),
            ('import.svg', 'Import Data / درآمد [Ctrl+I]', 'import_btn',  '#2980b9'),
            ('export.svg', 'Export Data / برآمد [Ctrl+E]', 'export_btn',  '#8e44ad'),
        ]:
            b = QPushButton()
            b.setIcon(_ico(icon_name))
            b.setIconSize(QSize(18, 18))
            b.setToolTip(tooltip)
            b.setMinimumHeight(28)
            b.setFixedWidth(36)
            b.setStyleSheet(f'background:{color};color:white;border-radius:3px;')
            setattr(self, attr, b)
            bot.addWidget(b)
        bot.addStretch()
        root.addLayout(bot)

    # ================================================================ FORM
    def _build_form(self) -> QWidget:
        panel = QWidget()
        panel.setMaximumWidth(260)
        outer = QVBoxLayout(panel)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        fw = QWidget()
        fl = QGridLayout(fw)
        fl.setVerticalSpacing(3)
        fl.setHorizontalSpacing(4)

        def _lbl(txt):
            l = QLabel(txt)
            l.setStyleSheet('font-size:9px;font-weight:bold;color:#222;')
            return l

        def _le(ph=''):
            w = QLineEdit()
            w.setPlaceholderText(ph)
            w.setMinimumHeight(22)
            w.setMaximumHeight(22)
            w.setStyleSheet('font-size:9px;padding:1px 3px;')
            return w

        rows = [
            ('🏭 Name\nنام *',           'name_edit',    _le('required')),
            ('📞 Phone\nفون',            'phone_edit',   _le('optional')),
            ('👤 Contact\nرابطہ',        'contact_edit', _le('optional')),
            ('📧 Email\nای میل',         'email_edit',   _le('optional')),
            ('🏠 Address\nپتہ',          'address_edit', _le('optional')),
            ('🏙️ City\nشہر',           'city_edit',    _le('optional')),
            ('🔢 Tax No\nٹیکس نمبر',    'tax_edit',     _le('optional')),
            ('🏦 Bank\nبینک',            'bank_edit',    _le('optional')),
            ('💰 Balance\nبقایا',        'balance_edit', _le('0.00')),
        ]
        for i, (lbl, attr, widget) in enumerate(rows):
            fl.addWidget(_lbl(lbl), i, 0)
            setattr(self, attr, widget)
            fl.addWidget(widget, i, 1, 1, 2)

        # Arrow key navigation between fields
        self._nav_fields = [r[1] for r in rows]  # attr names
        for attr in self._nav_fields:
            getattr(self, attr).installEventFilter(self)

        r = len(rows)
        fl.addWidget(_lbl('📝 Notes\nنوٹس'), r, 0)
        self.notes_edit = QTextEdit()
        self.notes_edit.setMaximumHeight(44)
        self.notes_edit.setStyleSheet('font-size:9px;')
        fl.addWidget(self.notes_edit, r, 1, 1, 2)

        # Image row
        fl.addWidget(_lbl('🖼️ Image\nتصویر'), r+1, 0)
        img_row = QHBoxLayout()
        self.image_path = QLineEdit()
        self.image_path.setReadOnly(True)
        self.image_path.setMinimumHeight(22)
        self.image_path.setMaximumHeight(22)
        self.image_path.setStyleSheet('font-size:8px;')
        self._upload_img_btn = QPushButton()
        self._upload_img_btn.setFixedSize(26, 22)
        self._upload_img_btn.setIcon(_ico('upload.ico'))
        self._upload_img_btn.setIconSize(QSize(16, 16))
        self._upload_img_btn.setToolTip('Upload image / تصویر اپلوڈ')
        self._upload_img_btn.setStyleSheet('QPushButton{background:transparent;border:none;}QPushButton:hover{background:#e8f5e9;border-radius:3px;}')
        self._upload_img_btn.clicked.connect(self._upload_image)
        self._clear_img_btn = QPushButton()
        self._clear_img_btn.setFixedSize(26, 22)
        self._clear_img_btn.setIcon(_ico('delete.ico'))
        self._clear_img_btn.setIconSize(QSize(14, 14))
        self._clear_img_btn.setToolTip('Remove image / تصویر ہٹائیں')
        self._clear_img_btn.setStyleSheet('QPushButton{background:transparent;border:none;}QPushButton:hover{background:#fdecea;border-radius:3px;}')
        self._clear_img_btn.clicked.connect(lambda: self.image_path.clear())
        img_row.addWidget(self.image_path)
        img_row.addWidget(self._upload_img_btn)
        img_row.addWidget(self._clear_img_btn)
        fl.addLayout(img_row, r+1, 1, 1, 2)

        # Save / Update / Cancel
        btn_row = QHBoxLayout()
        btn_row.setSpacing(3)
        self.save_btn = QPushButton()
        self.save_btn.setIcon(_ico('save.ico'))
        self.save_btn.setIconSize(QSize(20, 20))
        self.save_btn.setFixedSize(36, 32)
        self.save_btn.setToolTip('Save / سیو  [Enter]')
        self.save_btn.setStyleSheet('QPushButton{background:transparent;border:none;}QPushButton:hover{background:#e8f5e9;border-radius:4px;}')

        self.edit_btn = QPushButton()
        self.edit_btn.setIcon(_ico('edit.ico'))
        self.edit_btn.setIconSize(QSize(20, 20))
        self.edit_btn.setFixedSize(36, 32)
        self.edit_btn.setToolTip('Update / اپڈیٹ  [Alt+E]')
        self.edit_btn.setStyleSheet('QPushButton{background:transparent;border:none;}QPushButton:hover{background:#e3f2fd;border-radius:4px;}')

        self.cancel_btn = QPushButton()
        self.cancel_btn.setIcon(_ico('cancel.ico'))
        self.cancel_btn.setIconSize(QSize(20, 20))
        self.cancel_btn.setFixedSize(36, 32)
        self.cancel_btn.setToolTip('Cancel / رد  [Esc]')
        self.cancel_btn.setStyleSheet('QPushButton{background:transparent;border:none;}QPushButton:hover{background:#fdecea;border-radius:4px;}')
        self.cancel_btn.clicked.connect(self.clear_form)

        for b in (self.save_btn, self.edit_btn, self.cancel_btn):
            btn_row.addWidget(b)
        btn_row.addStretch()
        fl.addLayout(btn_row, r+2, 0, 1, 3)

        scroll.setWidget(fw)
        outer.addWidget(scroll)
        return panel

    # ================================================================ LIST
    def _build_list(self) -> QWidget:
        panel = QWidget()
        lay   = QVBoxLayout(panel)
        lay.setSpacing(4)

        # Search row
        srch = QHBoxLayout()
        srch.addWidget(QLabel('🔍 تلاش:'))
        self.search_name  = QLineEdit()
        self.search_name.setPlaceholderText('🏭 Name / نام...')
        self.search_name.setMinimumHeight(26)
        self.search_name.setMaximumWidth(160)
        self.search_phone = QLineEdit()
        self.search_phone.setPlaceholderText('📞 Phone / فون...')
        self.search_phone.setMinimumHeight(26)
        self.search_phone.setMaximumWidth(130)
        self.search_tax = QLineEdit()
        self.search_tax.setPlaceholderText('🔢 Tax No...')
        self.search_tax.setMinimumHeight(26)
        self.search_tax.setMaximumWidth(110)
        clr = QPushButton()
        clr.setIcon(_ico('cancel.svg'))
        clr.setIconSize(QSize(16, 16))
        clr.setToolTip('Clear Search / تلاش صاف کریں')
        clr.setFixedHeight(26)
        clr.setFixedWidth(32)
        clr.setStyleSheet('background:#e74c3c;color:white;border-radius:3px;')
        clr.clicked.connect(self._clear_search)
        for w in (self.search_name, self.search_phone, self.search_tax):
            srch.addWidget(w)
        srch.addWidget(clr)
        srch.addStretch()
        lay.addLayout(srch)

        # View toggle
        view_row = QHBoxLayout()
        view_row.addWidget(QLabel('👁️ View:'))
        self._tbl_btn = QPushButton('📋 Table')
        self._img_btn = QPushButton('🖼️ Images')
        for b in (self._tbl_btn, self._img_btn):
            b.setCheckable(True)
            b.setFixedHeight(24)
            b.setStyleSheet(
                'QPushButton:checked{background:#2980b9;color:white;border-radius:3px;font-weight:bold;}'
                'QPushButton{border-radius:3px;}')
        self._tbl_btn.setChecked(True)
        self._tbl_btn.clicked.connect(lambda: self._set_view('table'))
        self._img_btn.clicked.connect(lambda: self._set_view('image'))
        view_row.addWidget(self._tbl_btn)
        view_row.addWidget(self._img_btn)
        view_row.addStretch()
        lay.addLayout(view_row)

        # Stacked: table | image grid
        self._stack = QStackedWidget()

        # Table
        tbl_w = QWidget()
        tbl_l = QVBoxLayout(tbl_w)
        tbl_l.setContentsMargins(0, 0, 0, 0)
        self.table = QTableWidget()
        # Table column widths - properly sized
        self.table.setColumnCount(12)
        self.table.setHorizontalHeaderLabels([
            'ID', 'Image', 'Name/نام', 'Phone/فون',
            'Contact', 'Email', 'City', 'Tax No',
            'Bank', 'Balance', 'Added/تاریخ', 'Actions'
        ])
        hdr = self.table.horizontalHeader()
        # Stretch Name column
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        # Fixed sizes for specific columns
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)  # ID
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)             # Image
        self.table.setColumnWidth(1, 56)  # image thumbnail
        hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)             # Phone
        self.table.setColumnWidth(3, 110)
        hdr.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)  # Contact
        hdr.setSectionResizeMode(5, QHeaderView.ResizeMode.Fixed)             # Email
        self.table.setColumnWidth(5, 160)
        hdr.setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)  # City
        hdr.setSectionResizeMode(7, QHeaderView.ResizeMode.ResizeToContents)  # Tax
        hdr.setSectionResizeMode(8, QHeaderView.ResizeMode.ResizeToContents)  # Bank
        hdr.setSectionResizeMode(9, QHeaderView.ResizeMode.Fixed)             # Balance
        self.table.setColumnWidth(9, 90)
        hdr.setSectionResizeMode(10, QHeaderView.ResizeMode.Fixed)            # Date
        self.table.setColumnWidth(10, 85)
        hdr.setSectionResizeMode(11, QHeaderView.ResizeMode.Fixed)            # Actions
        self.table.setColumnWidth(11, 70)
        self.table.setStyleSheet(
            'QTableWidget{gridline-color:#ddd;font-size:10px;}'
            'QTableWidget::item{padding:2px 4px;}'
            'QHeaderView::section{background:#2c3e50;color:#fff;font-weight:bold;'
            'padding:4px;border-bottom:2px solid #1a252f;border-right:1px solid #3d5166;}'
            'QHeaderView::section:hover{background:#34495e;}')
        self.table.verticalHeader().setStyleSheet(
            'QHeaderView::section{background:#ecf0f1;color:#2c3e50;font-weight:bold;'
            'border-bottom:1px solid #bdc3c7;border-right:2px solid #bdc3c7;padding:2px 4px;}')
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.verticalHeader().setDefaultSectionSize(48)
        self.table.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.table.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.table.cellDoubleClicked.connect(self._on_table_dbl)
        tbl_l.addWidget(self.table)
        self._stack.addWidget(tbl_w)

        # Image grid
        self._img_grid = SupplierImageGrid()
        self._img_grid.supplier_activated.connect(self._show_detail)
        self._stack.addWidget(self._img_grid)

        lay.addWidget(self._stack, 1)
        return panel

    def _set_view(self, mode):
        if mode == 'table':
            self._tbl_btn.setChecked(True)
            self._img_btn.setChecked(False)
            self._stack.setCurrentIndex(0)
        else:
            self._tbl_btn.setChecked(False)
            self._img_btn.setChecked(True)
            self._stack.setCurrentIndex(1)
            self._img_grid.set_suppliers(self.all_suppliers)

    def _on_table_dbl(self, row, col):
        item = self.table.item(row, 0)
        if item:
            sid = int(item.text())
            sup = next((s for s in self.all_suppliers if s.get('id') == sid), None)
            if sup:
                self._show_detail(sup)

    def _show_detail(self, supplier):
        SupplierDetailPanel(supplier, self).show()

    # ================================================================ SHORTCUTS
    def _setup_shortcuts(self):
        QShortcut(QKeySequence('F5'),     self).activated.connect(lambda: self.refresh_btn.click())
        QShortcut(QKeySequence('Ctrl+I'), self).activated.connect(lambda: self.import_btn.click())
        QShortcut(QKeySequence('Ctrl+E'), self).activated.connect(lambda: self.export_btn.click())
        QShortcut(QKeySequence('Return'), self).activated.connect(self._on_enter)
        QShortcut(QKeySequence('Alt+E'),  self).activated.connect(lambda: self.edit_btn.click())
        QShortcut(QKeySequence('Escape'), self).activated.connect(self.clear_form)
        QShortcut(QKeySequence('Delete'), self).activated.connect(self._delete_selected)
        QShortcut(QKeySequence('N'),      self).activated.connect(
            lambda: (self.search_name.setFocus(), self.search_name.selectAll()))
        QShortcut(QKeySequence('B'),      self).activated.connect(
            lambda: (self.search_phone.setFocus(), self.search_phone.selectAll()))

    def eventFilter(self, obj, event):
        from PySide6.QtCore import QEvent
        if event.type() == QEvent.Type.KeyPress:
            widgets = [getattr(self, a) for a in self._nav_fields]
            if obj in widgets:
                idx = widgets.index(obj)
                key = event.key()
                if key == Qt.Key.Key_Down and idx < len(widgets) - 1:
                    widgets[idx + 1].setFocus()
                    return True
                elif key == Qt.Key.Key_Up and idx > 0:
                    widgets[idx - 1].setFocus()
                    return True
        return super().eventFilter(obj, event)

    def _on_enter(self):
        if self.name_edit.text().strip():
            if self.current_id:
                self.edit_btn.click()
            else:
                self.save_btn.click()

    def _delete_selected(self):
        row = self.table.currentRow()
        if row >= 0:
            item = self.table.item(row, 0)
            if item:
                self._confirm_delete(int(item.text()))

    def _clear_search(self):
        self.search_name.clear()
        self.search_phone.clear()
        self.search_tax.clear()

    # ================================================================ IMAGE
    def _upload_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, 'Select Image', '', 'Images (*.png *.jpg *.jpeg *.bmp)')
        if path:
            import shutil
            from datetime import datetime
            try:
                d = os.path.join(os.getcwd(), 'supplier_images')
                os.makedirs(d, exist_ok=True)
                ext = os.path.splitext(path)[1].lower()
                ts  = datetime.now().strftime('%Y%m%d_%H%M%S')
                dst = os.path.join(d, f'supplier_{ts}{ext}')
                shutil.copy2(path, dst)
                self.image_path.setText(dst)
            except Exception:
                self.image_path.setText(path)

    # ================================================================ AUTOCOMPLETE
    def set_supplier_names(self, names):
        c = QCompleter(names)
        c.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        c.setFilterMode(Qt.MatchFlag.MatchContains)
        self.name_edit.setCompleter(c)
        # Auto-fill phone when name selected
        self.name_edit.completer().activated.connect(self._on_name_selected)

    def _on_name_selected(self, name):
        """When name selected from autocomplete, fill phone if available."""
        for sup in self.all_suppliers:
            if sup.get('name','').lower() == name.lower():
                if sup.get('phone'):
                    self.phone_edit.setText(sup.get('phone',''))
                return

    def set_phone_autocomplete(self, phones):
        c = QCompleter(phones)
        c.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.phone_edit.setCompleter(c)

    # ================================================================ TABLE
    def set_suppliers_table(self, suppliers):
        self.all_suppliers = suppliers
        self._render_table(suppliers)
        if self._stack.currentIndex() == 1:
            self._img_grid.set_suppliers(suppliers)

    def _render_table(self, suppliers):
        self.table.setRowCount(len(suppliers))
        for row, sup in enumerate(suppliers):
            created = str(sup.get('created_at') or sup.get('updated_at') or '')
            if 'T' in created:
                created = created.split('T')[0]
            elif ' ' in created:
                created = created.split(' ')[0]

            # Col 0: ID
            self.table.setItem(row, 0, QTableWidgetItem(str(sup.get('id',''))))

            # Col 1: Image thumbnail
            img_lbl = QLabel()
            img_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            pix = _load_pix(sup.get('image_path',''), 44, 44)
            if pix:
                img_lbl.setPixmap(pix)
            else:
                img_lbl.setText('🏭')
                img_lbl.setStyleSheet('font-size:18px;color:#bbb;')
            self.table.setCellWidget(row, 1, img_lbl)

            # Cols 2-10: text data
            text_vals = [
                sup.get('name',''),
                sup.get('phone',''),
                sup.get('contact_person',''),
                sup.get('email',''),
                sup.get('address',''),
                sup.get('tax_no',''),
                sup.get('bank_account',''),
                f"Rs. {float(sup.get('balance') or 0):,.2f}",
                created,
            ]
            for i, val in enumerate(text_vals):
                col = i + 2
                item = QTableWidgetItem(val)
                item.setTextAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
                if col == 9 and float(sup.get('balance') or 0) > 0:
                    item.setForeground(QColor('#e74c3c'))
                self.table.setItem(row, col, item)

            # Col 11: action buttons
            w  = QWidget()
            hb = QHBoxLayout(w)
            hb.setContentsMargins(2, 2, 2, 2)
            hb.setSpacing(3)
            eb = QPushButton()
            eb.setFixedSize(30, 30)
            eb.setIcon(_ico('edit.ico'))
            eb.setIconSize(QSize(20, 20))
            eb.setToolTip('Edit / ترمیم')
            eb.setStyleSheet('QPushButton{background:transparent;border:none;}QPushButton:hover{background:#dbeafe;border-radius:3px;}')
            eb.clicked.connect(lambda _, sid=sup.get('id'): self._load_for_edit(sid))
            db = QPushButton()
            db.setFixedSize(30, 30)
            db.setIcon(_ico('delete.ico'))
            db.setIconSize(QSize(20, 20))
            db.setToolTip('Delete / حذف')
            db.setStyleSheet('QPushButton{background:transparent;border:none;}QPushButton:hover{background:#fdecea;border-radius:3px;}')
            db.clicked.connect(lambda _, sid=sup.get('id'): self._confirm_delete(sid))
            hb.addWidget(eb)
            hb.addWidget(db)
            self.table.setCellWidget(row, 11, w)

    def _load_for_edit(self, supplier_id):
        for sup in self.all_suppliers:
            if sup.get('id') == supplier_id:
                self.current_id = supplier_id
                self.name_edit.setText(sup.get('name',''))
                self.phone_edit.setText(sup.get('phone',''))
                self.contact_edit.setText(sup.get('contact_person',''))
                self.email_edit.setText(sup.get('email',''))
                self.address_edit.setText(sup.get('address',''))
                self.city_edit.setText(sup.get('address',''))
                self.tax_edit.setText(sup.get('tax_no',''))
                self.bank_edit.setText(sup.get('bank_account',''))
                bal = sup.get('balance') or '0'
                self.balance_edit.setText(str(bal))
                self.notes_edit.setPlainText(sup.get('notes',''))
                img = (sup.get('image_path') or '').strip()
                self.image_path.setText(img)
                break

    def _confirm_delete(self, supplier_id):
        reply = QMessageBox.question(
            self, 'Delete / حذف',
            'Delete this supplier?\nکیا آپ اس سپلائر کو حذف کرنا چاہتے ہیں؟',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self.supplier_deleted.emit(supplier_id)

    # ================================================================ FORM DATA
    def get_form_data(self) -> dict:
        return {
            'id':             self.current_id,
            'name':           self.name_edit.text().strip(),
            'phone':          self.phone_edit.text().strip(),
            'contact_person': self.contact_edit.text().strip(),
            'email':          self.email_edit.text().strip(),
            'address':        self.address_edit.text().strip(),
            'city':           self.city_edit.text().strip(),
            'tax_no':         self.tax_edit.text().strip(),
            'bank_account':   self.bank_edit.text().strip(),
            'balance':        self.balance_edit.text().strip() or '0',
            'notes':          self.notes_edit.toPlainText().strip(),
            'image_path':     self.image_path.text().strip(),
        }

    def clear_form(self):
        for w in (self.name_edit, self.phone_edit, self.contact_edit,
                  self.email_edit, self.address_edit, self.city_edit,
                  self.tax_edit, self.bank_edit, self.balance_edit,
                  self.image_path):
            w.clear()
        self.notes_edit.clear()
        self.current_id = None

    # ================================================================ SHORTCUTS DIALOG
    def _show_shortcuts(self):
        dlg = QDialog(self)
        dlg.setWindowTitle('⌨️ Shortcuts')
        dlg.setMinimumWidth(360)
        lay = QVBoxLayout(dlg)
        items = [
            ('F5',     'Refresh / تازہ'),
            ('Ctrl+I', 'Import / درآمد'),
            ('Ctrl+E', 'Export / برآمد'),
            ('Enter',  'Save / سیو'),
            ('Alt+E',  'Update / اپڈیٹ'),
            ('Esc',    'Cancel / رد'),
            ('Delete', 'Delete selected / حذف'),
            ('N',      'Focus Name search'),
            ('B',      'Focus Phone search'),
        ]
        tbl = QTableWidget(len(items), 2)
        tbl.setHorizontalHeaderLabels(['Key', 'Action'])
        tbl.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        tbl.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        tbl.verticalHeader().setVisible(False)
        tbl.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        tbl.setAlternatingRowColors(True)
        tbl.setShowGrid(False)
        for r, (k, a) in enumerate(items):
            ki = QTableWidgetItem(k)
            ki.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            ki.setFont(QFont('Courier New', 9, QFont.Weight.Bold))
            ki.setForeground(QColor('#2980b9'))
            tbl.setItem(r, 0, ki)
            tbl.setItem(r, 1, QTableWidgetItem(a))
        tbl.setFixedHeight(len(items)*26+30)
        lay.addWidget(tbl)
        cb = QPushButton('Close [Esc]')
        cb.setStyleSheet('background:#e74c3c;color:white;border-radius:4px;')
        cb.clicked.connect(dlg.close)
        QShortcut(QKeySequence('Escape'), dlg).activated.connect(dlg.close)
        lay.addWidget(cb)
        dlg.exec()

    # ================================================================ BIND
    def bind_controller(self, controller):
        self.save_btn.clicked.connect(
            lambda: controller.add_supplier(self.get_form_data()))
        self.edit_btn.clicked.connect(
            lambda: controller.update_supplier(self.get_form_data()))
        self.supplier_deleted.connect(controller.delete_supplier)
        self.refresh_btn.clicked.connect(controller.refresh)
        self.import_btn.clicked.connect(controller.show_import_dialog)
        self.export_btn.clicked.connect(controller.show_export_dialog)
        self.search_name.textChanged.connect(
            lambda t: controller.live_search('name', t))
        self.search_phone.textChanged.connect(
            lambda t: controller.live_search('phone', t))
        self.search_tax.textChanged.connect(
            lambda t: controller.live_search('tax', t))
