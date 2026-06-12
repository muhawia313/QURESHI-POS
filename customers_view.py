# views/customers_view.py  -  Customers Management (Full UI)
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QComboBox, QDateEdit, QTextEdit, QSplitter,
    QFrame, QMessageBox, QFileDialog, QAbstractItemView,
    QScrollArea, QDialog, QStackedWidget, QCompleter,
    QCheckBox, QPushButton
)
from PySide6.QtCore import Qt, QDate, Signal, QSize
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


# ── Customer Detail Panel ────────────────────────────────────────────────
class CustomerDetailPanel(QDialog):
    def __init__(self, cust: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f'Customer: {cust.get("name","")}')
        self.setMinimumSize(420, 520)
        self.setModal(False)
        lay = QVBoxLayout(self)
        lay.setSpacing(0)

        img_lbl = QLabel()
        img_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        img_lbl.setFixedHeight(140)
        pix = _load_pix(cust.get('image_path',''), 400, 136)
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
            ('👤 Name / نام',         cust.get('name','')),
            ('📞 Phone / فون',        cust.get('phone','')),
            ('🆔 ID Card / شناخت',   cust.get('id_card','')),
            ('📧 Email',              cust.get('email','')),
            ('🏠 Address / پتہ',      cust.get('address','')),
            ('🏙️ City / شہر',        cust.get('city','')),
            ('🎂 DOB / تاریخ پیدائش',  cust.get('dob','')),
            ('⚥️ Gender / جنس',      cust.get('gender','')),
            ('🏷️ Type / قسم',         cust.get('cust_type', cust.get('type',''))),
            ('💰 Balance / بقایا',    f"Rs. {float(cust.get('current_balance') or 0):,.2f}"),
            ('📝 Notes / نوٹس',        cust.get('notes','')),
            ('📅 Added / تاریخ',      str(cust.get('created_at',''))),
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

        btn_row = QHBoxLayout()
        hist_btn = QPushButton('📜 History / تاریخ')
        hist_btn.setStyleSheet('background:#2980b9;color:white;border-radius:4px;font-weight:bold;')
        hist_btn.clicked.connect(lambda: self._show_history(cust.get('id')))
        cb = QPushButton('Close')
        cb.setStyleSheet('background:#e74c3c;color:white;border:none;border-radius:4px;font-weight:bold;')
        cb.clicked.connect(self.close)
        btn_row.addWidget(hist_btn)
        btn_row.addWidget(cb)
        lay.addLayout(btn_row)

    def _show_history(self, customer_id):
        if not customer_id:
            return
        try:
            from customer_service import CustomerService
            svc = CustomerService()
            history = svc.get_customer_history(customer_id)
            dlg = QDialog(self)
            dlg.setWindowTitle('Customer History / گاہک کی تاریخ')
            dlg.setMinimumSize(600, 400)
            lay = QVBoxLayout(dlg)
            tbl = QTableWidget(len(history), 5)
            tbl.setHorizontalHeaderLabels(['ID','Date','Total','Discount','Status'])
            tbl.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
            tbl.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
            tbl.setAlternatingRowColors(True)
            for r, h in enumerate(history):
                tbl.setItem(r, 0, QTableWidgetItem(str(h.get('id',''))))
                tbl.setItem(r, 1, QTableWidgetItem(str(h.get('created_at',''))))
                tbl.setItem(r, 2, QTableWidgetItem(f"Rs. {float(h.get('total_amount',0)):,.2f}"))
                tbl.setItem(r, 3, QTableWidgetItem(f"Rs. {float(h.get('discount',0)):,.2f}"))
                tbl.setItem(r, 4, QTableWidgetItem(str(h.get('status',''))))
            lay.addWidget(tbl)
            from PySide6.QtPrintSupport import QPrinter, QPrintDialog
            print_btn = QPushButton('🖨️ Print / پرنٹ')
            print_btn.setStyleSheet('background:#27ae60;color:white;border-radius:4px;')
            def _print():
                pr = QPrinter()
                pd = QPrintDialog(pr, dlg)
                if pd.exec():
                    from PySide6.QtGui import QPainter
                    painter = QPainter(pr)
                    tbl.render(painter)
                    painter.end()
            print_btn.clicked.connect(_print)
            close_btn = QPushButton('Close')
            close_btn.setStyleSheet('background:#e74c3c;color:white;border-radius:4px;')
            close_btn.clicked.connect(dlg.close)
            br = QHBoxLayout()
            br.addWidget(print_btn)
            br.addWidget(close_btn)
            lay.addLayout(br)
            dlg.exec()
        except Exception as e:
            QMessageBox.warning(self, 'History', f'Could not load history: {e}')


# ── Customer Image Grid ──────────────────────────────────────────────────
class CustomerImageGrid(QScrollArea):
    customer_activated = Signal(dict)
    CARD_W = 160
    CARD_H = 200

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self._customers = []
        self._container = QWidget()
        self._grid = QGridLayout(self._container)
        self._grid.setSpacing(8)
        self._grid.setContentsMargins(8, 8, 8, 8)
        self.setWidget(self._container)

    def set_customers(self, customers):
        self._customers = customers
        self._rebuild()

    def _rebuild(self):
        while self._grid.count():
            item = self._grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        cols = max(1, self.viewport().width() // (self.CARD_W + 10))
        for idx, c in enumerate(self._customers):
            self._grid.addWidget(self._make_card(c), idx // cols, idx % cols)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._rebuild()

    def _make_card(self, cust):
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
        pix = _load_pix(cust.get('image_path',''), self.CARD_W-16, 96)
        if pix:
            img_lbl.setPixmap(pix)
            img_lbl.setStyleSheet('background:#f5f5f5;border-radius:6px;')
        else:
            img_lbl.setText('👤')
            img_lbl.setStyleSheet('font-size:28px;background:#f5f5f5;border-radius:6px;')
        lay.addWidget(img_lbl)
        n = QLabel(cust.get('name','')[:22])
        n.setAlignment(Qt.AlignmentFlag.AlignCenter)
        n.setStyleSheet('font-weight:bold;font-size:10px;')
        n.setWordWrap(True)
        lay.addWidget(n)
        p = QLabel(cust.get('phone','') or '-')
        p.setAlignment(Qt.AlignmentFlag.AlignCenter)
        p.setStyleSheet('color:#2980b9;font-size:9px;')
        lay.addWidget(p)
        t = QLabel(cust.get('cust_type', cust.get('type','Regular')))
        t.setAlignment(Qt.AlignmentFlag.AlignCenter)
        t.setStyleSheet('color:#8e44ad;font-size:9px;font-weight:bold;')
        lay.addWidget(t)
        bal = float(cust.get('current_balance') or 0)
        b = QLabel(f'Rs. {bal:,.0f}')
        b.setAlignment(Qt.AlignmentFlag.AlignCenter)
        b.setStyleSheet(f'color:{"#e74c3c" if bal>0 else "#27ae60"};font-size:9px;font-weight:bold;')
        lay.addWidget(b)
        lay.addStretch()
        card.mouseDoubleClickEvent = lambda e, c=cust: self.customer_activated.emit(c)
        return card


# ── Main View ────────────────────────────────────────────────────────────
class CustomersView(QWidget):
    customer_saved    = Signal(dict)
    customer_updated  = Signal(dict)
    customer_deleted  = Signal(int)
    refresh_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_id    = None
        self.all_customers = []
        self._nav_fields   = []
        self._setup_ui()
        self._setup_shortcuts()

    # ============================================================ UI
    def _setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(6, 6, 6, 6)
        root.setSpacing(4)

        top = QHBoxLayout()
        title = QLabel('👥 Customers / گاہک')
        title.setFont(QFont('Segoe UI', 13, QFont.Weight.Bold))
        sc_btn = QPushButton('⌨️ Shortcuts')
        sc_btn.setFixedWidth(100)
        sc_btn.setStyleSheet('background:#8e44ad;color:white;border-radius:3px;font-size:10px;')
        sc_btn.clicked.connect(self._show_shortcuts)
        top.addWidget(title)
        top.addStretch()
        top.addWidget(sc_btn)
        root.addLayout(top)

        self._splitter = QSplitter(Qt.Orientation.Horizontal)
        self._splitter.setHandleWidth(5)
        self._splitter.addWidget(self._build_form())
        self._splitter.addWidget(self._build_list())
        self._splitter.setSizes([230, 700])
        root.addWidget(self._splitter, 1)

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

    # ============================================================ FORM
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
            ('👤 Name\nنام',          'name_edit',    _le('optional')),
            ('📞 Phone\nفون',          'phone_edit',   _le('optional')),
            ('🆔 ID Card\nشناخت',     'id_card_edit', _le('optional')),
            ('📧 Email\nای میل',       'email_edit',   _le('optional')),
            ('🏠 Address\nپتہ',        'address_edit', _le('optional')),
            ('🏙️ City\nشہر',          'city_edit',    _le('optional')),
            ('💰 Balance\nبقایا',      'balance_edit', _le('0.00')),
            ('💳 Credit Limit\nکریڈٹ', 'credit_edit',  _le('0.00')),
        ]
        for i, (lbl, attr, widget) in enumerate(rows):
            fl.addWidget(_lbl(lbl), i, 0)
            setattr(self, attr, widget)
            fl.addWidget(widget, i, 1, 1, 2)

        self._nav_fields = [r[1] for r in rows]
        for attr in self._nav_fields:
            getattr(self, attr).installEventFilter(self)

        r = len(rows)

        # Gender
        fl.addWidget(_lbl('⚥️ Gender\nجنس'), r, 0)
        self.gender_combo = QComboBox()
        self.gender_combo.addItems(['Not specified','Male / مرد','Female / عورت','Other'])
        self.gender_combo.setMinimumHeight(22)
        self.gender_combo.setMaximumHeight(22)
        self.gender_combo.setStyleSheet('font-size:9px;')
        fl.addWidget(self.gender_combo, r, 1, 1, 2)

        # Type
        fl.addWidget(_lbl('🏷️ Type\nقسم'), r+1, 0)
        self.type_combo = QComboBox()
        self.type_combo.addItems(['Regular','VIP','Wholesale','Retail'])
        self.type_combo.setMinimumHeight(22)
        self.type_combo.setMaximumHeight(22)
        self.type_combo.setStyleSheet('font-size:9px;')
        fl.addWidget(self.type_combo, r+1, 1, 1, 2)

        # DOB
        fl.addWidget(_lbl('🎂 DOB\nتاریخ پیدائش'), r+2, 0)
        self.dob_edit = QDateEdit()
        self.dob_edit.setCalendarPopup(True)
        self.dob_edit.setDate(QDate.currentDate().addYears(-25))
        self.dob_edit.setDisplayFormat('dd/MM/yyyy')
        self.dob_edit.setMinimumHeight(22)
        self.dob_edit.setMaximumHeight(22)
        self.dob_edit.setStyleSheet('font-size:9px;')
        fl.addWidget(self.dob_edit, r+2, 1, 1, 2)

        # Notes
        fl.addWidget(_lbl('📝 Notes\nنوٹس'), r+3, 0)
        self.notes_edit = QTextEdit()
        self.notes_edit.setMaximumHeight(44)
        self.notes_edit.setStyleSheet('font-size:9px;')
        fl.addWidget(self.notes_edit, r+3, 1, 1, 2)

        # Image
        fl.addWidget(_lbl('🖼️ Image\nتصویر'), r+4, 0)
        img_row = QHBoxLayout()
        self.image_path = QLineEdit()
        self.image_path.setReadOnly(True)
        self.image_path.setMinimumHeight(22)
        self.image_path.setMaximumHeight(22)
        self.image_path.setStyleSheet('font-size:8px;')
        self._upload_btn = QPushButton()
        self._upload_btn.setFixedSize(26, 22)
        self._upload_btn.setIcon(_ico('upload.ico'))
        self._upload_btn.setIconSize(QSize(16, 16))
        self._upload_btn.setToolTip('Upload image')
        self._upload_btn.setStyleSheet('QPushButton{background:transparent;border:none;}QPushButton:hover{background:#e8f5e9;border-radius:3px;}')
        self._upload_btn.clicked.connect(self._upload_image)
        self._clear_btn = QPushButton()
        self._clear_btn.setFixedSize(26, 22)
        self._clear_btn.setIcon(_ico('delete.ico'))
        self._clear_btn.setIconSize(QSize(14, 14))
        self._clear_btn.setToolTip('Remove image')
        self._clear_btn.setStyleSheet('QPushButton{background:transparent;border:none;}QPushButton:hover{background:#fdecea;border-radius:3px;}')
        self._clear_btn.clicked.connect(lambda: self.image_path.clear())
        img_row.addWidget(self.image_path)
        img_row.addWidget(self._upload_btn)
        img_row.addWidget(self._clear_btn)
        fl.addLayout(img_row, r+4, 1, 1, 2)

        # Buttons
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
        fl.addLayout(btn_row, r+5, 0, 1, 3)

        scroll.setWidget(fw)
        outer.addWidget(scroll)
        return panel

    # ============================================================ LIST
    def _build_list(self) -> QWidget:
        panel = QWidget()
        lay   = QVBoxLayout(panel)
        lay.setSpacing(4)

        # Search
        srch = QHBoxLayout()
        srch.addWidget(QLabel('🔍 تلاش:'))
        self.search_name  = QLineEdit()
        self.search_name.setPlaceholderText('👤 Name / نام...')
        self.search_name.setMinimumHeight(26)
        self.search_name.setMaximumWidth(160)
        self.search_phone = QLineEdit()
        self.search_phone.setPlaceholderText('📞 Phone / فون...')
        self.search_phone.setMinimumHeight(26)
        self.search_phone.setMaximumWidth(130)
        self.search_id = QLineEdit()
        self.search_id.setPlaceholderText('🆔 ID Card...')
        self.search_id.setMinimumHeight(26)
        self.search_id.setMaximumWidth(120)
        clr = QPushButton()
        clr.setIcon(_ico('cancel.svg'))
        clr.setIconSize(QSize(16, 16))
        clr.setToolTip('Clear Search / تلاش صاف کریں')
        clr.setFixedHeight(26)
        clr.setFixedWidth(32)
        clr.setStyleSheet('background:#e74c3c;color:white;border-radius:3px;')
        clr.clicked.connect(self._clear_search)
        for w in (self.search_name, self.search_phone, self.search_id):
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

        # Stack
        self._stack = QStackedWidget()

        # Table
        tbl_w = QWidget()
        tbl_l = QVBoxLayout(tbl_w)
        tbl_l.setContentsMargins(0, 0, 0, 0)
        self.table = QTableWidget()
        self.table.setColumnCount(13)
        self.table.setHorizontalHeaderLabels([
            'ID','Image','Name/نام','Phone/فون',
            'ID Card','Email','City','Gender',
            'Type','Balance','Credit','Added/تاریخ','Actions'
        ])
        hdr = self.table.horizontalHeader()
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(1, 56)
        hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(3, 110)
        hdr.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(5, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(5, 150)
        hdr.setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(7, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(8, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(9, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(9, 90)
        hdr.setSectionResizeMode(10, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(10, 80)
        hdr.setSectionResizeMode(11, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(11, 85)
        hdr.setSectionResizeMode(12, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(12, 80)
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
        self._img_grid = CustomerImageGrid()
        self._img_grid.customer_activated.connect(self._show_detail)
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
            self._img_grid.set_customers(self.all_customers)

    def _on_table_dbl(self, row, col):
        item = self.table.item(row, 0)
        if item:
            cid = int(item.text())
            c = next((x for x in self.all_customers if x.get('id') == cid), None)
            if c:
                self._show_detail(c)

    def _show_detail(self, customer):
        CustomerDetailPanel(customer, self).show()

    # ============================================================ SHORTCUTS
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
                if key == Qt.Key.Key_Down and idx < len(widgets)-1:
                    widgets[idx+1].setFocus(); return True
                elif key == Qt.Key.Key_Up and idx > 0:
                    widgets[idx-1].setFocus(); return True
        return super().eventFilter(obj, event)

    def _on_enter(self):
        if self.name_edit.text().strip() or self.phone_edit.text().strip():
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
        self.search_id.clear()

    # ============================================================ IMAGE
    def _upload_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, 'Select Image', '', 'Images (*.png *.jpg *.jpeg *.bmp)')
        if path:
            import shutil
            from datetime import datetime
            try:
                d = os.path.join(os.getcwd(), 'customer_images')
                os.makedirs(d, exist_ok=True)
                ext = os.path.splitext(path)[1].lower()
                ts  = datetime.now().strftime('%Y%m%d_%H%M%S')
                dst = os.path.join(d, f'customer_{ts}{ext}')
                shutil.copy2(path, dst)
                self.image_path.setText(dst)
            except Exception:
                self.image_path.setText(path)

    # ============================================================ AUTOCOMPLETE
    def set_customer_names(self, names):
        c = QCompleter(names)
        c.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        c.setFilterMode(Qt.MatchFlag.MatchContains)
        self.name_edit.setCompleter(c)

    def set_phone_autocomplete(self, phones):
        c = QCompleter(phones)
        c.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.phone_edit.setCompleter(c)

    # ============================================================ TABLE
    def set_customers_table(self, customers):
        self.all_customers = customers
        self._render_table(customers)
        if self._stack.currentIndex() == 1:
            self._img_grid.set_customers(customers)

    def _render_table(self, customers):
        self.table.setRowCount(len(customers))
        for row, c in enumerate(customers):
            created = str(c.get('created_at') or '')
            if 'T' in created: created = created.split('T')[0]
            elif ' ' in created: created = created.split(' ')[0]

            self.table.setItem(row, 0, QTableWidgetItem(str(c.get('id',''))))

            # Col 1: image
            img_lbl = QLabel()
            img_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            pix = _load_pix(c.get('image_path',''), 44, 44)
            if pix:
                img_lbl.setPixmap(pix)
            else:
                img_lbl.setText('👤')
                img_lbl.setStyleSheet('font-size:18px;color:#bbb;')
            self.table.setCellWidget(row, 1, img_lbl)

            text_vals = [
                c.get('name',''),
                c.get('phone',''),
                c.get('id_card',''),
                c.get('email',''),
                c.get('address',''),
                c.get('gender',''),
                c.get('cust_type', c.get('type','Regular')),
                f"Rs. {float(c.get('current_balance') or 0):,.2f}",
                f"Rs. {float(c.get('credit_limit') or 0):,.2f}",
                created,
            ]
            for i, val in enumerate(text_vals):
                col = i + 2
                item = QTableWidgetItem(val)
                item.setTextAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
                if col == 9 and float(c.get('current_balance') or 0) > 0:
                    item.setForeground(QColor('#e74c3c'))
                self.table.setItem(row, col, item)

            # Col 12: actions
            w  = QWidget()
            hb = QHBoxLayout(w)
            hb.setContentsMargins(2, 2, 2, 2)
            hb.setSpacing(2)
            # History button
            hb_btn = QPushButton()
            hb_btn.setFixedSize(26, 26)
            hb_btn.setToolTip('History / تاریخ')
            hb_btn.setText('📜')
            hb_btn.setStyleSheet('QPushButton{background:transparent;border:none;font-size:14px;}QPushButton:hover{background:#dbeafe;border-radius:3px;}')
            hb_btn.clicked.connect(lambda _, cust=c: self._show_detail(cust))
            eb = QPushButton()
            eb.setFixedSize(26, 26)
            eb.setIcon(_ico('edit.ico'))
            eb.setIconSize(QSize(18, 18))
            eb.setToolTip('Edit / ترمیم')
            eb.setStyleSheet('QPushButton{background:transparent;border:none;}QPushButton:hover{background:#dbeafe;border-radius:3px;}')
            eb.clicked.connect(lambda _, cid=c.get('id'): self._load_for_edit(cid))
            db = QPushButton()
            db.setFixedSize(26, 26)
            db.setIcon(_ico('delete.ico'))
            db.setIconSize(QSize(18, 18))
            db.setToolTip('Delete / حذف')
            db.setStyleSheet('QPushButton{background:transparent;border:none;}QPushButton:hover{background:#fdecea;border-radius:3px;}')
            db.clicked.connect(lambda _, cid=c.get('id'): self._confirm_delete(cid))
            hb.addWidget(hb_btn)
            hb.addWidget(eb)
            hb.addWidget(db)
            self.table.setCellWidget(row, 12, w)

    def _load_for_edit(self, customer_id):
        for c in self.all_customers:
            if c.get('id') == customer_id:
                self.current_id = customer_id
                self.name_edit.setText(c.get('name',''))
                self.phone_edit.setText(c.get('phone',''))
                self.id_card_edit.setText(c.get('id_card',''))
                self.email_edit.setText(c.get('email',''))
                self.address_edit.setText(c.get('address',''))
                self.city_edit.setText(c.get('address',''))
                self.balance_edit.setText(str(c.get('current_balance') or '0'))
                self.credit_edit.setText(str(c.get('credit_limit') or '0'))
                self.notes_edit.setPlainText(c.get('notes',''))
                self.image_path.setText(c.get('image_path','') or '')
                # Gender
                g = c.get('gender','')
                idx = self.gender_combo.findText(g, Qt.MatchFlag.MatchContains)
                if idx >= 0: self.gender_combo.setCurrentIndex(idx)
                # Type
                t = c.get('cust_type', c.get('type','Regular'))
                idx = self.type_combo.findText(t, Qt.MatchFlag.MatchContains)
                if idx >= 0: self.type_combo.setCurrentIndex(idx)
                # DOB
                dob = c.get('dob','')
                if dob:
                    self.dob_edit.setDate(QDate.fromString(dob, 'yyyy-MM-dd'))
                break

    def _confirm_delete(self, customer_id):
        reply = QMessageBox.question(
            self, 'Delete / حذف',
            'Delete this customer?\nکیا آپ اس گاہک کو حذف کرنا چاہتے ہیں؟',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self.customer_deleted.emit(customer_id)

    # ============================================================ FORM DATA
    def get_form_data(self) -> dict:
        return {
            'id':              self.current_id,
            'name':            self.name_edit.text().strip(),
            'phone':           self.phone_edit.text().strip(),
            'id_card':         self.id_card_edit.text().strip(),
            'email':           self.email_edit.text().strip(),
            'address':         self.address_edit.text().strip(),
            'city':            self.city_edit.text().strip(),
            'current_balance': self.balance_edit.text().strip() or '0',
            'opening_balance': self.balance_edit.text().strip() or '0',
            'credit_limit':    self.credit_edit.text().strip() or '0',
            'gender':          self.gender_combo.currentText(),
            'cust_type':       self.type_combo.currentText(),
            'type':            self.type_combo.currentText(),
            'dob':             self.dob_edit.date().toString('yyyy-MM-dd'),
            'notes':           self.notes_edit.toPlainText().strip(),
            'remarks':         self.notes_edit.toPlainText().strip(),
            'image_path':      self.image_path.text().strip(),
        }

    def clear_form(self):
        for w in (self.name_edit, self.phone_edit, self.id_card_edit,
                  self.email_edit, self.address_edit, self.city_edit,
                  self.balance_edit, self.credit_edit, self.image_path):
            w.clear()
        self.notes_edit.clear()
        self.gender_combo.setCurrentIndex(0)
        self.type_combo.setCurrentIndex(0)
        self.dob_edit.setDate(QDate.currentDate().addYears(-25))
        self.current_id = None

    # ============================================================ SHORTCUTS DIALOG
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
            ('↓/↑',    'Navigate form fields'),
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

    # ============================================================ BIND
    def bind_controller(self, controller):
        self.save_btn.clicked.connect(
            lambda: controller.add_customer(self.get_form_data()))
        self.edit_btn.clicked.connect(
            lambda: controller.update_customer(self.get_form_data()))
        self.customer_deleted.connect(controller.delete_customer)
        self.refresh_btn.clicked.connect(controller.refresh)
        self.import_btn.clicked.connect(controller.show_import_dialog)
        self.export_btn.clicked.connect(controller.show_export_dialog)
        self.search_name.textChanged.connect(
            lambda t: controller.live_search('name', t))
        self.search_phone.textChanged.connect(
            lambda t: controller.live_search('phone', t))
        self.search_id.textChanged.connect(
            lambda t: controller.live_search('id_card', t))
