# views/services_view.py  -  Service / Repair Job Management (UPDATED with Dark Mode + Shop Branding)
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QComboBox, QDateEdit, QTextEdit, QSplitter,
    QFrame, QMessageBox, QFileDialog, QAbstractItemView,
    QScrollArea, QDialog, QStackedWidget, QCompleter, QCheckBox,
    QGroupBox, QFormLayout, QDialogButtonBox, QApplication
)
from PySide6.QtCore import Qt, QDate, Signal, QSize, QSizeF, QSettings
from PySide6.QtGui import (
    QFont, QColor, QPixmap, QIcon, QKeySequence, QShortcut,
    QPainter, QPageSize, QTextDocument, QPalette
)
from PySide6.QtPrintSupport import QPrinter, QPrintDialog
import os
import json
import shutil
from datetime import datetime

# ------------------------------------------------------------
# SHOP BRANDING MANAGER (persistent via QSettings)
# ------------------------------------------------------------
class ShopBrandingManager:
    ORG = 'QureshiSoft'
    APP = 'POS_System'
    KEY = 'shop_branding'

    @classmethod
    def load(cls) -> dict:
        s = QSettings(cls.ORG, cls.APP)
        raw = s.value(cls.KEY)
        if isinstance(raw, str):
            try:
                return json.loads(raw)
            except Exception:
                pass
        if isinstance(raw, dict):
            return raw
        # legacy file
        try:
            p = 'config/shop_info.json'
            if os.path.exists(p):
                with open(p) as f:
                    return json.load(f)
        except Exception:
            pass
        return {'name': '', 'logo': '', 'address': '', 'phone': ''}

    @classmethod
    def save(cls, data: dict):
        s = QSettings(cls.ORG, cls.APP)
        s.setValue(cls.KEY, json.dumps(data))
        s.sync()
        try:
            os.makedirs('config', exist_ok=True)
            with open('config/shop_info.json', 'w') as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass

# ------------------------------------------------------------
# SHOP BRANDING DIALOG
# ------------------------------------------------------------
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
        up_btn = QPushButton('Upload Logo')
        up_btn.clicked.connect(self._upload_logo)
        clr_btn = QPushButton('Remove Logo')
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

# ------------------------------------------------------------
# helper icons (same as before)
# ------------------------------------------------------------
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
    for c in [path.strip(), os.path.join(os.getcwd(), path.strip())]:
        if os.path.isfile(c):
            pix = QPixmap(c)
            if not pix.isNull():
                return pix.scaled(w, h, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
    return None

STATUSES = ['Pending / زیر التوا', 'In Progress / جاری',
            'Ready / تیار', 'Delivered / دیا گیا', 'Cancelled / منسوخ']

# ------------------------------------------------------------
# SERVICE RECEIPT DIALOG (UPDATED with shop branding)
# ------------------------------------------------------------
class ServiceReceiptDialog(QDialog):
    PAPER_SIZES = {
        'A4  (210x297 mm)':       (QPageSize.PageSizeId.A4,     210, 297),
        'A5  (148x210 mm)':       (QPageSize.PageSizeId.A5,     148, 210),
        'A6  (105x148 mm)':       (QPageSize.PageSizeId.A6,     105, 148),
        'Letter (216x279 mm)':    (QPageSize.PageSizeId.Letter, 216, 279),
        'Thermal 58mm (58x200)':  (QPageSize.PageSizeId.Custom,  58, 200),
        'Thermal 76mm (76x200)':  (QPageSize.PageSizeId.Custom,  76, 200),
        'Thermal 80mm (80x200)':  (QPageSize.PageSizeId.Custom,  80, 200),
    }

    def __init__(self, job: dict, shop_info: dict = None, parent=None):
        super().__init__(parent)
        self.job = job
        self.shop_info = shop_info or ShopBrandingManager.load()
        self.setWindowTitle(f'Receipt / رسید  [{job.get("service_id", "")}]')
        self.setMinimumSize(580, 700)
        self.resize(640, 750)
        self._build()
        self._refresh_preview()

    def _build(self):
        root = QVBoxLayout(self)
        root.setSpacing(6)
        root.setContentsMargins(10, 10, 10, 10)

        top = QHBoxLayout()
        lbl = QLabel('📄 Paper Size / کاغذ کا سائز:')
        lbl.setStyleSheet('font-weight:bold;font-size:10px;')
        top.addWidget(lbl)
        self._size_combo = QComboBox()
        self._size_combo.addItems(list(self.PAPER_SIZES.keys()))
        self._size_combo.setCurrentText('A4  (210x297 mm)')
        self._size_combo.setMinimumWidth(210)
        self._size_combo.setMinimumHeight(26)
        self._size_combo.currentTextChanged.connect(self._refresh_preview)
        top.addWidget(self._size_combo)
        top.addStretch()
        root.addLayout(top)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.StyledPanel)
        self._preview = QLabel()
        self._preview.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self._preview.setWordWrap(True)
        self._preview.setTextFormat(Qt.TextFormat.PlainText)
        self._preview.setStyleSheet('background:white; border:none; padding:16px; font-family:"Courier New",Consolas,monospace; font-size:11px; color:#111;')
        self._preview.setMinimumHeight(340)
        scroll.setWidget(self._preview)
        root.addWidget(scroll, 1)

        sep = QFrame(); sep.setFrameShape(QFrame.Shape.HLine); sep.setStyleSheet('color:#ccc;')
        root.addWidget(sep)

        tl = QLabel('📝 Additional Terms / اضافی شرائط  (ترمیم کریں تو preview خود بخود اپڈیٹ ہو جائے گا):')
        tl.setStyleSheet('font-size:10px;font-weight:bold;')
        root.addWidget(tl)
        self.terms_edit = QTextEdit()
        self.terms_edit.setPlainText(self.job.get('terms', ''))
        self.terms_edit.setMaximumHeight(80)
        self.terms_edit.setStyleSheet('font-size:10px;border:1px solid #bbb;border-radius:3px;padding:3px;')
        self.terms_edit.setPlaceholderText('e.g. Warranty 30 days / وارنٹی 30 دن\nNo claim after delivery / ڈیلیوری کے بعد کوئی دعویٰ نہیں')
        self.terms_edit.textChanged.connect(self._refresh_preview)
        root.addWidget(self.terms_edit)

        sep2 = QFrame(); sep2.setFrameShape(QFrame.Shape.HLine); sep2.setStyleSheet('color:#ccc;')
        root.addWidget(sep2)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)

        def _btn(label, color, icon_name=None, tip=''):
            b = QPushButton(label)
            b.setMinimumHeight(34)
            b.setMinimumWidth(105)
            b.setStyleSheet(f'QPushButton{{background:{color};color:white;border-radius:5px;font-size:11px;font-weight:bold;padding:4px 8px;}} QPushButton:hover{{opacity:0.85;}}')
            if icon_name:
                ic = _ico(icon_name)
                if not ic.isNull():
                    b.setIcon(ic)
                    b.setIconSize(QSize(18, 18))
            if tip:
                b.setToolTip(tip)
            return b

        self._refresh_btn = _btn('🔄 Refresh', '#7f8c8d', tip='Refresh preview')
        self._print_btn   = _btn('🖨️ Print',   '#2980b9', 'print.ico', 'Print [Ctrl+P]')
        self._pdf_btn     = _btn('📄 Save PDF', '#27ae60', tip='Save PDF [Ctrl+S]')
        self._txt_btn     = _btn('💾 Save Text', '#8e44ad', tip='Save as .txt')
        self._close_btn   = _btn('✖ Close',    '#e74c3c', tip='Close [Esc]')

        self._refresh_btn.clicked.connect(self._refresh_preview)
        self._print_btn.clicked.connect(self._do_print)
        self._pdf_btn.clicked.connect(self._save_pdf)
        self._txt_btn.clicked.connect(self._save_txt)
        self._close_btn.clicked.connect(self.close)

        for b in (self._refresh_btn, self._print_btn, self._pdf_btn, self._txt_btn, self._close_btn):
            btn_row.addWidget(b)

        root.addLayout(btn_row)

        QShortcut(QKeySequence('Ctrl+P'), self).activated.connect(self._do_print)
        QShortcut(QKeySequence('Ctrl+S'), self).activated.connect(self._save_pdf)
        QShortcut(QKeySequence('Escape'), self).activated.connect(self.close)

    def _receipt_text(self) -> str:
        j = self.job
        shop = self.shop_info
        shop_name = shop.get('name', 'Qureshi Mobiles')  # default if not set
        shop_addr = shop.get('address', '')
        shop_phone = shop.get('phone', '')
        terms = self.terms_edit.toPlainText() if hasattr(self, 'terms_edit') else j.get('terms', '')

        size_key = self._size_combo.currentText() if hasattr(self, '_size_combo') else 'A4  (210x297 mm)'
        if '58mm' in size_key:
            W = 32
        elif '76mm' in size_key or '80mm' in size_key:
            W = 42
        else:
            W = 50

        charge  = float(j.get('charge', 0))
        advance = float(j.get('advance', 0))
        balance = charge - advance

        def sep(ch='='): return ch * W
        def ctr(t): return t.center(W)
        def row(lbl, val):
            lbl = lbl + ' :'
            val = str(val)
            gap = W - len(lbl) - len(val)
            return lbl + ' ' * max(1, gap) + val

        L = []
        L.append(sep('='))
        L.append(ctr(shop_name))
        if shop_addr: L.append(ctr(shop_addr))
        if shop_phone: L.append(ctr(f'Ph: {shop_phone}'))
        L.append(sep('='))
        L.append(ctr('SERVICE RECEIPT / خدمات کی رسید'))
        L.append(sep('='))
        L.append(row('Job ID',      j.get('service_id', '')))
        L.append(row('Service',     j.get('name', '')))
        L.append(row('Device',      j.get('device', '')))
        L.append(row('Problem',     j.get('problem', '')))
        L.append(row('Status',      j.get('status', '')))
        if j.get('technician'):
            L.append(row('Technician', j.get('technician', '')))
        L.append(sep('-'))
        L.append(row('Customer',    j.get('customer_name', '')))
        L.append(row('Phone',       j.get('customer_phone', '')))
        L.append(sep('-'))
        L.append(row('Date In',     j.get('date_in', '')))
        L.append(row('Date Out',    j.get('date_out', '')))
        L.append(sep('='))
        L.append(row('Charge',      f'Rs. {charge:,.2f}'))
        L.append(row('Advance',     f'Rs. {advance:,.2f}'))
        L.append(row('Balance Due', f'Rs. {balance:,.2f}'))
        L.append(sep('='))
        if terms.strip():
            L.append('Terms & Conditions / شرائط:')
            for t in terms.strip().split('\n'):
                if t.strip():
                    L.append(f'  * {t.strip()}')
            L.append(sep('-'))
        L.append(row('Printed', datetime.now().strftime('%d/%m/%Y %H:%M')))
        L.append(sep('='))
        L.append(ctr('Thank you! / شکریہ'))
        return '\n'.join(L)

    def _refresh_preview(self):
        self._preview.setText(self._receipt_text())

    def _make_printer(self) -> QPrinter:
        pr = QPrinter(QPrinter.PrinterMode.HighResolution)
        size_key = self._size_combo.currentText()
        size_id, w_mm, h_mm = self.PAPER_SIZES.get(size_key, (QPageSize.PageSizeId.A4, 210, 297))
        if size_id == QPageSize.PageSizeId.Custom:
            pr.setPageSize(QPageSize(QSizeF(w_mm, h_mm), QPageSize.Unit.Millimeter))
        else:
            pr.setPageSize(QPageSize(size_id))
        return pr

    def _render_to_printer(self, pr: QPrinter):
        doc = QTextDocument()
        doc.setDefaultFont(QFont('Courier New', 9))
        doc.setPlainText(self._receipt_text())
        doc.setPageSize(pr.pageRect(QPrinter.Unit.Point).size())
        doc.print_(pr)

    def _do_print(self):
        pr = self._make_printer()
        dlg = QPrintDialog(pr, self)
        dlg.setWindowTitle('Print Receipt / رسید پرنٹ کریں')
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self._render_to_printer(pr)

    def _save_pdf(self):
        sid = self.job.get('service_id', 'job')
        path, _ = QFileDialog.getSaveFileName(self, 'Save PDF / PDF محفوظ کریں', f'receipt_{sid}.pdf', 'PDF Files (*.pdf)')
        if not path:
            return
        pr = self._make_printer()
        pr.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
        pr.setOutputFileName(path)
        self._render_to_printer(pr)
        QMessageBox.information(self, 'Saved / محفوظ', f'PDF saved:\n{path}')

    def _save_txt(self):
        sid = self.job.get('service_id', 'job')
        path, _ = QFileDialog.getSaveFileName(self, 'Save Text / متن محفوظ کریں', f'receipt_{sid}.txt', 'Text Files (*.txt)')
        if not path:
            return
        try:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(self._receipt_text())
            QMessageBox.information(self, 'Saved / محفوظ', f'Text saved:\n{path}')
        except Exception as e:
            QMessageBox.warning(self, 'Error', str(e))

# ------------------------------------------------------------
# SERVICE DETAIL PANEL (unchanged)
# ------------------------------------------------------------
class ServiceDetailPanel(QDialog):
    def __init__(self, job: dict, parent=None):
        super().__init__(parent)
        self.job = job
        self.setWindowTitle(f'Service: {job.get("service_id","")}')
        self.setMinimumSize(400, 500)
        self.setModal(False)
        lay = QVBoxLayout(self)
        lay.setSpacing(0)

        img_lbl = QLabel()
        img_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        img_lbl.setFixedHeight(130)
        pix = _load_pix(job.get('image_path',''), 380, 126)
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
        fl.setSpacing(5)
        fl.setContentsMargins(12, 8, 12, 8)
        fields = [
            ('🔖 Job ID',        job.get('service_id','')),
            ('🛠️ Service',      job.get('name','')),
            ('📱 Device',        job.get('device','')),
            ('🔧 Problem',       job.get('problem','')),
            ('📊 Status',        job.get('status','')),
            ('👤 Customer',      job.get('customer_name','')),
            ('📞 Phone',         job.get('customer_phone','')),
            ('📅 Date In',       job.get('date_in','')),
            ('📅 Date Out',      job.get('date_out','')),
            ('💰 Charge',        f"Rs. {float(job.get('charge',0)):,.2f}"),
            ('💳 Advance',       f"Rs. {float(job.get('advance',0)):,.2f}"),
            ('💵 Balance',       f"Rs. {float(job.get('charge',0))-float(job.get('advance',0)):,.2f}"),
            ('👨‍🔧 Technician',  job.get('technician','')),
            ('📝 Terms',         job.get('terms','')),
        ]
        for r, (lbl, val) in enumerate(fields):
            l = QLabel(lbl); l.setStyleSheet('color:#666;font-size:10px;')
            v = QLabel(str(val) or '-'); v.setStyleSheet('font-weight:600;font-size:11px;'); v.setWordWrap(True)
            fl.addWidget(l, r, 0); fl.addWidget(v, r, 1)
        scroll.setWidget(inner)
        lay.addWidget(scroll, 1)

        btn_row = QHBoxLayout()
        rec_btn = QPushButton('📜 Receipt / رسید')
        rec_btn.setStyleSheet('background:#27ae60;color:white;border-radius:4px;font-weight:bold;')
        rec_btn.clicked.connect(lambda: ServiceReceiptDialog(self.job, parent=self).exec())
        cb = QPushButton('Close')
        cb.setStyleSheet('background:#e74c3c;color:white;border:none;border-radius:4px;font-weight:bold;')
        cb.clicked.connect(self.close)
        btn_row.addWidget(rec_btn)
        btn_row.addWidget(cb)
        lay.addLayout(btn_row)

# ------------------------------------------------------------
# SERVICE IMAGE GRID (unchanged)
# ------------------------------------------------------------
class ServiceImageGrid(QScrollArea):
    job_activated = Signal(dict)
    CARD_W = 160
    CARD_H = 210

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self._jobs = []
        self._container = QWidget()
        self._grid = QGridLayout(self._container)
        self._grid.setSpacing(8)
        self._grid.setContentsMargins(8, 8, 8, 8)
        self.setWidget(self._container)

    def set_jobs(self, jobs):
        self._jobs = jobs
        self._rebuild()

    def _rebuild(self):
        while self._grid.count():
            item = self._grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        cols = max(1, self.viewport().width() // (self.CARD_W + 10))
        for idx, j in enumerate(self._jobs):
            self._grid.addWidget(self._make_card(j), idx // cols, idx % cols)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._rebuild()

    def _make_card(self, job):
        STATUS_COLORS = {'Pending': '#e67e22', 'In Progress': '#2980b9', 'Ready': '#27ae60', 'Delivered': '#7f8c8d', 'Cancelled': '#e74c3c'}
        status = job.get('status', 'Pending')
        color  = STATUS_COLORS.get(status.split('/')[0].strip(), '#7f8c8d')
        card = QFrame()
        card.setFixedSize(self.CARD_W, self.CARD_H)
        card.setStyleSheet(f'QFrame{{background:white;border:2px solid {color};border-radius:8px;}} QFrame:hover{{background:#f0f8ff;}}')
        card.setCursor(Qt.CursorShape.PointingHandCursor)
        lay = QVBoxLayout(card)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(3)
        img_lbl = QLabel()
        img_lbl.setFixedHeight(90)
        img_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pix = _load_pix(job.get('image_path',''), self.CARD_W-16, 86)
        if pix:
            img_lbl.setPixmap(pix)
            img_lbl.setStyleSheet('background:#f5f5f5;border-radius:6px;')
        else:
            img_lbl.setText('🛠️')
            img_lbl.setStyleSheet('font-size:28px;background:#f5f5f5;border-radius:6px;')
        lay.addWidget(img_lbl)
        sid = QLabel(job.get('service_id','')); sid.setAlignment(Qt.AlignmentFlag.AlignCenter); sid.setStyleSheet('font-size:8px;color:#666;')
        lay.addWidget(sid)
        n = QLabel(job.get('name','')[:20]); n.setAlignment(Qt.AlignmentFlag.AlignCenter); n.setStyleSheet('font-weight:bold;font-size:10px;'); n.setWordWrap(True)
        lay.addWidget(n)
        c = QLabel(job.get('customer_name','') or '-'); c.setAlignment(Qt.AlignmentFlag.AlignCenter); c.setStyleSheet('color:#2980b9;font-size:9px;')
        lay.addWidget(c)
        st = QLabel(status.split('/')[0].strip()); st.setAlignment(Qt.AlignmentFlag.AlignCenter); st.setStyleSheet(f'color:{color};font-size:9px;font-weight:bold;')
        lay.addWidget(st)
        charge = float(job.get('charge', 0)); b = QLabel(f'Rs. {charge:,.0f}'); b.setAlignment(Qt.AlignmentFlag.AlignCenter); b.setStyleSheet('color:#27ae60;font-size:9px;font-weight:bold;')
        lay.addWidget(b)
        lay.addStretch()
        card.mouseDoubleClickEvent = lambda e, j=job: self.job_activated.emit(j)
        return card

# ------------------------------------------------------------
# MAIN SERVICES VIEW (with Dark Mode Toggle + Shop Branding)
# ------------------------------------------------------------
class ServicesView(QWidget):
    service_saved   = Signal(dict)
    service_updated = Signal(dict)
    service_deleted = Signal(int)
    refresh_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_id = None
        self.all_jobs = []
        self._nav_fields = []
        self.shop_info = ShopBrandingManager.load()
        self.current_theme = 'light'
        self._setup_ui()
        self._setup_shortcuts()
        self._apply_theme()   # initial light

    # ============================================================ UI
    def _setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(6, 6, 6, 6)
        root.setSpacing(4)

        # Top bar with title, branding button and dark mode toggle
        top = QHBoxLayout()
        title = QLabel('🛠️ Services / خدمات')
        title.setFont(QFont('Segoe UI', 13, QFont.Weight.Bold))
        self.branding_btn = QPushButton('🏪 Shop Branding')
        self.branding_btn.setFixedWidth(130)
        self.branding_btn.setStyleSheet('font-size:10px;padding:2px;')
        self.branding_btn.clicked.connect(self._open_branding_dialog)

        self.theme_toggle_btn = QPushButton('🌙 Dark Mode')
        self.theme_toggle_btn.setFixedWidth(130)
        self.theme_toggle_btn.setStyleSheet('font-size:10px;padding:2px;')
        self.theme_toggle_btn.clicked.connect(self.toggle_theme)

        sc_btn = QPushButton('⌨️ Shortcuts')
        sc_btn.setFixedWidth(100)
        sc_btn.setStyleSheet('background:#8e44ad;color:white;border-radius:3px;font-size:10px;')
        sc_btn.clicked.connect(self._show_shortcuts)

        top.addWidget(title)
        top.addStretch()
        top.addWidget(self.branding_btn)
        top.addWidget(self.theme_toggle_btn)
        top.addWidget(sc_btn)
        root.addLayout(top)

        self._splitter = QSplitter(Qt.Orientation.Horizontal)
        self._splitter.setHandleWidth(5)
        self._splitter.addWidget(self._build_form())
        self._splitter.addWidget(self._build_list())
        self._splitter.setSizes([240, 700])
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
        self.bulk_delete_btn = QPushButton()
        self.bulk_delete_btn.setIcon(_ico('delete.svg'))
        self.bulk_delete_btn.setIconSize(QSize(18, 18))
        self.bulk_delete_btn.setToolTip('Delete Selected / منتخب حذف کریں')
        self.bulk_delete_btn.setMinimumHeight(28)
        self.bulk_delete_btn.setFixedWidth(36)
        self.bulk_delete_btn.setStyleSheet('background:#c0392b;color:white;border-radius:3px;')
        bot.addWidget(self.bulk_delete_btn)
        bot.addStretch()
        root.addLayout(bot)

    # ============================================================ FORM (unchanged structure but added shop branding awareness)
    def _build_form(self) -> QWidget:
        panel = QWidget()
        panel.setMaximumWidth(270)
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

        fl.addWidget(_lbl('🔖 Job ID\nسروس آئی ڈی'), 0, 0)
        self.service_id_edit = _le('Auto-generated')
        self.service_id_edit.setReadOnly(True)
        self.service_id_edit.setStyleSheet('font-size:9px;padding:1px 3px;background:#f0f0f0;color:#666;')
        self.service_id_edit.setPlaceholderText('Will be generated on Save')
        fl.addWidget(self.service_id_edit, 0, 1, 1, 2)

        rows = [
            ('🛠️ Service\nخدمت',       'name_edit',     _le('e.g. Screen Repair')),
            ('📱 Device\nآلہ',          'device_edit',   _le('e.g. iPhone 13')),
            ('🔧 Problem\nخرابی',       'problem_edit',  _le('Describe issue')),
            ('👤 Customer\nگاہک',       'customer_edit', _le('Customer name')),
            ('📞 Phone\nفون',           'phone_edit',    _le('Customer phone')),
            ('💰 Charge\nمعاوضہ',       'charge_edit',   _le('0.00')),
            ('💳 Advance\nپیشگی',      'advance_edit',  _le('0.00')),
            ('👨\u200d🔧 Technician\nتکنیشین', 'tech_edit',     _le('optional')),
            ('📂 Category\nکیٹگری',    'category_edit', _le('optional')),
        ]
        for i, (lbl, attr, widget) in enumerate(rows):
            fl.addWidget(_lbl(lbl), i+1, 0)
            setattr(self, attr, widget)
            fl.addWidget(widget, i+1, 1, 1, 2)

        self._nav_fields = [r[1] for r in rows]
        for attr in self._nav_fields:
            getattr(self, attr).installEventFilter(self)

        r = len(rows) + 1

        fl.addWidget(_lbl('📊 Status\nحالت'), r, 0)
        self.status_combo = QComboBox()
        self.status_combo.addItems(STATUSES)
        self.status_combo.setMinimumHeight(22)
        self.status_combo.setMaximumHeight(22)
        self.status_combo.setStyleSheet('font-size:9px;')
        fl.addWidget(self.status_combo, r, 1, 1, 2)

        fl.addWidget(_lbl('📅 Date In\nتاریخ آمد'), r+1, 0)
        self.date_in = QDateEdit()
        self.date_in.setCalendarPopup(True)
        self.date_in.setDate(QDate.currentDate())
        self.date_in.setDisplayFormat('dd/MM/yyyy')
        self.date_in.setMinimumHeight(22)
        self.date_in.setMaximumHeight(22)
        self.date_in.setStyleSheet('font-size:9px;')
        fl.addWidget(self.date_in, r+1, 1, 1, 2)

        fl.addWidget(_lbl('📅 Date Out\nواپسی تاریخ'), r+2, 0)
        self.date_out = QDateEdit()
        self.date_out.setCalendarPopup(True)
        self.date_out.setDate(QDate.currentDate().addDays(3))
        self.date_out.setDisplayFormat('dd/MM/yyyy')
        self.date_out.setMinimumHeight(22)
        self.date_out.setMaximumHeight(22)
        self.date_out.setStyleSheet('font-size:9px;')
        fl.addWidget(self.date_out, r+2, 1, 1, 2)

        fl.addWidget(_lbl('📝 Terms\nشرائط'), r+3, 0)
        self.terms_edit = QTextEdit()
        self.terms_edit.setMaximumHeight(44)
        self.terms_edit.setStyleSheet('font-size:9px;')
        fl.addWidget(self.terms_edit, r+3, 1, 1, 2)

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

    # ============================================================ LIST (unchanged)
    def _build_list(self) -> QWidget:
        panel = QWidget()
        lay   = QVBoxLayout(panel)
        lay.setSpacing(4)

        srch = QHBoxLayout()
        srch.addWidget(QLabel('🔍 تلاش:'))
        self.search_name = QLineEdit()
        self.search_name.setPlaceholderText('🛠️ Service...')
        self.search_name.setMinimumHeight(26)
        self.search_name.setMaximumWidth(140)
        self.search_cust = QLineEdit()
        self.search_cust.setPlaceholderText('👤 Customer...')
        self.search_cust.setMinimumHeight(26)
        self.search_cust.setMaximumWidth(130)
        self.search_status = QComboBox()
        self.search_status.addItem('All Status')
        self.search_status.addItems([s.split('/')[0].strip() for s in STATUSES])
        self.search_status.setMinimumHeight(26)
        self.search_status.setMaximumWidth(110)
        clr = QPushButton()
        clr.setIcon(_ico('cancel.svg'))
        clr.setIconSize(QSize(16, 16))
        clr.setToolTip('Clear Search / تلاش صاف کریں')
        clr.setFixedHeight(26)
        clr.setFixedWidth(32)
        clr.setStyleSheet('background:#e74c3c;color:white;border-radius:3px;')
        clr.clicked.connect(self._clear_search)
        for w in (self.search_name, self.search_cust, self.search_status):
            srch.addWidget(w)
        srch.addWidget(clr)
        srch.addStretch()
        lay.addLayout(srch)

        view_row = QHBoxLayout()
        view_row.addWidget(QLabel('👁️ View:'))
        self._tbl_btn = QPushButton('📋 Table')
        self._img_btn = QPushButton('🖼️ Images')
        for b in (self._tbl_btn, self._img_btn):
            b.setCheckable(True)
            b.setFixedHeight(24)
            b.setStyleSheet('QPushButton:checked{background:#2980b9;color:white;border-radius:3px;font-weight:bold;} QPushButton{border-radius:3px;}')
        self._tbl_btn.setChecked(True)
        self._tbl_btn.clicked.connect(lambda: self._set_view('table'))
        self._img_btn.clicked.connect(lambda: self._set_view('image'))
        view_row.addWidget(self._tbl_btn)
        view_row.addWidget(self._img_btn)
        view_row.addStretch()
        lay.addLayout(view_row)

        self._stack = QStackedWidget()

        tbl_w = QWidget()
        tbl_l = QVBoxLayout(tbl_w)
        tbl_l.setContentsMargins(0, 0, 0, 0)
        self.table = QTableWidget()
        self.table.setColumnCount(13)
        self.table.setHorizontalHeaderLabels([
            'ID', 'Img', 'Job ID', 'Service/خدمت',
            'Device', 'Customer', 'Phone',
            'Status', 'Date In', 'Date Out',
            'Charge', 'Balance', 'Actions'
        ])
        hdr = self.table.horizontalHeader()
        hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(1, 52)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(6, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(6, 100)
        hdr.setSectionResizeMode(7, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(8, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(8, 80)
        hdr.setSectionResizeMode(9, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(9, 80)
        hdr.setSectionResizeMode(10, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(10, 80)
        hdr.setSectionResizeMode(11, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(11, 80)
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
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.verticalHeader().setDefaultSectionSize(48)
        self.table.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.table.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.table.cellDoubleClicked.connect(self._on_table_dbl)
        tbl_l.addWidget(self.table)
        self._stack.addWidget(tbl_w)

        self._img_grid = ServiceImageGrid()
        self._img_grid.job_activated.connect(self._show_detail)
        self._stack.addWidget(self._img_grid)

        lay.addWidget(self._stack, 1)
        return panel

    # ------------------------------------------------------------
    # DARK MODE AND THEME
    # ------------------------------------------------------------
    def toggle_theme(self):
        if self.current_theme == 'light':
            self.current_theme = 'dark'
            self.theme_toggle_btn.setText('☀️ Light Mode')
        else:
            self.current_theme = 'light'
            self.theme_toggle_btn.setText('🌙 Dark Mode')
        self._apply_theme()

    def _apply_theme(self):
        if self.current_theme == 'dark':
            self.setStyleSheet(self._dark_css())
        else:
            self.setStyleSheet('')
        # Also update any open dialogs? Not necessary, they will use parent style

    @staticmethod
    def _dark_css() -> str:
        return """
        QWidget{background:#2b2b2b;color:#f0f0f0;}
        QLineEdit,QTextEdit,QSpinBox,QDoubleSpinBox,QComboBox,QDateEdit{
            background:#3c3c3c;color:#fff;border:1px solid #555;}
        QPushButton{background:#4a4a4a;color:white;
            border:1px solid #6c6c6c;padding:5px;}
        QPushButton:hover{background:#5a5a5a;}
        QTableWidget{background:#3c3c3c;
            alternate-background-color:#454545;gridline-color:#555;}
        QHeaderView::section{background:#4a4a4a;color:white;}
        QGroupBox{border:1px solid #666;margin-top:10px;}
        QGroupBox::title{subcontrol-origin:margin;left:10px;padding:0 5px;}
        QScrollBar:vertical{width:8px;background:#2b2b2b;border-radius:4px;}
        QScrollBar::handle:vertical{background:#555;border-radius:4px;min-height:24px;}
        QScrollBar::handle:vertical:hover{background:#3498db;}
        QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0;}
        QScrollBar:horizontal{height:8px;background:#2b2b2b;border-radius:4px;}
        QScrollBar::handle:horizontal{background:#555;border-radius:4px;min-width:24px;}
        QScrollBar::handle:horizontal:hover{background:#3498db;}
        QScrollBar::add-line:horizontal,QScrollBar::sub-line:horizontal{width:0;}
        """

    def _open_branding_dialog(self):
        dlg = ShopBrandingDialog(self.shop_info, self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.shop_info = dlg.get_data()
            # No need to refresh receipt now, it will pick fresh data when opened.

    # ------------------------------------------------------------
    # existing methods (unchanged except receipt uses shop_info)
    # ------------------------------------------------------------
    def _set_view(self, mode):
        if mode == 'table':
            self._tbl_btn.setChecked(True)
            self._img_btn.setChecked(False)
            self._stack.setCurrentIndex(0)
        else:
            self._tbl_btn.setChecked(False)
            self._img_btn.setChecked(True)
            self._stack.setCurrentIndex(1)
            self._img_grid.set_jobs(self.all_jobs)

    def _on_table_dbl(self, row, col):
        item = self.table.item(row, 0)
        if item:
            jid = int(item.text())
            j = next((x for x in self.all_jobs if x.get('id') == jid), None)
            if j:
                self._show_detail(j)

    def _show_detail(self, job):
        ServiceDetailPanel(job, self).show()

    # ----------------------------------------------
    def _setup_shortcuts(self):
        QShortcut(QKeySequence('F5'),     self).activated.connect(lambda: self.refresh_btn.click())
        QShortcut(QKeySequence('Ctrl+I'), self).activated.connect(lambda: self.import_btn.click())
        QShortcut(QKeySequence('Ctrl+E'), self).activated.connect(lambda: self.export_btn.click())
        QShortcut(QKeySequence('Return'), self).activated.connect(self._on_enter)
        QShortcut(QKeySequence('Alt+E'),  self).activated.connect(lambda: self.edit_btn.click())
        QShortcut(QKeySequence('Escape'), self).activated.connect(self.clear_form)
        QShortcut(QKeySequence('Delete'), self).activated.connect(self._delete_selected)
        QShortcut(QKeySequence('N'),      self).activated.connect(lambda: (self.search_name.setFocus(), self.search_name.selectAll()))
        QShortcut(QKeySequence('B'),      self).activated.connect(lambda: (self.search_cust.setFocus(), self.search_cust.selectAll()))
        QShortcut(QKeySequence('Ctrl+R'), self).activated.connect(self._receipt_selected)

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

    def _receipt_selected(self):
        row = self.table.currentRow()
        if row >= 0:
            item = self.table.item(row, 0)
            if item:
                jid = int(item.text())
                j = next((x for x in self.all_jobs if x.get('id') == jid), None)
                if j:
                    ServiceReceiptDialog(j, self.shop_info, self).exec()

    def _clear_search(self):
        self.search_name.clear()
        self.search_cust.clear()
        self.search_status.setCurrentIndex(0)

    def _upload_image(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Select Image', '', 'Images (*.png *.jpg *.jpeg *.bmp)')
        if path:
            try:
                d = os.path.join(os.getcwd(), 'service_images')
                os.makedirs(d, exist_ok=True)
                ext = os.path.splitext(path)[1].lower()
                ts  = datetime.now().strftime('%Y%m%d_%H%M%S')
                dst = os.path.join(d, f'service_{ts}{ext}')
                shutil.copy2(path, dst)
                self.image_path.setText(dst)
            except Exception:
                self.image_path.setText(path)

    # Autocomplete stubs (call from controller)
    def set_service_names(self, names):
        c = QCompleter(names)
        c.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        c.setFilterMode(Qt.MatchFlag.MatchContains)
        self.name_edit.setCompleter(c)

    def set_customer_autocomplete(self, names, phone_map: dict):
        self._phone_map = phone_map
        c = QCompleter(names)
        c.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        c.setFilterMode(Qt.MatchFlag.MatchContains)
        self.customer_edit.setCompleter(c)
        self.customer_edit.completer().activated.connect(self._on_customer_selected)

    def _on_customer_selected(self, name):
        phone = getattr(self, '_phone_map', {}).get(name, '')
        if phone:
            self.phone_edit.setText(phone)

    def set_jobs_table(self, jobs):
        self.all_jobs = jobs
        self._render_table(jobs)
        if self._stack.currentIndex() == 1:
            self._img_grid.set_jobs(jobs)

    def _render_table(self, jobs):
        STATUS_COLORS = {'Pending': '#e67e22', 'In Progress': '#2980b9', 'Ready': '#27ae60', 'Delivered': '#7f8c8d', 'Cancelled': '#e74c3c'}
        self.table.setRowCount(len(jobs))
        for row, j in enumerate(jobs):
            self.table.setItem(row, 0, QTableWidgetItem(str(j.get('id',''))))

            img_lbl = QLabel()
            img_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            pix = _load_pix(j.get('image_path',''), 44, 44)
            if pix:
                img_lbl.setPixmap(pix)
            else:
                img_lbl.setText('🛠️')
                img_lbl.setStyleSheet('font-size:16px;color:#bbb;')
            self.table.setCellWidget(row, 1, img_lbl)

            charge  = float(j.get('charge', 0))
            advance = float(j.get('advance', 0))
            balance = charge - advance
            status  = j.get('status', 'Pending')
            status_key = status.split('/')[0].strip()

            text_vals = [
                j.get('service_id',''),
                j.get('name',''),
                j.get('device',''),
                j.get('customer_name',''),
                j.get('customer_phone',''),
                status,
                j.get('date_in',''),
                j.get('date_out',''),
                f'Rs. {charge:,.2f}',
                f'Rs. {balance:,.2f}',
            ]
            for i, val in enumerate(text_vals):
                col = i + 2
                item = QTableWidgetItem(val)
                item.setTextAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
                if col == 7:
                    item.setForeground(QColor(STATUS_COLORS.get(status_key, '#333')))
                if col == 11 and balance > 0:
                    item.setForeground(QColor('#e74c3c'))
                self.table.setItem(row, col, item)

            w  = QWidget()
            hb = QHBoxLayout(w)
            hb.setContentsMargins(2, 2, 2, 2)
            hb.setSpacing(2)

            rec_btn = QPushButton()
            rec_btn.setFixedSize(26, 26)
            rec_ic = _ico('print.ico')
            if not rec_ic.isNull():
                rec_btn.setIcon(rec_ic)
                rec_btn.setIconSize(QSize(18, 18))
            else:
                rec_btn.setText('📜')
            rec_btn.setToolTip('Receipt / رسید  [Ctrl+R]')
            rec_btn.setStyleSheet('QPushButton{background:transparent;border:none;font-size:14px;} QPushButton:hover{background:#e8f5e9;border-radius:3px;}')
            rec_btn.clicked.connect(lambda _, job=j: ServiceReceiptDialog(job, self.shop_info, self).exec())

            eb = QPushButton()
            eb.setFixedSize(26, 26)
            eb.setIcon(_ico('edit.ico'))
            eb.setIconSize(QSize(18, 18))
            eb.setToolTip('Edit / ترمیم')
            eb.setStyleSheet('QPushButton{background:transparent;border:none;}QPushButton:hover{background:#dbeafe;border-radius:3px;}')
            eb.clicked.connect(lambda _, jid=j.get('id'): self._load_for_edit(jid))

            db = QPushButton()
            db.setFixedSize(26, 26)
            db.setIcon(_ico('delete.ico'))
            db.setIconSize(QSize(18, 18))
            db.setToolTip('Delete / حذف')
            db.setStyleSheet('QPushButton{background:transparent;border:none;}QPushButton:hover{background:#fdecea;border-radius:3px;}')
            db.clicked.connect(lambda _, jid=j.get('id'): self._confirm_delete(jid))

            hb.addWidget(rec_btn)
            hb.addWidget(eb)
            hb.addWidget(db)
            self.table.setCellWidget(row, 12, w)

    def _load_for_edit(self, job_id):
        for j in self.all_jobs:
            if j.get('id') == job_id:
                self.current_id = job_id
                self.service_id_edit.setText(j.get('service_id',''))
                self.name_edit.setText(j.get('name',''))
                self.device_edit.setText(j.get('device',''))
                self.problem_edit.setText(j.get('problem',''))
                self.customer_edit.setText(j.get('customer_name',''))
                self.phone_edit.setText(j.get('customer_phone',''))
                self.charge_edit.setText(str(j.get('charge','0')))
                self.advance_edit.setText(str(j.get('advance','0')))
                self.tech_edit.setText(j.get('technician',''))
                self.category_edit.setText(j.get('category',''))
                self.terms_edit.setPlainText(j.get('terms',''))
                self.image_path.setText(j.get('image_path','') or '')
                idx = self.status_combo.findText(j.get('status',''), Qt.MatchFlag.MatchContains)
                if idx >= 0:
                    self.status_combo.setCurrentIndex(idx)
                din = j.get('date_in','')
                if din:
                    self.date_in.setDate(QDate.fromString(din, 'dd/MM/yyyy') or QDate.fromString(din, 'yyyy-MM-dd') or QDate.currentDate())
                dout = j.get('date_out','')
                if dout:
                    self.date_out.setDate(QDate.fromString(dout, 'dd/MM/yyyy') or QDate.fromString(dout, 'yyyy-MM-dd') or QDate.currentDate().addDays(3))
                break

    def _confirm_delete(self, job_id):
        reply = QMessageBox.question(self, 'Delete / حذف', 'Delete this service job?\nکیا آپ اس سروس کو حذف کرنا چاہتے ہیں؟', QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self.service_deleted.emit(job_id)

    def get_form_data(self) -> dict:
        return {
            'id':             self.current_id,
            'service_id':     self.service_id_edit.text().strip(),
            'name':           self.name_edit.text().strip(),
            'device':         self.device_edit.text().strip(),
            'problem':        self.problem_edit.text().strip(),
            'description':    self.problem_edit.text().strip(),
            'customer_name':  self.customer_edit.text().strip(),
            'customer_phone': self.phone_edit.text().strip(),
            'charge':         self.charge_edit.text().strip() or '0',
            'price':          self.charge_edit.text().strip() or '0',
            'advance':        self.advance_edit.text().strip() or '0',
            'technician':     self.tech_edit.text().strip(),
            'category':       self.category_edit.text().strip(),
            'status':         self.status_combo.currentText(),
            'date_in':        self.date_in.date().toString('dd/MM/yyyy'),
            'date_out':       self.date_out.date().toString('dd/MM/yyyy'),
            'terms':          self.terms_edit.toPlainText().strip(),
            'image_path':     self.image_path.text().strip(),
        }

    def clear_form(self):
        for w in (self.name_edit, self.device_edit, self.problem_edit,
                  self.customer_edit, self.phone_edit, self.charge_edit,
                  self.advance_edit, self.tech_edit, self.category_edit,
                  self.image_path):
            w.clear()
        self.service_id_edit.clear()
        self.terms_edit.clear()
        self.status_combo.setCurrentIndex(0)
        self.date_in.setDate(QDate.currentDate())
        self.date_out.setDate(QDate.currentDate().addDays(3))
        self.current_id = None

    def _show_shortcuts(self):
        dlg = QDialog(self)
        dlg.setWindowTitle('⌨️ Shortcuts')
        dlg.setMinimumWidth(360)
        lay = QVBoxLayout(dlg)
        items = [
            ('F5',      'Refresh / تازہ'),
            ('Ctrl+I',  'Import / درآمد'),
            ('Ctrl+E',  'Export / برآمد'),
            ('Enter',   'Save / سیو'),
            ('Alt+E',   'Update / اپڈیٹ'),
            ('Esc',     'Cancel / رد'),
            ('Delete',  'Delete selected / حذف'),
            ('Ctrl+R',  'Receipt / رسید'),
            ('Ctrl+P',  'Print (in receipt dialog)'),
            ('Ctrl+S',  'Save PDF (in receipt dialog)'),
            ('N',       'Focus Service search'),
            ('B',       'Focus Customer search'),
            ('↓/↑',     'Navigate form fields'),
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

    def bind_controller(self, controller):
        self.save_btn.clicked.connect(lambda: controller.add_job(self.get_form_data()))
        self.edit_btn.clicked.connect(lambda: controller.update_job(self.get_form_data()))
        self.service_deleted.connect(controller.delete_job)
        self.refresh_btn.clicked.connect(controller.refresh)
        self.import_btn.clicked.connect(controller.show_import_dialog)
        self.export_btn.clicked.connect(controller.show_export_dialog)
        self.bulk_delete_btn.clicked.connect(controller.bulk_delete_selected)
        self.search_name.textChanged.connect(lambda t: controller.live_search('name', t))
        self.search_cust.textChanged.connect(lambda t: controller.live_search('customer', t))
        self.search_status.currentTextChanged.connect(lambda t: controller.live_search('status', t))