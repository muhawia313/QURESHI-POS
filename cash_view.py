# views/cash_view.py - Cash Register Management (Production Grade)
"""
Cash Register View:
- Compact layout, no empty space at top
- Shift management (Start/Close)
- Cash In / Cash Out with reasons
- Denomination counter (auto-total)
- Transaction history table with search/filter
- Arrow key navigation in table
- Keyboard shortcuts (Ctrl+S, Ctrl+W, Ctrl+I, Ctrl+O, F5, Ctrl+E, Ctrl+P, Ctrl+N, Ctrl+F)
- Export CSV, Print Z-Report
- Icons from assets/icons/ (same as stock_view)
- Bilingual English/Urdu
"""

import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QGroupBox,
    QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QComboBox, QDateEdit, QTextEdit, QFrame,
    QMessageBox, QFileDialog, QAbstractItemView, QDoubleSpinBox,
    QSplitter, QScrollArea, QSpinBox, QSizePolicy, QToolButton
)
from PySide6.QtCore import Qt, QDate, Signal, QEvent
from PySide6.QtGui import QFont, QColor, QIcon, QKeySequence, QShortcut
from PySide6.QtCore import QSize


def _ico(name: str) -> QIcon:
    """Load icon from Assist/icon or assets/icons."""
    base = os.path.dirname(os.path.abspath(__file__))
    stem, _ = os.path.splitext(name)
    candidates = [stem + ".svg", stem + ".png", name]
    b2 = os.path.dirname(base)
    for cand in candidates:
        for p in [
            os.path.join(b2, 'Assist', 'icon', cand),
            os.path.join(base, 'assets', 'icons', cand),
            os.path.join(b2, 'assets', 'icons', cand),
            os.path.join(os.getcwd(), 'assets', 'icons', cand),
        ]:
            if os.path.isfile(p):
                return QIcon(p)
    return QIcon()


ICON_BTN_STYLE = (
    'QPushButton{background:transparent;border:none;padding:2px;}'
    'QPushButton:hover{background:#e8f5e9;border-radius:4px;}'
    'QPushButton:pressed{background:#c8e6c9;}'
)
DEL_BTN_STYLE = (
    'QPushButton{background:transparent;border:none;padding:2px;}'
    'QPushButton:hover{background:#fdecea;border-radius:4px;}'
    'QPushButton:pressed{background:#ffcdd2;}'
)


class CashView(QWidget):
    """Cash register management view - production grade."""

    shift_started         = Signal(float, str)   # opening_balance, cashier
    shift_closed          = Signal(float)         # closing_balance
    cash_in_requested     = Signal(float, str, str)  # amount, reason, notes
    cash_out_requested    = Signal(float, str, str)
    no_sale               = Signal()
    export_requested      = Signal(str)           # 'csv'
    print_z_report        = Signal()
    refresh_requested     = Signal()
    filter_requested      = Signal(str, str, str) # from, to, type
    search_requested      = Signal(str)
    transaction_deleted   = Signal(int)
    receipt_print_requested = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFont(QFont('Segoe UI', 11))
        self._setup_ui()
        self._setup_shortcuts()

    # ------------------------------------------------------------------
    # UI Setup
    # ------------------------------------------------------------------
    def _setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(6, 4, 6, 4)
        root.setSpacing(4)

        # Title row
        title_row = QHBoxLayout()
        title = QLabel('✔ Cash Register / نقدی رجسٹر')
        title.setFont(QFont('Segoe UI', 13, QFont.Bold))
        sc_btn = QPushButton('⌨️ Shortcuts')
        sc_btn.setFixedHeight(26)
        sc_btn.setStyleSheet('font-size:10px;padding:2px 6px;background:#8e44ad;color:white;border-radius:3px;')
        sc_btn.clicked.connect(self._show_shortcuts)
        title_row.addWidget(title)
        title_row.addStretch()
        title_row.addWidget(sc_btn)
        root.addLayout(title_row)

        # Status bar
        root.addWidget(self._build_status_bar())

        # Main splitter
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(self._build_left_panel())
        splitter.addWidget(self._build_right_panel())
        splitter.setSizes([380, 700])
        root.addWidget(splitter, 1)

        # Bottom bar
        root.addWidget(self._build_bottom_bar())

    def _build_status_bar(self):
        bar = QFrame()
        bar.setFrameShape(QFrame.StyledPanel)
        bar.setStyleSheet('QFrame{background:#1a237e;border-radius:6px;padding:2px;}')
        bar.setMaximumHeight(52)
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(10, 4, 10, 4)
        lay.setSpacing(20)

        def _lbl(text, color='white', bold=False):
            l = QLabel(text)
            l.setFont(QFont('Segoe UI', 10, QFont.Bold if bold else QFont.Normal))
            l.setStyleSheet(f'color:{color};background:transparent;')
            l.setAlignment(Qt.AlignCenter)
            return l

        self._status_lbl   = _lbl('🔴 شفٹ بند / Shift Closed', '#ef9a9a', True)
        self._cashier_lbl  = _lbl('کیشیر: ---')
        self._opening_lbl  = _lbl('ابتدائی: Rs. 0.00')
        self._in_lbl       = _lbl('آمدنی: Rs. 0.00', '#a5d6a7')
        self._out_lbl      = _lbl('خرچ: Rs. 0.00', '#ef9a9a')
        self._expected_lbl = _lbl('متوقع: Rs. 0.00', '#fff9c4')

        for w in [self._status_lbl, self._cashier_lbl, self._opening_lbl,
                  self._in_lbl, self._out_lbl, self._expected_lbl]:
            lay.addWidget(w)
        return bar

    # ------------------------------------------------------------------
    # Left Panel
    # ------------------------------------------------------------------
    def _build_left_panel(self):
        panel = QWidget()
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        content = QWidget()
        cl = QVBoxLayout(content)
        cl.setSpacing(6)
        cl.setContentsMargins(4, 4, 4, 4)

        cl.addWidget(self._build_start_shift_group())
        cl.addWidget(self._build_cashin_group())
        cl.addWidget(self._build_cashout_group())
        cl.addWidget(self._build_nosale_group())
        cl.addWidget(self._build_denomination_group())
        cl.addWidget(self._build_close_shift_group())
        cl.addStretch()

        scroll.setWidget(content)
        lay.addWidget(scroll)
        return panel

    def _build_start_shift_group(self):
        grp = QGroupBox('🟢 شفٹ شروع کریں / Start Shift  [Ctrl+S]')
        gl = QGridLayout(grp)
        gl.setVerticalSpacing(6)

        gl.addWidget(QLabel('ابتدائی نقدی / Opening Balance:'), 0, 0)
        self.opening_balance = QDoubleSpinBox()
        self.opening_balance.setRange(0, 99_999_999)
        self.opening_balance.setPrefix('Rs. ')
        self.opening_balance.setMinimumHeight(28)
        gl.addWidget(self.opening_balance, 0, 1)

        gl.addWidget(QLabel('کیشیر / Cashier:'), 1, 0)
        self.cashier_name = QLineEdit()
        self.cashier_name.setPlaceholderText('نام درج کریں...')
        self.cashier_name.setMinimumHeight(28)
        gl.addWidget(self.cashier_name, 1, 1)

        self.start_shift_btn = QPushButton()
        self.start_shift_btn.setIcon(_ico('save.ico'))
        self.start_shift_btn.setIconSize(QSize(20, 20))
        self.start_shift_btn.setText('  شفٹ شروع کریں / Start Shift')
        self.start_shift_btn.setMinimumHeight(32)
        self.start_shift_btn.setStyleSheet(
            'QPushButton{background:#2e7d32;color:white;border-radius:4px;font-weight:bold;}'
            'QPushButton:hover{background:#388e3c;}'
        )
        gl.addWidget(self.start_shift_btn, 2, 0, 1, 2)
        return grp

    def _build_cashin_group(self):
        grp = QGroupBox('➕ نقدی شامل کریں / Cash In  [Ctrl+I]')
        gl = QGridLayout(grp)
        gl.setVerticalSpacing(6)

        gl.addWidget(QLabel('رقم / Amount:'), 0, 0)
        self.cashin_amount = QDoubleSpinBox()
        self.cashin_amount.setRange(0, 99_999_999)
        self.cashin_amount.setPrefix('Rs. ')
        self.cashin_amount.setMinimumHeight(28)
        gl.addWidget(self.cashin_amount, 0, 1)

        gl.addWidget(QLabel('وجہ / Reason:'), 1, 0)
        self.cashin_reason = QComboBox()
        self.cashin_reason.addItems([
            'Petty Cash / چھوٹی نقدی',
            'Bank Withdrawal / بینک سے نکاسی',
            'Loan / قرض',
            'Refund / واپسی',
            'Other / دیگر'
        ])
        gl.addWidget(self.cashin_reason, 1, 1)

        gl.addWidget(QLabel('نوٹس / Notes:'), 2, 0)
        self.cashin_notes = QLineEdit()
        self.cashin_notes.setPlaceholderText('اختیاری...')
        gl.addWidget(self.cashin_notes, 2, 1)

        self.cashin_btn = QPushButton()
        self.cashin_btn.setIcon(_ico('save.ico'))
        self.cashin_btn.setIconSize(QSize(18, 18))
        self.cashin_btn.setText('  نقدی شامل کریں / Add Cash')
        self.cashin_btn.setMinimumHeight(30)
        self.cashin_btn.setStyleSheet(
            'QPushButton{background:#1565c0;color:white;border-radius:4px;}'
            'QPushButton:hover{background:#1976d2;}'
        )
        gl.addWidget(self.cashin_btn, 3, 0, 1, 2)
        return grp

    def _build_cashout_group(self):
        grp = QGroupBox('➖ نقدی نکالیں / Cash Out  [Ctrl+O]')
        gl = QGridLayout(grp)
        gl.setVerticalSpacing(6)

        gl.addWidget(QLabel('رقم / Amount:'), 0, 0)
        self.cashout_amount = QDoubleSpinBox()
        self.cashout_amount.setRange(0, 99_999_999)
        self.cashout_amount.setPrefix('Rs. ')
        self.cashout_amount.setMinimumHeight(28)
        gl.addWidget(self.cashout_amount, 0, 1)

        gl.addWidget(QLabel('وجہ / Reason:'), 1, 0)
        self.cashout_reason = QComboBox()
        self.cashout_reason.addItems([
            'Expense / خرچ',
            'Bank Deposit / بینک جمع',
            'Staff Salary / تنخواہ',
            'Supplier Payment / سپلائر ادائیگی',
            'Other / دیگر'
        ])
        gl.addWidget(self.cashout_reason, 1, 1)

        gl.addWidget(QLabel('نوٹس / Notes:'), 2, 0)
        self.cashout_notes = QLineEdit()
        self.cashout_notes.setPlaceholderText('اختیاری...')
        gl.addWidget(self.cashout_notes, 2, 1)

        self.cashout_btn = QPushButton()
        self.cashout_btn.setIcon(_ico('delete.ico'))
        self.cashout_btn.setIconSize(QSize(18, 18))
        self.cashout_btn.setText('  نقدی نکالیں / Remove Cash')
        self.cashout_btn.setMinimumHeight(30)
        self.cashout_btn.setStyleSheet(
            'QPushButton{background:#c62828;color:white;border-radius:4px;}'
            'QPushButton:hover{background:#d32f2f;}'
        )
        gl.addWidget(self.cashout_btn, 3, 0, 1, 2)
        return grp

    def _build_nosale_group(self):
        grp = QGroupBox('🔄 کیش ڈراور / No Sale  [Ctrl+N]')
        lay = QVBoxLayout(grp)
        self.nosale_btn = QPushButton('🔓 کیش ڈراور کھولیں / Open Drawer')
        self.nosale_btn.setMinimumHeight(30)
        self.nosale_btn.setStyleSheet(
            'QPushButton{background:#e65100;color:white;border-radius:4px;}'
            'QPushButton:hover{background:#f57c00;}'
        )
        lay.addWidget(self.nosale_btn)
        return grp

    def _build_denomination_group(self):
        grp = QGroupBox('💰 نوٹوں کی گنتی / Denomination Count')
        gl = QGridLayout(grp)
        gl.setVerticalSpacing(4)

        denoms = [
            ('5000', 'notes_5000'), ('1000', 'notes_1000'),
            ('500',  'notes_500'),  ('100',  'notes_100'),
            ('50',   'notes_50'),   ('20',   'notes_20'),
            ('10',   'notes_10'),   ('5',    'notes_5'),
        ]
        for i, (label, attr) in enumerate(denoms):
            gl.addWidget(QLabel(f'Rs. {label}:'), i, 0)
            spin = QSpinBox()
            spin.setRange(0, 9999)
            spin.setMinimumHeight(24)
            spin.valueChanged.connect(self._calc_denomination)
            setattr(self, attr, spin)
            gl.addWidget(spin, i, 1)
            total_lbl = QLabel('= Rs. 0')
            total_lbl.setStyleSheet('color:#1565c0;font-size:10px;')
            setattr(self, f'{attr}_lbl', total_lbl)
            gl.addWidget(total_lbl, i, 2)

        self.denom_total_lbl = QLabel('Total: Rs. 0.00')
        self.denom_total_lbl.setFont(QFont('Segoe UI', 11, QFont.Bold))
        self.denom_total_lbl.setStyleSheet('color:#2e7d32;')
        gl.addWidget(self.denom_total_lbl, len(denoms), 0, 1, 3)
        return grp

    def _calc_denomination(self):
        denoms = [
            ('notes_5000', 5000), ('notes_1000', 1000),
            ('notes_500', 500),   ('notes_100', 100),
            ('notes_50', 50),     ('notes_20', 20),
            ('notes_10', 10),     ('notes_5', 5),
        ]
        total = 0
        for attr, val in denoms:
            spin = getattr(self, attr, None)
            lbl  = getattr(self, f'{attr}_lbl', None)
            if spin and lbl:
                amt = spin.value() * val
                total += amt
                lbl.setText(f'= Rs. {amt:,}')
        self.denom_total_lbl.setText(f'Total: Rs. {total:,.2f}')

    def _build_close_shift_group(self):
        grp = QGroupBox('🔴 شفٹ بند کریں / Close Shift  [Ctrl+W]')
        gl = QGridLayout(grp)
        gl.setVerticalSpacing(6)

        gl.addWidget(QLabel('اصل بقیہ نقدی / Actual Closing:'), 0, 0)
        self.closing_balance = QDoubleSpinBox()
        self.closing_balance.setRange(0, 99_999_999)
        self.closing_balance.setPrefix('Rs. ')
        self.closing_balance.setMinimumHeight(28)
        gl.addWidget(self.closing_balance, 0, 1)

        self.close_shift_btn = QPushButton()
        self.close_shift_btn.setIcon(_ico('cancel.ico'))
        self.close_shift_btn.setIconSize(QSize(18, 18))
        self.close_shift_btn.setText('  شفٹ بند کریں / Close Shift')
        self.close_shift_btn.setMinimumHeight(32)
        self.close_shift_btn.setStyleSheet(
            'QPushButton{background:#b71c1c;color:white;border-radius:4px;font-weight:bold;}'
            'QPushButton:hover{background:#c62828;}'
        )
        gl.addWidget(self.close_shift_btn, 1, 0, 1, 2)
        return grp

    # ------------------------------------------------------------------
    # Right Panel
    # ------------------------------------------------------------------
    def _build_right_panel(self):
        panel = QWidget()
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)

        # Search
        srch_row = QHBoxLayout()
        srch_row.addWidget(QLabel('🔍 تلاش:'))
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText('لین دین تلاش کریں... / Search transactions...')
        self.search_edit.setMinimumHeight(28)
        srch_row.addWidget(self.search_edit)
        lay.addLayout(srch_row)

        # Filter bar
        flt = QFrame()
        flt.setFrameShape(QFrame.StyledPanel)
        flt.setStyleSheet('QFrame{background:#f5f5f5;border-radius:4px;}')
        fl = QHBoxLayout(flt)
        fl.setContentsMargins(6, 4, 6, 4)
        fl.setSpacing(8)
        fl.addWidget(QLabel('سے / From:'))
        self.filter_from = QDateEdit()
        self.filter_from.setCalendarPopup(True)
        self.filter_from.setDate(QDate.currentDate().addDays(-30))
        self.filter_from.setDisplayFormat('dd/MM/yyyy')
        self.filter_from.setMinimumHeight(26)
        fl.addWidget(self.filter_from)
        fl.addWidget(QLabel('تک / To:'))
        self.filter_to = QDateEdit()
        self.filter_to.setCalendarPopup(True)
        self.filter_to.setDate(QDate.currentDate())
        self.filter_to.setDisplayFormat('dd/MM/yyyy')
        self.filter_to.setMinimumHeight(26)
        fl.addWidget(self.filter_to)
        fl.addWidget(QLabel('قسم / Type:'))
        self.filter_type = QComboBox()
        self.filter_type.addItems([
            'All / سب', 'Shift Start', 'Cash In', 'Cash Out', 'No Sale', 'Shift Close'
        ])
        self.filter_type.setMinimumHeight(26)
        fl.addWidget(self.filter_type)
        self.filter_btn = QPushButton()
        self.filter_btn.setIcon(_ico('search.svg'))
        self.filter_btn.setIconSize(QSize(16, 16))
        self.filter_btn.setToolTip('Filter Records / فلٹر کریں')
        self.filter_btn.setMinimumHeight(26)
        self.filter_btn.setFixedWidth(32)
        fl.addWidget(self.filter_btn)
        self.reset_filter_btn = QPushButton()
        self.reset_filter_btn.setIcon(_ico('refresh.svg'))
        self.reset_filter_btn.setIconSize(QSize(16, 16))
        self.reset_filter_btn.setToolTip('Reset Filters / ری سیٹ کریں')
        self.reset_filter_btn.setMinimumHeight(26)
        self.reset_filter_btn.setFixedWidth(32)
        fl.addWidget(self.reset_filter_btn)
        lay.addWidget(flt)

        # Table
        tg = QGroupBox('📋 لین دین کی تاریخ / Transaction History')
        tl = QVBoxLayout(tg)
        tl.setContentsMargins(4, 4, 4, 4)
        self.history_table = QTableWidget()
        self.history_table.setColumnCount(8)
        self.history_table.setHorizontalHeaderLabels([
            'ID', 'تاریخ / Date', 'قسم / Type',
            'رقم / Amount', 'وجہ / Reason',
            'کیشیر', 'بقیہ / Balance', 'Actions'
        ])
        hdr = self.history_table.horizontalHeader()
        hdr.setSectionResizeMode(4, QHeaderView.Stretch)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.history_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.history_table.setAlternatingRowColors(True)
        self.history_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.history_table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.history_table.verticalHeader().setVisible(False)
        self.history_table.setShowGrid(False)
        self.history_table.installEventFilter(self)
        tl.addWidget(self.history_table)
        lay.addWidget(tg, 1)
        return panel

    # ------------------------------------------------------------------
    # Bottom Bar
    # ------------------------------------------------------------------
    def _build_bottom_bar(self):
        bar = QFrame()
        bar.setFrameShape(QFrame.StyledPanel)
        bar.setMaximumHeight(40)
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(4, 2, 4, 2)
        bl.setSpacing(6)

        for icon_name, tooltip, attr, style in [
            ('export.svg', 'Export CSV / ایکسپورٹ [Ctrl+E]', 'export_btn',
             'background:#1565c0;color:white;border-radius:3px;'),
            ('print.svg', 'Print Z-Report / زیڈ رپورٹ پرنٹ [Ctrl+P]', 'print_btn',
             'background:#4a148c;color:white;border-radius:3px;'),
            ('refresh.svg', 'Refresh Data / ریفریش [F5]', 'refresh_btn',
             'background:#37474f;color:white;border-radius:3px;'),
        ]:
            btn = QPushButton()
            btn.setIcon(_ico(icon_name))
            btn.setIconSize(QSize(20, 20))
            btn.setToolTip(tooltip)
            btn.setMinimumHeight(30)
            btn.setFixedWidth(40)
            btn.setStyleSheet(f'QPushButton{{{style}}}QPushButton:hover{{opacity:0.9;}}')
            setattr(self, attr, btn)
            bl.addWidget(btn)
        bl.addStretch()
        return bar

    # ------------------------------------------------------------------
    # Shortcuts
    # ------------------------------------------------------------------
    def _setup_shortcuts(self):
        shortcuts = [
            ('Ctrl+S', lambda: self.start_shift_btn.click()),
            ('Ctrl+W', lambda: self.close_shift_btn.click()),
            ('Ctrl+I', lambda: self.cashin_btn.click()),
            ('Ctrl+O', lambda: self.cashout_btn.click()),
            ('Ctrl+N', lambda: self.nosale_btn.click()),
            ('F5',     lambda: self.refresh_btn.click()),
            ('Ctrl+E', lambda: self.export_btn.click()),
            ('Ctrl+P', lambda: self.print_btn.click()),
            ('Ctrl+F', lambda: self.search_edit.setFocus()),
            ('Escape', self._clear_forms),
        ]
        for key, slot in shortcuts:
            sc = QShortcut(QKeySequence(key), self)
            sc.activated.connect(slot)

    def _show_shortcuts(self):
        QMessageBox.information(self, 'شارٹ کٹس / Shortcuts', (
            'Ctrl+S  = شفٹ شروع / Start Shift\n'
            'Ctrl+W  = شفٹ بند / Close Shift\n'
            'Ctrl+I  = نقدی شامل / Cash In\n'
            'Ctrl+O  = نقدی نکالیں / Cash Out\n'
            'Ctrl+N  = کیش ڈراور / No Sale\n'
            'Ctrl+E  = ایکسپورٹ CSV\n'
            'Ctrl+P  = Z-Report پرنٹ\n'
            'Ctrl+F  = تلاش / Search\n'
            'F5      = ریفریش / Refresh\n'
            'Up/Down = ٹیبل نیویگیشن\n'
            'Delete  = لین دین حذف / Delete Transaction\n'
            'Escape  = فارم صاف / Clear Forms'
        ))

    # ------------------------------------------------------------------
    # Arrow key navigation + Delete in table
    # ------------------------------------------------------------------
    def eventFilter(self, obj, event):
        if obj is self.history_table and event.type() == QEvent.KeyPress:
            key = event.key()
            row = self.history_table.currentRow()
            if key == Qt.Key_Down:
                self.history_table.setCurrentCell(
                    min(row + 1, self.history_table.rowCount() - 1), 0)
                return True
            elif key == Qt.Key_Up:
                self.history_table.setCurrentCell(max(row - 1, 0), 0)
                return True
            elif key == Qt.Key_Delete:
                self._delete_selected()
                return True
        return super().eventFilter(obj, event)

    def _delete_selected(self):
        row = self.history_table.currentRow()
        if row < 0:
            return
        id_item = self.history_table.item(row, 0)
        if id_item:
            self.transaction_deleted.emit(int(id_item.text()))

    # ------------------------------------------------------------------
    # Public methods called by controller
    # ------------------------------------------------------------------
    def update_status_bar(self, is_active, opening, total_in, total_out, expected, cashier):
        if is_active:
            self._status_lbl.setText('🟢 شفٹ جاری / Shift Active')
            self._status_lbl.setStyleSheet('color:#a5d6a7;background:transparent;font-weight:bold;')
        else:
            self._status_lbl.setText('🔴 شفٹ بند / Shift Closed')
            self._status_lbl.setStyleSheet('color:#ef9a9a;background:transparent;font-weight:bold;')
        self._cashier_lbl.setText(f'کیشیر: {cashier or "---"}')
        self._opening_lbl.setText(f'ابتدائی: Rs. {opening:,.2f}')
        self._in_lbl.setText(f'آمدنی: Rs. {total_in:,.2f}')
        self._out_lbl.setText(f'خرچ: Rs. {total_out:,.2f}')
        self._expected_lbl.setText(f'متوقع: Rs. {expected:,.2f}')

    def set_history_table(self, transactions: list):
        TYPE_COLORS = {
            'cash_in':    '#e8f5e9',
            'cash_out':   '#ffebee',
            'shift_start':'#e3f2fd',
            'shift_close':'#fce4ec',
            'no_sale':    '#fff8e1',
        }
        TYPE_LABELS = {
            'cash_in':    'نقدی آمد / Cash In',
            'cash_out':   'نقدی گئی / Cash Out',
            'shift_start':'شفٹ شروع / Shift Start',
            'shift_close':'شفٹ بند / Shift Close',
            'no_sale':    'کیش ڈراور / No Sale',
        }
        self.history_table.setRowCount(0)
        self.history_table.setRowCount(len(transactions))
        for row, tx in enumerate(transactions):
            tx_type = tx.get('type', '')
            bg = QColor(TYPE_COLORS.get(tx_type, '#ffffff'))

            def _item(text, align=Qt.AlignLeft):
                it = QTableWidgetItem(str(text))
                it.setBackground(bg)
                it.setTextAlignment(align | Qt.AlignVCenter)
                return it

            self.history_table.setItem(row, 0, _item(tx.get('id', ''), Qt.AlignCenter))
            self.history_table.setItem(row, 1, _item(tx.get('created_at', '')))
            self.history_table.setItem(row, 2, _item(TYPE_LABELS.get(tx_type, tx_type)))

            amount = tx.get('amount', 0)
            amt_item = _item(f"Rs. {amount:,.2f}", Qt.AlignRight)
            if tx_type == 'cash_out':
                amt_item.setForeground(QColor('#c62828'))
            elif tx_type == 'cash_in':
                amt_item.setForeground(QColor('#2e7d32'))
            self.history_table.setItem(row, 3, amt_item)
            self.history_table.setItem(row, 4, _item(tx.get('reason', '')))
            self.history_table.setItem(row, 5, _item(tx.get('cashier', '')))
            self.history_table.setItem(
                row, 6, _item(f"Rs. {tx.get('balance_after', 0):,.2f}", Qt.AlignRight)
            )

            # Print receipt button
            w = QWidget()
            hb = QHBoxLayout(w)
            hb.setContentsMargins(2, 0, 2, 0)
            hb.setSpacing(2)
            print_btn = QPushButton()
            print_btn.setIcon(_ico('print.ico'))
            print_btn.setIconSize(QSize(16, 16))
            if print_btn.icon().isNull():
                print_btn.setText('🖨️')
            print_btn.setFixedSize(28, 24)
            print_btn.setToolTip('رسید پرنٹ / Print Receipt')
            print_btn.setStyleSheet(ICON_BTN_STYLE)
            del_btn = QPushButton()
            del_btn.setIcon(_ico('delete.ico'))
            del_btn.setIconSize(QSize(16, 16))
            if del_btn.icon().isNull():
                del_btn.setText('🗑️')
            del_btn.setFixedSize(28, 24)
            del_btn.setToolTip('حذف / Delete')
            del_btn.setStyleSheet(DEL_BTN_STYLE)
            tx_id = tx.get('id', 0)
            print_btn.clicked.connect(lambda _, tid=tx_id: self.receipt_print_requested.emit(tid))
            del_btn.clicked.connect(lambda _, tid=tx_id: self.transaction_deleted.emit(tid))
            hb.addWidget(print_btn)
            hb.addWidget(del_btn)
            self.history_table.setCellWidget(row, 7, w)

        self.history_table.resizeRowsToContents()

    def show_success(self, msg: str):
        self._status_lbl.setText(f'✅ {msg}')

    def clear_cashin_form(self):
        self.cashin_amount.setValue(0)
        self.cashin_notes.clear()

    def clear_cashout_form(self):
        self.cashout_amount.setValue(0)
        self.cashout_notes.clear()

    def _clear_forms(self):
        self.clear_cashin_form()
        self.clear_cashout_form()
        self.opening_balance.setValue(0)
        self.closing_balance.setValue(0)
        self.cashier_name.clear()
        self.search_edit.clear()

    # ------------------------------------------------------------------
    # Bind Controller
    # ------------------------------------------------------------------
    def bind_controller(self, controller):
        self.start_shift_btn.clicked.connect(
            lambda: controller.start_shift(self.opening_balance.value(), self.cashier_name.text())
        )
        self.close_shift_btn.clicked.connect(
            lambda: controller.close_shift(self.closing_balance.value())
        )
        self.cashin_btn.clicked.connect(
            lambda: controller.cash_in(
                self.cashin_amount.value(),
                self.cashin_reason.currentText(),
                self.cashin_notes.text()
            )
        )
        self.cashout_btn.clicked.connect(
            lambda: controller.cash_out(
                self.cashout_amount.value(),
                self.cashout_reason.currentText(),
                self.cashout_notes.text()
            )
        )
        self.nosale_btn.clicked.connect(controller.no_sale)
        self.filter_btn.clicked.connect(
            lambda: controller.filter_transactions(
                self.filter_from.date().toString('yyyy-MM-dd'),
                self.filter_to.date().toString('yyyy-MM-dd 23:59:59'),
                self.filter_type.currentText()
            )
        )
        self.reset_filter_btn.clicked.connect(controller.refresh)
        self.search_edit.textChanged.connect(controller.search_transactions)
        self.export_btn.clicked.connect(controller.export_csv)
        self.print_btn.clicked.connect(controller.print_z_report)
        self.refresh_btn.clicked.connect(controller.refresh)
        self.transaction_deleted.connect(controller.delete_transaction)
        self.receipt_print_requested.connect(controller.print_receipt)
