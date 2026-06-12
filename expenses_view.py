# views/expenses_view.py - Expenses and Employee Salary Management (with Dark Mode + Icons)
"""
Expenses Management View with:
- General Expenses (category, amount, date, description, payment method)
- Employee Salary Management (name, designation, monthly salary, paid amount, balance, date, payment method, notes)
- Auto-suggest for employee names (from Employees tab)
- Separate tables for expenses and salary payments
- Search and filter by date, category, employee name (with autocomplete)
- Export to CSV, Print Report
- Bilingual labels (English/Urdu), larger font, balanced layout, resizable splitter
- Dark mode toggle (consistent with stock_view)
- Icon buttons instead of emojis (edit, delete, save, clear)
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QGroupBox,
    QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QComboBox, QDateEdit, QTextEdit, QTabWidget,
    QFrame, QMessageBox, QFileDialog, QAbstractItemView, QDoubleSpinBox,
    QSplitter, QCompleter, QDialog, QFormLayout, QDialogButtonBox,
    QApplication, QSizePolicy
)
from PySide6.QtCore import Qt, QDate, Signal, QStringListModel, QSettings, QSize
from PySide6.QtGui import QFont, QColor, QIcon, QKeySequence, QShortcut, QPixmap
import os
import json


# ------------------------------------------------------------
# helper icons (same as previous modules)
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


# ------------------------------------------------------------
# ExpensesView with Dark Mode + Icons
# ------------------------------------------------------------
class ExpensesView(QWidget):
    """Main expenses and salary management view with auto-suggest for employee names."""

    # Signals for controller
    expense_added = Signal(dict)
    expense_updated = Signal(dict)
    expense_deleted = Signal(int)
    salary_added = Signal(dict)
    salary_updated = Signal(dict)
    salary_deleted = Signal(int)
    search_expenses = Signal(str, str, str)
    search_salaries = Signal(str, str, str)
    export_requested = Signal(str)
    print_requested = Signal(str)
    refresh_requested = Signal()
    request_employee_salary = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.employee_names = []  # for autocomplete
        self.current_theme = 'light'
        self.setup_ui()
        self.setup_fonts()
        self.setup_shortcuts()
        self._apply_theme()

    def setup_fonts(self):
        font = QFont("Segoe UI", 12)
        self.setFont(font)

    def setup_shortcuts(self):
        # F5 to refresh
        QShortcut(QKeySequence('F5'), self).activated.connect(
            lambda: self.refresh_btn.click())
        # Ctrl+E to export (focus depends on tab, but we'll export current tab)
        QShortcut(QKeySequence('Ctrl+E'), self).activated.connect(
            self._export_current_tab)
        # Ctrl+P to print
        QShortcut(QKeySequence('Ctrl+P'), self).activated.connect(
            lambda: self.print_btn.click())

    def _export_current_tab(self):
        current = self.tab_widget.currentIndex()
        if current == 0:
            self.export_requested.emit("expenses")
        else:
            self.export_requested.emit("salaries")

    # ------------------------------------------------------------
    # Main UI Setup (compact margins)
    # ------------------------------------------------------------
    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(5, 5, 5, 5)
        main_layout.setSpacing(6)

        # Top bar with title, dark mode toggle, and branding (optional)
        top_bar = QHBoxLayout()
        title = QLabel("💰 Expenses & Salaries / اخراجات اور تنخواہیں")
        title.setFont(QFont("Segoe UI", 13, QFont.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top_bar.addWidget(title)
        top_bar.addStretch()

        self.theme_toggle_btn = QPushButton("🌙 Dark Mode")
        self.theme_toggle_btn.setFixedWidth(130)
        self.theme_toggle_btn.setStyleSheet("font-size:10px;padding:2px;")
        self.theme_toggle_btn.clicked.connect(self.toggle_theme)
        top_bar.addWidget(self.theme_toggle_btn)

        main_layout.addLayout(top_bar)

        self.tab_widget = QTabWidget()
        self.tab_widget.addTab(self.create_general_expenses_tab(), "📋 General Expenses / عام اخراجات")
        self.tab_widget.addTab(self.create_employee_salaries_tab(), "👥 Employee Salaries / ملازمین کی تنخواہیں")
        main_layout.addWidget(self.tab_widget, 1)

        bottom_bar = self.create_bottom_bar()
        main_layout.addWidget(bottom_bar)

    # ------------------------------------------------------------
    # Tab 1: General Expenses
    # ------------------------------------------------------------
    def create_general_expenses_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(8)
        splitter.addWidget(self.create_expense_form())
        splitter.addWidget(self.create_expense_list())
        splitter.setSizes([400, 500])
        layout.addWidget(splitter)
        return widget

    def create_expense_form(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)

        form_group = QGroupBox("➕ Add General Expense / عام خرچ شامل کریں")
        form_layout = QGridLayout(form_group)
        form_layout.setVerticalSpacing(8)

        form_layout.addWidget(QLabel("📂 Category / قسم:"), 0, 0)
        self.expense_category = QComboBox()
        self.expense_category.addItems(["Rent / کرایہ", "Electricity / بجلی", "Water / پانی",
                                        "Internet / انٹرنیٹ", "Salary / تنخواہ", "Maintenance / مرمت",
                                        "Purchase / سامان خریداری", "Travel / سفر", "Other / دیگر"])
        self.expense_category.setMinimumHeight(30)
        form_layout.addWidget(self.expense_category, 0, 1)

        form_layout.addWidget(QLabel("💰 Amount / رقم:"), 1, 0)
        self.expense_amount = QDoubleSpinBox()
        self.expense_amount.setRange(0, 99999999)
        self.expense_amount.setPrefix("Rs. ")
        self.expense_amount.setMinimumHeight(30)
        form_layout.addWidget(self.expense_amount, 1, 1)

        form_layout.addWidget(QLabel("📅 Date / تاریخ:"), 2, 0)
        self.expense_date = QDateEdit()
        self.expense_date.setCalendarPopup(True)
        self.expense_date.setDate(QDate.currentDate())
        self.expense_date.setDisplayFormat("dd/MM/yyyy")
        self.expense_date.setMinimumHeight(30)
        form_layout.addWidget(self.expense_date, 2, 1)

        form_layout.addWidget(QLabel("💳 Payment Method / طریقہ:"), 3, 0)
        self.expense_payment_method = QComboBox()
        self.expense_payment_method.addItems(["Cash / نقد", "Bank Transfer", "EasyPaisa", "JazzCash", "Other"])
        self.expense_payment_method.setMinimumHeight(30)
        form_layout.addWidget(self.expense_payment_method, 3, 1)

        form_layout.addWidget(QLabel("📝 Description / تفصیل:"), 4, 0)
        self.expense_description = QTextEdit()
        self.expense_description.setMaximumHeight(80)
        form_layout.addWidget(self.expense_description, 4, 1)

        btn_layout = QHBoxLayout()
        self.add_expense_btn = QPushButton()
        self.add_expense_btn.setIcon(_ico('save.svg'))
        self.add_expense_btn.setIconSize(QSize(20, 20))
        self.add_expense_btn.setToolTip("Add Expense / خرچ شامل کریں")
        self.add_expense_btn.setMinimumHeight(32)
        self.add_expense_btn.setFixedWidth(40)
        self.add_expense_btn.setStyleSheet('QPushButton{background:transparent;border:none;}QPushButton:hover{background:#e8f5e9;border-radius:4px;}')

        self.clear_expense_btn = QPushButton()
        self.clear_expense_btn.setIcon(_ico('delete.svg'))
        self.clear_expense_btn.setIconSize(QSize(18, 18))
        self.clear_expense_btn.setToolTip("Clear / صاف کریں")
        self.clear_expense_btn.setMinimumHeight(32)
        self.clear_expense_btn.setFixedWidth(40)
        self.clear_expense_btn.setStyleSheet('QPushButton{background:transparent;border:none;}QPushButton:hover{background:#fdecea;border-radius:4px;}')

        btn_layout.addWidget(self.add_expense_btn)
        btn_layout.addWidget(self.clear_expense_btn)
        form_layout.addLayout(btn_layout, 5, 0, 1, 2)

        layout.addWidget(form_group)
        return panel

    def create_expense_list(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)

        filter_group = QGroupBox("🔍 Filter Expenses / اخراجات فلٹر کریں")
        filter_layout = QHBoxLayout(filter_group)
        filter_layout.addWidget(QLabel("From:"))
        self.expense_date_from = QDateEdit()
        self.expense_date_from.setCalendarPopup(True)
        self.expense_date_from.setDate(QDate.currentDate().addDays(-30))
        self.expense_date_from.setDisplayFormat("dd/MM/yyyy")
        self.expense_date_from.setMinimumHeight(30)
        filter_layout.addWidget(self.expense_date_from)
        filter_layout.addWidget(QLabel("To:"))
        self.expense_date_to = QDateEdit()
        self.expense_date_to.setCalendarPopup(True)
        self.expense_date_to.setDate(QDate.currentDate())
        self.expense_date_to.setDisplayFormat("dd/MM/yyyy")
        self.expense_date_to.setMinimumHeight(30)
        filter_layout.addWidget(self.expense_date_to)
        filter_layout.addWidget(QLabel("Category:"))
        self.expense_filter_category = QComboBox()
        self.expense_filter_category.addItems(["All", "Rent", "Electricity", "Water", "Internet", "Salary", "Maintenance", "Purchase", "Travel", "Other"])
        self.expense_filter_category.setMinimumHeight(30)
        filter_layout.addWidget(self.expense_filter_category)
        self.filter_expenses_btn = QPushButton("🔍 Filter")
        self.filter_expenses_btn.setMinimumHeight(30)
        filter_layout.addWidget(self.filter_expenses_btn)
        layout.addWidget(filter_group)

        table_group = QGroupBox("📋 Expenses List / اخراجات کی فہرست")
        table_layout = QVBoxLayout(table_group)
        self.expenses_table = QTableWidget()
        self.expenses_table.setColumnCount(6)
        self.expenses_table.setHorizontalHeaderLabels(["ID", "Date", "Category", "Amount", "Method", "Actions"])
        self.expenses_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.expenses_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.expenses_table.setAlternatingRowColors(True)
        self.expenses_table.setMinimumHeight(250)
        table_layout.addWidget(self.expenses_table)
        layout.addWidget(table_group, 1)

        return panel

    # ------------------------------------------------------------
    # Tab 2: Employee Salaries (with auto-fetch and auto-suggest)
    # ------------------------------------------------------------
    def create_employee_salaries_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(8)
        splitter.addWidget(self.create_salary_form())
        splitter.addWidget(self.create_salary_list())
        splitter.setSizes([400, 500])
        layout.addWidget(splitter)
        return widget

    def create_salary_form(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)

        form_group = QGroupBox("➕ Record Salary Payment / تنخواہ ادا کریں")
        form_layout = QGridLayout(form_group)
        form_layout.setVerticalSpacing(8)

        form_layout.addWidget(QLabel("👤 Employee Name * / ملازم کا نام:"), 0, 0)
        self.salary_employee = QLineEdit()
        self.salary_employee.setPlaceholderText("Start typing employee name...")
        self.salary_employee.setMinimumHeight(30)
        self.salary_employee.textChanged.connect(self._on_employee_name_changed)
        form_layout.addWidget(self.salary_employee, 0, 1)

        form_layout.addWidget(QLabel("🏢 Designation / عہدہ:"), 1, 0)
        self.salary_designation = QLineEdit()
        self.salary_designation.setPlaceholderText("Auto-filled")
        self.salary_designation.setReadOnly(True)
        self.salary_designation.setMinimumHeight(30)
        form_layout.addWidget(self.salary_designation, 1, 1)

        form_layout.addWidget(QLabel("💰 Monthly Salary / ماہانہ تنخواہ:"), 2, 0)
        self.salary_monthly = QDoubleSpinBox()
        self.salary_monthly.setRange(0, 99999999)
        self.salary_monthly.setPrefix("Rs. ")
        self.salary_monthly.setReadOnly(True)
        self.salary_monthly.setMinimumHeight(30)
        form_layout.addWidget(self.salary_monthly, 2, 1)

        form_layout.addWidget(QLabel("💵 Amount Paid / ادا کردہ رقم:"), 3, 0)
        self.salary_paid = QDoubleSpinBox()
        self.salary_paid.setRange(0, 99999999)
        self.salary_paid.setPrefix("Rs. ")
        self.salary_paid.setMinimumHeight(30)
        form_layout.addWidget(self.salary_paid, 3, 1)

        form_layout.addWidget(QLabel("📅 Payment Date / تاریخ ادائیگی:"), 4, 0)
        self.salary_date = QDateEdit()
        self.salary_date.setCalendarPopup(True)
        self.salary_date.setDate(QDate.currentDate())
        self.salary_date.setDisplayFormat("dd/MM/yyyy")
        self.salary_date.setMinimumHeight(30)
        form_layout.addWidget(self.salary_date, 4, 1)

        form_layout.addWidget(QLabel("💳 Payment Method / طریقہ:"), 5, 0)
        self.salary_payment_method = QComboBox()
        self.salary_payment_method.addItems(["Cash / نقد", "Bank Transfer", "EasyPaisa", "JazzCash"])
        self.salary_payment_method.setMinimumHeight(30)
        form_layout.addWidget(self.salary_payment_method, 5, 1)

        form_layout.addWidget(QLabel("📝 Notes / نوٹس:"), 6, 0)
        self.salary_notes = QTextEdit()
        self.salary_notes.setMaximumHeight(70)
        form_layout.addWidget(self.salary_notes, 6, 1)

        btn_layout = QHBoxLayout()
        self.add_salary_btn = QPushButton()
        self.add_salary_btn.setIcon(_ico('save.svg'))
        self.add_salary_btn.setIconSize(QSize(20, 20))
        self.add_salary_btn.setToolTip("Record Payment / تنخواہ ریکارڈ کریں")
        self.add_salary_btn.setMinimumHeight(32)
        self.add_salary_btn.setFixedWidth(40)
        self.add_salary_btn.setStyleSheet('QPushButton{background:transparent;border:none;}QPushButton:hover{background:#e8f5e9;border-radius:4px;}')

        self.clear_salary_btn = QPushButton()
        self.clear_salary_btn.setIcon(_ico('delete.svg'))
        self.clear_salary_btn.setIconSize(QSize(18, 18))
        self.clear_salary_btn.setToolTip("Clear / صاف کریں")
        self.clear_salary_btn.setMinimumHeight(32)
        self.clear_salary_btn.setFixedWidth(40)
        self.clear_salary_btn.setStyleSheet('QPushButton{background:transparent;border:none;}QPushButton:hover{background:#fdecea;border-radius:4px;}')

        btn_layout.addWidget(self.add_salary_btn)
        btn_layout.addWidget(self.clear_salary_btn)
        form_layout.addLayout(btn_layout, 7, 0, 1, 2)

        layout.addWidget(form_group)
        return panel

    def create_salary_list(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)

        filter_group = QGroupBox("🔍 Filter Salary Payments / تنخواہوں کی تاریخ فلٹر کریں")
        filter_layout = QHBoxLayout(filter_group)
        filter_layout.addWidget(QLabel("From:"))
        self.salary_date_from = QDateEdit()
        self.salary_date_from.setCalendarPopup(True)
        self.salary_date_from.setDate(QDate.currentDate().addDays(-90))
        self.salary_date_from.setDisplayFormat("dd/MM/yyyy")
        self.salary_date_from.setMinimumHeight(30)
        filter_layout.addWidget(self.salary_date_from)
        filter_layout.addWidget(QLabel("To:"))
        self.salary_date_to = QDateEdit()
        self.salary_date_to.setCalendarPopup(True)
        self.salary_date_to.setDate(QDate.currentDate())
        self.salary_date_to.setDisplayFormat("dd/MM/yyyy")
        self.salary_date_to.setMinimumHeight(30)
        filter_layout.addWidget(self.salary_date_to)
        filter_layout.addWidget(QLabel("Employee:"))
        self.salary_filter_employee = QLineEdit()
        self.salary_filter_employee.setPlaceholderText("Name")
        self.salary_filter_employee.setMinimumHeight(30)
        filter_layout.addWidget(self.salary_filter_employee)
        self.filter_salary_btn = QPushButton("🔍 Filter")
        self.filter_salary_btn.setMinimumHeight(30)
        filter_layout.addWidget(self.filter_salary_btn)
        layout.addWidget(filter_group)

        table_group = QGroupBox("📋 Salary Payment History / تنخواہوں کی تاریخ")
        table_layout = QVBoxLayout(table_group)
        self.salary_table = QTableWidget()
        self.salary_table.setColumnCount(8)
        self.salary_table.setHorizontalHeaderLabels(["ID", "Date", "Employee", "Designation", "Monthly", "Paid", "Method", "Actions"])
        self.salary_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.salary_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.salary_table.setAlternatingRowColors(True)
        self.salary_table.setMinimumHeight(250)
        table_layout.addWidget(self.salary_table)
        layout.addWidget(table_group, 1)

        return panel

    # ------------------------------------------------------------
    # Auto-suggest setup for employee names (called by controller)
    # ------------------------------------------------------------
    def set_employee_names(self, names):
        """Set list of employee names for autocomplete on both name fields."""
        self.employee_names = names
        # Completer for salary_employee (add payment form)
        completer1 = QCompleter(names)
        completer1.setCaseSensitivity(Qt.CaseInsensitive)
        completer1.setFilterMode(Qt.MatchFlag.MatchContains)
        self.salary_employee.setCompleter(completer1)
        # Completer for salary_filter_employee (search field)
        completer2 = QCompleter(names)
        completer2.setCaseSensitivity(Qt.CaseInsensitive)
        completer2.setFilterMode(Qt.MatchFlag.MatchContains)
        self.salary_filter_employee.setCompleter(completer2)

    # ------------------------------------------------------------
    # Helper to emit salary request
    # ------------------------------------------------------------
    def _on_employee_name_changed(self, text):
        if text.strip():
            self.request_employee_salary.emit(text)

    def set_employee_salary(self, name, designation, monthly_salary):
        """Called by controller to populate salary form."""
        self.salary_designation.setText(designation)
        self.salary_monthly.setValue(monthly_salary)

    # ------------------------------------------------------------
    # Bottom Action Bar
    # ------------------------------------------------------------
    def create_bottom_bar(self):
        bar = QFrame()
        bar.setFrameShape(QFrame.StyledPanel)
        layout = QHBoxLayout(bar)
        self.export_expenses_btn = QPushButton()
        self.export_expenses_btn.setIcon(_ico('export.svg'))
        self.export_expenses_btn.setIconSize(QSize(20, 20))
        self.export_expenses_btn.setToolTip("Export Expenses / اخراجات ایکسل برآمد کریں")
        self.export_expenses_btn.setMinimumHeight(32)
        self.export_expenses_btn.setFixedWidth(40)

        self.export_salaries_btn = QPushButton()
        self.export_salaries_btn.setIcon(_ico('export.svg'))
        self.export_salaries_btn.setIconSize(QSize(20, 20))
        self.export_salaries_btn.setToolTip("Export Salaries / تنخواہیں ایکسل برآمد کریں")
        self.export_salaries_btn.setMinimumHeight(32)
        self.export_salaries_btn.setFixedWidth(40)

        self.print_btn = QPushButton()
        self.print_btn.setIcon(_ico('print.svg'))
        self.print_btn.setIconSize(QSize(20, 20))
        self.print_btn.setToolTip("Print Report / رپورٹ پرنٹ کریں")
        self.print_btn.setMinimumHeight(32)
        self.print_btn.setFixedWidth(40)

        self.refresh_btn = QPushButton()
        self.refresh_btn.setIcon(_ico('refresh.svg'))
        self.refresh_btn.setIconSize(QSize(20, 20))
        self.refresh_btn.setToolTip("Refresh Data / ریفریش")
        self.refresh_btn.setMinimumHeight(32)
        self.refresh_btn.setFixedWidth(40)

        layout.addWidget(self.export_expenses_btn)
        layout.addWidget(self.export_salaries_btn)
        layout.addWidget(self.print_btn)
        layout.addWidget(self.refresh_btn)
        layout.addStretch()
        return bar

    # ------------------------------------------------------------
    # Table population helpers (with icon buttons)
    # ------------------------------------------------------------
    def set_expenses_table(self, expenses):
        self.expenses_table.setRowCount(len(expenses))
        for row, exp in enumerate(expenses):
            self.expenses_table.setItem(row, 0, QTableWidgetItem(str(exp.get("id", ""))))
            self.expenses_table.setItem(row, 1, QTableWidgetItem(exp.get("date", "")))
            self.expenses_table.setItem(row, 2, QTableWidgetItem(exp.get("category", "")))
            self.expenses_table.setItem(row, 3, QTableWidgetItem(f"Rs. {exp.get('amount', 0):.2f}"))
            self.expenses_table.setItem(row, 4, QTableWidgetItem(exp.get("method", "")))
            self._add_action_buttons(self.expenses_table, row, exp.get("id"), "expense")

    def set_salary_table(self, salaries):
        self.salary_table.setRowCount(len(salaries))
        for row, sal in enumerate(salaries):
            self.salary_table.setItem(row, 0, QTableWidgetItem(str(sal.get("id", ""))))
            self.salary_table.setItem(row, 1, QTableWidgetItem(sal.get("date", "")))
            self.salary_table.setItem(row, 2, QTableWidgetItem(sal.get("employee", "")))
            self.salary_table.setItem(row, 3, QTableWidgetItem(sal.get("designation", "")))
            self.salary_table.setItem(row, 4, QTableWidgetItem(f"Rs. {sal.get('monthly', 0):.2f}"))
            paid = sal.get("paid", 0)
            paid_item = QTableWidgetItem(f"Rs. {paid:.2f}")
            if paid < sal.get("monthly", 0):
                paid_item.setForeground(QColor("orange"))
            self.salary_table.setItem(row, 5, paid_item)
            self.salary_table.setItem(row, 6, QTableWidgetItem(sal.get("method", "")))
            self._add_action_buttons(self.salary_table, row, sal.get("id"), "salary")

    def _add_action_buttons(self, table, row, record_id, record_type):
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(2)

        edit_btn = QPushButton()
        edit_btn.setIcon(_ico('edit.ico'))
        edit_btn.setIconSize(QSize(20, 20))
        edit_btn.setToolTip("Edit / ترمیم")
        edit_btn.setFixedSize(30, 30)
        edit_btn.setStyleSheet("QPushButton{background:transparent;border:none;} QPushButton:hover{background:#dbeafe;border-radius:4px;}")

        del_btn = QPushButton()
        del_btn.setIcon(_ico('delete.ico'))
        del_btn.setIconSize(QSize(20, 20))
        del_btn.setToolTip("Delete / حذف")
        del_btn.setFixedSize(30, 30)
        del_btn.setStyleSheet("QPushButton{background:transparent;border:none;} QPushButton:hover{background:#fdecea;border-radius:4px;}")

        edit_btn.clicked.connect(lambda: self.edit_record(record_id, record_type))
        del_btn.clicked.connect(lambda: self.delete_record(record_id, record_type))

        layout.addWidget(edit_btn)
        layout.addWidget(del_btn)
        table.setCellWidget(row, table.columnCount() - 1, widget)

    # ------------------------------------------------------------
    # Form data getters
    # ------------------------------------------------------------
    def get_expense_data(self):
        return {
            "category": self.expense_category.currentText(),
            "amount": self.expense_amount.value(),
            "date": self.expense_date.date().toString("yyyy-MM-dd"),
            "payment_method": self.expense_payment_method.currentText(),
            "description": self.expense_description.toPlainText()
        }

    def get_salary_data(self):
        return {
            "employee": self.salary_employee.text(),
            "designation": self.salary_designation.text(),
            "monthly_salary": self.salary_monthly.value(),
            "paid_amount": self.salary_paid.value(),
            "date": self.salary_date.date().toString("yyyy-MM-dd"),
            "payment_method": self.salary_payment_method.currentText(),
            "notes": self.salary_notes.toPlainText()
        }

    def clear_expense_form(self):
        self.expense_category.setCurrentIndex(0)
        self.expense_amount.setValue(0)
        self.expense_date.setDate(QDate.currentDate())
        self.expense_payment_method.setCurrentIndex(0)
        self.expense_description.clear()

    def clear_salary_form(self):
        self.salary_employee.clear()
        self.salary_designation.clear()
        self.salary_monthly.setValue(0)
        self.salary_paid.setValue(0)
        self.salary_date.setDate(QDate.currentDate())
        self.salary_payment_method.setCurrentIndex(0)
        self.salary_notes.clear()

    def edit_record(self, record_id, record_type):
        # Placeholder – controller will handle edit logic
        QMessageBox.information(self, "Edit", f"Edit {record_type} ID {record_id}")

    def delete_record(self, record_id, record_type):
        reply = QMessageBox.question(self, "Confirm Delete", f"Delete this {record_type}?\nکیا آپ حذف کرنا چاہتے ہیں؟",
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            if record_type == "expense":
                self.expense_deleted.emit(record_id)
            else:
                self.salary_deleted.emit(record_id)

    # ------------------------------------------------------------
    # Dark Mode Toggle
    # ------------------------------------------------------------
    def toggle_theme(self):
        if self.current_theme == 'light':
            self.current_theme = 'dark'
            self.theme_toggle_btn.setText("☀️ Light Mode")
        else:
            self.current_theme = 'light'
            self.theme_toggle_btn.setText("🌙 Dark Mode")
        self._apply_theme()

    def _apply_theme(self):
        if self.current_theme == 'dark':
            self.setStyleSheet(self._dark_css())
        else:
            self.setStyleSheet("")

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
        QLabel{color:#f0f0f0;}
        QTableWidgetItem{color:#f0f0f0;}
        """

    # ------------------------------------------------------------
    # Controller binding
    # ------------------------------------------------------------
    def bind_controller(self, controller):
        self.add_expense_btn.clicked.connect(lambda: controller.add_expense(self.get_expense_data()))
        self.clear_expense_btn.clicked.connect(self.clear_expense_form)
        self.add_salary_btn.clicked.connect(lambda: controller.add_salary(self.get_salary_data()))
        self.clear_salary_btn.clicked.connect(self.clear_salary_form)
        self.filter_expenses_btn.clicked.connect(lambda: controller.filter_expenses(
            self.expense_date_from.date().toString("yyyy-MM-dd"),
            self.expense_date_to.date().toString("yyyy-MM-dd"),
            self.expense_filter_category.currentText()))
        self.filter_salary_btn.clicked.connect(lambda: controller.filter_salaries(
            self.salary_date_from.date().toString("yyyy-MM-dd"),
            self.salary_date_to.date().toString("yyyy-MM-dd"),
            self.salary_filter_employee.text()))
        self.export_expenses_btn.clicked.connect(lambda: self.export_requested.emit("expenses"))
        self.export_salaries_btn.clicked.connect(lambda: self.export_requested.emit("salaries"))
        self.print_btn.clicked.connect(lambda: self.print_requested.emit("all"))
        self.refresh_btn.clicked.connect(self.refresh_requested.emit)
        self.request_employee_salary.connect(controller.fetch_employee_salary)