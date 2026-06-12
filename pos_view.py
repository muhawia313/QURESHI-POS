# views/pos_view.py - POS Billing tab (Enhanced UI)
"""
Point of Sale Tab - Complete User Interface (Enhanced)
Features: bilingual labels, icons, modern layout, product search, cart,
discounts, credit, bill operations, payment methods, quick items,
exchange/return, recent bills, customer search, tax toggle,
bill number, keyboard shortcuts.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QGroupBox,
    QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QSpinBox, QDoubleSpinBox, QComboBox, QCheckBox,
    QDialog, QFormLayout, QDialogButtonBox, QScrollArea, QSplitter,
    QFrame, QMessageBox, QApplication, QButtonGroup, QRadioButton,
    QTabWidget, QTextEdit, QSizePolicy
)
from PySide6.QtCore import Qt, QTimer, QDateTime, Signal
from PySide6.QtGui import QFont, QIcon, QColor, QShortcut, QKeySequence


class POSView(QWidget):
    """Main POS billing view - Enhanced version."""

    # Signals for controller binding
    product_searched = Signal(str)
    add_to_cart = Signal(dict)
    remove_from_cart = Signal(int)
    update_quantity = Signal(int, int)
    apply_discount = Signal(float, str)   # amount, type ('percent'/'fixed')
    apply_credit = Signal(float, str)     # amount, customer_id
    print_bill = Signal()
    save_bill = Signal()
    hold_bill = Signal()
    recall_bill = Signal()
    void_bill = Signal()
    clear_cart = Signal()
    exchange_return = Signal()
    open_drawer = Signal()
    customer_searched = Signal(str)       # NEW: search existing customer
    tax_toggled = Signal(bool)            # NEW: tax on/off
    payment_method_changed = Signal(str)  # NEW: cash/card/easypaisa/split

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        self.start_clock()
        self.setup_shortcuts()

    # ------------------------------------------------------------------
    # UI Setup
    # ------------------------------------------------------------------
    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(4, 4, 4, 4)
        main_layout.setSpacing(4)

        # Top Bar (compact)
        main_layout.addWidget(self.create_top_bar())

        # Main splitter (3 columns) - takes all remaining space
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(self.create_left_panel())
        splitter.addWidget(self.create_center_panel())
        splitter.addWidget(self.create_right_panel())
        splitter.setSizes([320, 520, 280])
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 0)
        main_layout.addWidget(splitter, stretch=1)

    # ------------------------------------------------------------------
    # Top Bar
    # ------------------------------------------------------------------
    def create_top_bar(self):
        top_widget = QFrame()
        top_widget.setObjectName("topBar")
        top_widget.setFrameShape(QFrame.StyledPanel)
        top_widget.setMaximumHeight(44)
        layout = QHBoxLayout(top_widget)
        layout.setContentsMargins(8, 2, 8, 2)
        layout.setSpacing(12)

        # Shop title
        shop_label = QLabel("🛍️ Qureshi Mobiles POS")
        shop_label.setFont(QFont("Segoe UI", 11, QFont.Bold))
        layout.addWidget(shop_label)

        # Bill number (NEW)
        layout.addWidget(QLabel("  |  "))
        layout.addWidget(QLabel("Bill #:"))
        self.bill_number_label = QLabel("INV-0001")
        self.bill_number_label.setFont(QFont("Segoe UI", 10, QFont.Bold))
        self.bill_number_label.setStyleSheet("color: #2980b9;")
        layout.addWidget(self.bill_number_label)

        layout.addStretch()

        # Clock
        self.clock_label = QLabel()
        self.clock_label.setFont(QFont("Segoe UI", 10))
        self.clock_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.clock_label)

        layout.addStretch()

        # User / Shift
        self.user_label = QLabel("👤 Admin")
        self.shift_label = QLabel("🕒 Morning Shift")
        self.user_label.setFont(QFont("Segoe UI", 9))
        self.shift_label.setFont(QFont("Segoe UI", 9))
        layout.addWidget(self.user_label)
        layout.addWidget(self.shift_label)

        return top_widget

    def start_clock(self):
        self.update_clock()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_clock)
        self.timer.start(1000)

    def update_clock(self):
        now = QDateTime.currentDateTime()
        self.clock_label.setText(
            f"📅 {now.toString('dd/MM/yyyy')}  🕐 {now.toString('hh:mm:ss AP')}"
        )

    # ------------------------------------------------------------------
    # Left Panel: Search + Quick Items
    # ------------------------------------------------------------------
    def create_left_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(6)

        # ---- Search Group ----
        search_group = QGroupBox("🔍 Search / تلاش")
        search_layout = QGridLayout(search_group)
        search_layout.setSpacing(5)

        search_layout.addWidget(QLabel("📦 Product:"), 0, 0)
        self.product_name_edit = QLineEdit()
        self.product_name_edit.setPlaceholderText("Name / نام...")
        search_layout.addWidget(self.product_name_edit, 0, 1)

        search_layout.addWidget(QLabel("📊 Barcode:"), 1, 0)
        self.barcode_edit = QLineEdit()
        self.barcode_edit.setPlaceholderText("Scan / بارکوڈ...")
        search_layout.addWidget(self.barcode_edit, 1, 1)

        search_layout.addWidget(QLabel("🔢 Serial:"), 2, 0)
        self.serial_edit = QLineEdit()
        self.serial_edit.setPlaceholderText("Serial no...")
        search_layout.addWidget(self.serial_edit, 2, 1)

        self.search_btn = QPushButton("🔍 Search / تلاش (F3)")
        self.search_btn.setMinimumHeight(32)
        search_layout.addWidget(self.search_btn, 3, 0, 1, 2)

        layout.addWidget(search_group)

        # ---- Product Results ----
        results_group = QGroupBox("📋 Results / نتائج")
        results_layout = QVBoxLayout(results_group)
        results_layout.setSpacing(3)
        self.results_table = QTableWidget()
        self.results_table.setColumnCount(4)
        self.results_table.setHorizontalHeaderLabels([
            "Name/نام", "Price/قیمت", "Stock/اسٹاک", "Add"
        ])
        self.results_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.results_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.results_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.results_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.results_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.results_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.results_table.setAlternatingRowColors(True)
        results_layout.addWidget(self.results_table)
        layout.addWidget(results_group, stretch=1)

        # ---- Quick Item Buttons (NEW) ----
        quick_group = QGroupBox("⚡ Quick Items / جلد شامل")
        quick_layout = QGridLayout(quick_group)
        quick_layout.setSpacing(4)
        quick_items = [
            ("📱 SIM Card", "sim"), ("🔋 Battery", "battery"),
            ("🎧 Earphones", "earphones"), ("🔌 Charger", "charger"),
            ("🛡️ Screen Guard", "guard"), ("📦 Back Cover", "cover"),
        ]
        for i, (label, key) in enumerate(quick_items):
            btn = QPushButton(label)
            btn.setMinimumHeight(30)
            btn.setProperty("quick_key", key)
            quick_layout.addWidget(btn, i // 2, i % 2)
        layout.addWidget(quick_group)

        # Non-stock button
        self.nonstock_btn = QPushButton("➕ Custom Item (Non-Stock)")
        self.nonstock_btn.setStyleSheet("QPushButton { background-color: #e67e22; color: white; }")
        self.nonstock_btn.setMinimumHeight(32)
        layout.addWidget(self.nonstock_btn)

        return panel

    # ------------------------------------------------------------------
    # Center Panel: Cart + Summary + Payment
    # ------------------------------------------------------------------
    def create_center_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(6)

        # ---- Bill Type Toggle ----
        type_group = QGroupBox("Bill Type / بل کی قسم")
        type_layout = QHBoxLayout(type_group)
        type_layout.setSpacing(4)
        self.retail_btn = QPushButton("🏪 Retail")
        self.retail_btn.setCheckable(True)
        self.retail_btn.setChecked(True)
        self.wholesale_btn = QPushButton("📦 Wholesale")
        self.wholesale_btn.setCheckable(True)
        self.services_btn = QPushButton("🛠️ Services")
        self.services_btn.setCheckable(True)
        self.retail_btn.clicked.connect(lambda: self.set_bill_type("retail"))
        self.wholesale_btn.clicked.connect(lambda: self.set_bill_type("wholesale"))
        self.services_btn.clicked.connect(lambda: self.set_bill_type("services"))
        for btn in [self.retail_btn, self.wholesale_btn, self.services_btn]:
            btn.setMinimumHeight(28)
            type_layout.addWidget(btn)

        # Tax toggle (NEW)
        self.tax_check = QCheckBox("GST Tax")
        self.tax_check.setChecked(False)
        self.tax_check.stateChanged.connect(lambda s: self.tax_toggled.emit(bool(s)))
        type_layout.addWidget(self.tax_check)
        layout.addWidget(type_group)

        # ---- Cart Table ----
        cart_group = QGroupBox("🛒 Cart / کارٹ")
        cart_layout = QVBoxLayout(cart_group)
        cart_layout.setSpacing(3)
        self.cart_table = QTableWidget()
        self.cart_table.setColumnCount(7)
        self.cart_table.setHorizontalHeaderLabels([
            "#", "Product/پروڈکٹ", "Qty/تعداد",
            "Price/قیمت", "Disc/ڈسک", "Total/کل", "Del"
        ])
        self.cart_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.cart_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.cart_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.cart_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.cart_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.cart_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.cart_table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.cart_table.setEditTriggers(QTableWidget.DoubleClicked)
        self.cart_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.cart_table.setAlternatingRowColors(True)
        cart_layout.addWidget(self.cart_table)
        layout.addWidget(cart_group, stretch=1)

        # ---- Payment Method (NEW) ----
        pay_group = QGroupBox("💳 Payment Method / ادائیگی کا طریقہ")
        pay_layout = QHBoxLayout(pay_group)
        pay_layout.setSpacing(4)
        self.pay_cash_btn = QPushButton("💵 Cash / نقد")
        self.pay_cash_btn.setCheckable(True)
        self.pay_cash_btn.setChecked(True)
        self.pay_card_btn = QPushButton("💳 Card / کارڈ")
        self.pay_card_btn.setCheckable(True)
        self.pay_easypaisa_btn = QPushButton("📱 EasyPaisa")
        self.pay_easypaisa_btn.setCheckable(True)
        self.pay_jazzcash_btn = QPushButton("📱 JazzCash")
        self.pay_jazzcash_btn.setCheckable(True)
        self.pay_split_btn = QPushButton("✂️ Split / تقسیم")
        self.pay_split_btn.setCheckable(True)
        for btn in [self.pay_cash_btn, self.pay_card_btn, self.pay_easypaisa_btn,
                    self.pay_jazzcash_btn, self.pay_split_btn]:
            btn.setMinimumHeight(28)
            pay_layout.addWidget(btn)
            btn.clicked.connect(self._on_payment_btn_clicked)
        layout.addWidget(pay_group)

        # ---- Bill Summary ----
        summary_group = QGroupBox("💰 Summary / خلاصہ")
        summary_layout = QGridLayout(summary_group)
        summary_layout.setSpacing(4)
        summary_layout.setColumnStretch(1, 1)

        rows = [
            ("Subtotal / ذیلی کل:", "subtotal_label", "0.00"),
            ("Tax (GST) / ٹیکس:", "tax_label", "0.00"),
            ("Discount / ڈسکاؤنٹ:", "discount_label", "0.00"),
            ("Round Off / گول آف:", "roundoff_label", "0.00"),
        ]
        for i, (lbl_text, attr, val) in enumerate(rows):
            summary_layout.addWidget(QLabel(lbl_text), i, 0)
            lbl = QLabel(val)
            lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            setattr(self, attr, lbl)
            summary_layout.addWidget(lbl, i, 1)

        # Net Total (big)
        net_lbl = QLabel("Net Total / خالص کل:")
        net_lbl.setFont(QFont("Segoe UI", 11, QFont.Bold))
        summary_layout.addWidget(net_lbl, 4, 0)
        self.net_total_label = QLabel("Rs. 0.00")
        self.net_total_label.setFont(QFont("Segoe UI", 13, QFont.Bold))
        self.net_total_label.setStyleSheet("color: #27ae60;")
        self.net_total_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        summary_layout.addWidget(self.net_total_label, 4, 1)

        # Tendered
        summary_layout.addWidget(QLabel("Tendered / وصول:"), 5, 0)
        self.tendered_edit = QDoubleSpinBox()
        self.tendered_edit.setRange(0, 99999999)
        self.tendered_edit.setValue(0.0)
        self.tendered_edit.setPrefix("Rs. ")
        self.tendered_edit.valueChanged.connect(self.update_change)
        summary_layout.addWidget(self.tendered_edit, 5, 1)

        # Change
        summary_layout.addWidget(QLabel("Change / باقی:"), 6, 0)
        self.change_label = QLabel("Rs. 0.00")
        self.change_label.setFont(QFont("Segoe UI", 11, QFont.Bold))
        self.change_label.setStyleSheet("color: #e74c3c;")
        self.change_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        summary_layout.addWidget(self.change_label, 6, 1)

        layout.addWidget(summary_group)

        return panel

    # ------------------------------------------------------------------
    # Right Panel: Customer + Actions + Recent Bills
    # ------------------------------------------------------------------
    def create_right_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(6)

        # ---- Customer Section ----
        self.customer_group = QGroupBox("👤 Customer / گاہک")
        self.customer_group.setCheckable(True)
        self.customer_group.setChecked(True)
        customer_layout = QVBoxLayout(self.customer_group)
        customer_layout.setSpacing(4)

        # Customer search (NEW)
        search_row = QHBoxLayout()
        self.customer_search_edit = QLineEdit()
        self.customer_search_edit.setPlaceholderText("Search customer by name/phone...")
        self.customer_search_btn = QPushButton("🔍")
        self.customer_search_btn.setMaximumWidth(30)
        self.customer_search_btn.setToolTip("Search Customer")
        self.customer_search_btn.clicked.connect(
            lambda: self.customer_searched.emit(self.customer_search_edit.text())
        )
        search_row.addWidget(self.customer_search_edit)
        search_row.addWidget(self.customer_search_btn)
        customer_layout.addLayout(search_row)

        form = QFormLayout()
        form.setSpacing(4)
        self.customer_name = QLineEdit()
        self.customer_name.setPlaceholderText("Name / نام")
        form.addRow("Name:", self.customer_name)

        self.customer_phone = QLineEdit()
        self.customer_phone.setPlaceholderText("03xx-xxxxxxx")
        form.addRow("Phone:", self.customer_phone)

        self.customer_cnic = QLineEdit()
        self.customer_cnic.setPlaceholderText("CNIC (optional)")
        form.addRow("CNIC:", self.customer_cnic)

        self.customer_imei = QLineEdit()
        self.customer_imei.setPlaceholderText("IMEI (optional)")
        form.addRow("IMEI:", self.customer_imei)

        self.customer_address = QLineEdit()
        self.customer_address.setPlaceholderText("Address / پتہ")
        form.addRow("Address:", self.customer_address)
        customer_layout.addLayout(form)

        self.save_customer_btn = QPushButton("💾 Save Customer / محفوظ کریں")
        self.save_customer_btn.setMinimumHeight(28)
        customer_layout.addWidget(self.save_customer_btn)

        layout.addWidget(self.customer_group)

        # ---- Action Buttons ----
        actions_group = QGroupBox("⚙️ Actions / کارروائیاں")
        actions_layout = QGridLayout(actions_group)
        actions_layout.setSpacing(4)

        btns = [
            ("🖨️ Print (F8)", "print_btn",     "#2980b9"),
            ("💾 Save (F9)",  "save_btn",      "#27ae60"),
            ("⏸️ Hold",       "hold_btn",      "#8e44ad"),
            ("🔁 Recall",     "recall_btn",    "#16a085"),
            ("❌ Void",       "void_btn",      "#c0392b"),
            ("🗑️ Clear",      "clear_cart_btn","#7f8c8d"),
            ("🏷️ Discount",   "discount_btn",  "#e67e22"),
            ("📝 Credit/ادھار","credit_btn",   "#d35400"),
            ("🔄 Exchange/Return","exchange_btn","#2c3e50"),  # NEW
            ("💰 Cash Drawer","cashdrawer_btn","#1abc9c"),    # NEW
        ]
        for i, (label, attr, color) in enumerate(btns):
            btn = QPushButton(label)
            btn.setMinimumHeight(30)
            btn.setStyleSheet(
                f"QPushButton {{ background-color: {color}; color: white; border-radius: 4px; }}"
                f"QPushButton:hover {{ background-color: {color}cc; }}"
            )
            setattr(self, attr, btn)
            actions_layout.addWidget(btn, i // 2, i % 2)

        layout.addWidget(actions_group)

        # ---- Recent Bills (NEW) ----
        recent_group = QGroupBox("🕐 Recent Bills / حالیہ بل")
        recent_layout = QVBoxLayout(recent_group)
        recent_layout.setSpacing(3)
        self.recent_table = QTableWidget()
        self.recent_table.setColumnCount(3)
        self.recent_table.setHorizontalHeaderLabels(["Bill#", "Amount", "Time"])
        self.recent_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.recent_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.recent_table.setMaximumHeight(120)
        self.recent_table.setSelectionBehavior(QTableWidget.SelectRows)
        recent_layout.addWidget(self.recent_table)
        layout.addWidget(recent_group)

        return panel

    # ------------------------------------------------------------------
    # Keyboard Shortcuts (NEW)
    # ------------------------------------------------------------------
    def setup_shortcuts(self):
        QShortcut(QKeySequence("F3"), self).activated.connect(
            lambda: self.product_searched.emit(self.product_name_edit.text())
        )
        QShortcut(QKeySequence("F8"), self).activated.connect(self.print_bill)
        QShortcut(QKeySequence("F9"), self).activated.connect(self.save_bill)
        QShortcut(QKeySequence("Escape"), self).activated.connect(self.clear_cart)
        QShortcut(QKeySequence("F5"), self).activated.connect(self.hold_bill)
        QShortcut(QKeySequence("F6"), self).activated.connect(self.recall_bill)

    # ------------------------------------------------------------------
    # Payment button group logic (NEW)
    # ------------------------------------------------------------------
    def _on_payment_btn_clicked(self):
        sender = self.sender()
        pay_btns = [
            self.pay_cash_btn, self.pay_card_btn, self.pay_easypaisa_btn,
            self.pay_jazzcash_btn, self.pay_split_btn
        ]
        for btn in pay_btns:
            if btn is not sender:
                btn.setChecked(False)
        sender.setChecked(True)
        self.payment_method_changed.emit(sender.text())

    # ------------------------------------------------------------------
    # Bill type toggle
    # ------------------------------------------------------------------
    def set_bill_type(self, bill_type):
        self.retail_btn.setChecked(bill_type == "retail")
        self.wholesale_btn.setChecked(bill_type == "wholesale")
        self.services_btn.setChecked(bill_type == "services")

    # ------------------------------------------------------------------
    # Summary update
    # ------------------------------------------------------------------
    def update_change(self):
        try:
            net_text = self.net_total_label.text().replace("Rs. ", "").replace(",", "")
            net = float(net_text)
        except ValueError:
            net = 0.0
        tendered = self.tendered_edit.value()
        change = max(0.0, tendered - net)
        self.change_label.setText(f"Rs. {change:,.2f}")

    def update_summary(self, subtotal, tax, discount, net, roundoff=0.0):
        self.subtotal_label.setText(f"Rs. {subtotal:,.2f}")
        self.tax_label.setText(f"Rs. {tax:,.2f}")
        self.discount_label.setText(f"Rs. {discount:,.2f}")
        self.roundoff_label.setText(f"Rs. {roundoff:,.2f}")
        self.net_total_label.setText(f"Rs. {net:,.2f}")
        self.update_change()

    # ------------------------------------------------------------------
    # Cart table
    # ------------------------------------------------------------------
    def set_cart_items(self, items):
        self.cart_table.setRowCount(len(items))
        for row, item in enumerate(items):
            self.cart_table.setItem(row, 0, QTableWidgetItem(str(row + 1)))
            self.cart_table.setItem(row, 1, QTableWidgetItem(item.get("name", "")))
            self.cart_table.setItem(row, 2, QTableWidgetItem(str(item.get("qty", 0))))
            self.cart_table.setItem(row, 3, QTableWidgetItem(f"{item.get('price', 0):,.2f}"))
            self.cart_table.setItem(row, 4, QTableWidgetItem(f"{item.get('discount', 0):,.2f}"))
            self.cart_table.setItem(row, 5, QTableWidgetItem(f"{item.get('total', 0):,.2f}"))
            del_btn = QPushButton("🗑")
            del_btn.setToolTip("Remove / ہٹائیں")
            del_btn.setMaximumWidth(30)
            del_btn.clicked.connect(lambda ch, r=row: self.remove_from_cart.emit(r))
            self.cart_table.setCellWidget(row, 6, del_btn)

    # ------------------------------------------------------------------
    # Recent Bills update (NEW)
    # ------------------------------------------------------------------
    def add_recent_bill(self, bill_num, amount, time_str):
        row = self.recent_table.rowCount()
        self.recent_table.insertRow(row)
        self.recent_table.setItem(row, 0, QTableWidgetItem(bill_num))
        self.recent_table.setItem(row, 1, QTableWidgetItem(f"Rs. {amount:,.0f}"))
        self.recent_table.setItem(row, 2, QTableWidgetItem(time_str))
        # Keep only last 5
        if self.recent_table.rowCount() > 5:
            self.recent_table.removeRow(0)

    # ------------------------------------------------------------------
    # Dialogs
    # ------------------------------------------------------------------
    def show_discount_dialog(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Discount / ڈسکاؤنٹ")
        dialog.setMinimumWidth(320)
        layout = QFormLayout(dialog)
        discount_type = QComboBox()
        discount_type.addItems(["Percentage % / فیصد", "Fixed Amount Rs. / مقررہ رقم"])
        value = QDoubleSpinBox()
        value.setRange(0, 100000)
        value.setSuffix(" %")
        discount_type.currentIndexChanged.connect(
            lambda i: value.setSuffix(" %" if i == 0 else " Rs.")
        )
        layout.addRow("Type / قسم:", discount_type)
        layout.addRow("Value / رقم:", value)
        apply_on = QComboBox()
        apply_on.addItems(["Whole Bill / پورے بل پر", "Selected Item / منتخب چیز پر"])
        layout.addRow("Apply on:", apply_on)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)
        if dialog.exec():
            disc_type = "percent" if discount_type.currentIndex() == 0 else "fixed"
            self.apply_discount.emit(value.value(), disc_type)

    def show_credit_dialog(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Credit / ادھار")
        dialog.setMinimumWidth(320)
        layout = QFormLayout(dialog)
        amount = QDoubleSpinBox()
        amount.setRange(0, 9999999)
        amount.setPrefix("Rs. ")
        customer_id = QLineEdit()
        customer_id.setPlaceholderText("Customer ID / گاہک آئی ڈی")
        notes = QLineEdit()
        notes.setPlaceholderText("Notes / نوٹ (optional)")
        layout.addRow("Credit Amount / ادھار:", amount)
        layout.addRow("Customer / گاہک:", customer_id)
        layout.addRow("Notes / نوٹ:", notes)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)
        if dialog.exec():
            self.apply_credit.emit(amount.value(), customer_id.text())

    def show_nonstock_dialog(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Custom Item / غیر اسٹاک پروڈکٹ")
        dialog.setMinimumWidth(320)
        layout = QFormLayout(dialog)
        name = QLineEdit()
        name.setPlaceholderText("Product Name / نام")
        price = QDoubleSpinBox()
        price.setRange(0, 9999999)
        price.setPrefix("Rs. ")
        qty = QDoubleSpinBox()
        qty.setRange(0.01, 10000)
        qty.setValue(1)
        discount = QDoubleSpinBox()
        discount.setRange(0, 100000)
        discount.setPrefix("Rs. ")
        layout.addRow("Name / نام:", name)
        layout.addRow("Price / قیمت:", price)
        layout.addRow("Qty / تعداد:", qty)
        layout.addRow("Discount / ڈسکاؤنٹ:", discount)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)
        if dialog.exec():
            item = {
                "name": name.text(),
                "price": price.value(),
                "qty": qty.value(),
                "discount": discount.value(),
                "is_stock": False
            }
            self.add_to_cart.emit(item)

    def show_exchange_dialog(self):
        """Exchange / Return dialog (NEW)."""
        dialog = QDialog(self)
        dialog.setWindowTitle("Exchange / Return / تبادلہ یا واپسی")
        dialog.setMinimumWidth(360)
        layout = QFormLayout(dialog)
        orig_bill = QLineEdit()
        orig_bill.setPlaceholderText("Original Bill No / اصل بل نمبر")
        reason = QComboBox()
        reason.addItems([
            "Defective / خراب",
            "Wrong Item / غلط چیز",
            "Customer Request / گاہک کی درخواست",
            "Other / دیگر"
        ])
        ref_amount = QDoubleSpinBox()
        ref_amount.setRange(0, 9999999)
        ref_amount.setPrefix("Rs. ")
        layout.addRow("Original Bill:", orig_bill)
        layout.addRow("Reason / وجہ:", reason)
        layout.addRow("Refund Amount:", ref_amount)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)
        if dialog.exec():
            self.exchange_return.emit()