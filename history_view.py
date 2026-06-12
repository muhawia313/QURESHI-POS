# views/history_view.py - Central History / Transaction Log
"""
Complete History View with:
- Tabs for Sales, Credit, Stock, Expense history
- Search by name, ID, phone number
- Date range filter
- Each record with View Details, Print, Delete buttons
- Export to Excel/PDF, Print Report
- Bilingual labels (English/Urdu), larger font, balanced layout
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QGroupBox,
    QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QComboBox, QDateEdit, QTabWidget, QSplitter,
    QFrame, QMessageBox, QFileDialog, QAbstractItemView
)
import os

from PySide6.QtCore import Qt, QDate, Signal, QSize
from PySide6.QtGui import QFont, QColor, QIcon


def _ico(name: str) -> QIcon:
    base = os.path.dirname(os.path.abspath(__file__))
    b2 = os.path.dirname(base)
    stem, _ = os.path.splitext(name)
    candidates = [stem + '.svg', stem + '.png', name]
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


class HistoryView(QWidget):
    """Main history view showing all transaction logs."""

    # Signals for controller
    search_requested = Signal(dict)
    view_details = Signal(int, str)  # record_id, record_type
    print_record = Signal(int, str)
    delete_record = Signal(int, str)
    export_data = Signal(str, str)  # file_path, data_type
    print_report = Signal(dict)  # filters
    refresh_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        self.setup_fonts()

    def setup_fonts(self):
        font = QFont("Segoe UI", 11)
        self.setFont(font)

    # ------------------------------------------------------------------
    # Main UI Setup
    # ------------------------------------------------------------------
    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(12)

        # Title
        title = QLabel("📜 History / تاریخچہ")
        title.setFont(QFont("Segoe UI", 14, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title)

        # Top: Date Range and Search
        top_panel = self.create_search_panel()
        main_layout.addWidget(top_panel)

        # Tab widget for different history types
        self.tab_widget = QTabWidget()
        self.tab_widget.addTab(self.create_sales_tab(), "📋 Sales / فروخت")
        self.tab_widget.addTab(self.create_credit_tab(), "📝 Credit / ادھار")
        self.tab_widget.addTab(self.create_stock_tab(), "📦 Stock / اسٹاک")
        self.tab_widget.addTab(self.create_expense_tab(), "💰 Expense / اخراجات")
        main_layout.addWidget(self.tab_widget)

        # Bottom action bar
        bottom_bar = self.create_bottom_bar()
        main_layout.addWidget(bottom_bar)

    # ------------------------------------------------------------------
    # Top Search Panel (Date Range + Search)
    # ------------------------------------------------------------------
    def create_search_panel(self):
        group = QGroupBox("🔍 Search & Filter / تلاش اور فلٹر")
        layout = QGridLayout(group)
        layout.setVerticalSpacing(10)

        # Date Range
        layout.addWidget(QLabel("📅 From / سے:"), 0, 0)
        self.date_from = QDateEdit()
        self.date_from.setCalendarPopup(True)
        self.date_from.setDate(QDate.currentDate().addDays(-30))
        self.date_from.setDisplayFormat("dd/MM/yyyy")
        layout.addWidget(self.date_from, 0, 1)

        layout.addWidget(QLabel("To / تک:"), 0, 2)
        self.date_to = QDateEdit()
        self.date_to.setCalendarPopup(True)
        self.date_to.setDate(QDate.currentDate())
        self.date_to.setDisplayFormat("dd/MM/yyyy")
        layout.addWidget(self.date_to, 0, 3)

        # Search by Name, ID, Phone
        layout.addWidget(QLabel("🔤 Name / نام:"), 1, 0)
        self.search_name = QLineEdit()
        self.search_name.setPlaceholderText("Customer / Supplier name")
        layout.addWidget(self.search_name, 1, 1)

        layout.addWidget(QLabel("🆔 ID Card / شناختی کارڈ:"), 1, 2)
        self.search_id = QLineEdit()
        self.search_id.setPlaceholderText("CNIC / ID number")
        layout.addWidget(self.search_id, 1, 3)

        layout.addWidget(QLabel("📞 Phone / فون:"), 2, 0)
        self.search_phone = QLineEdit()
        self.search_phone.setPlaceholderText("Phone number")
        layout.addWidget(self.search_phone, 2, 1)

        # Search Button
        self.search_btn = QPushButton("🔍 Search / تلاش کریں")
        self.reset_btn = QPushButton("🔄 Reset / ری سیٹ")
        layout.addWidget(self.search_btn, 2, 2)
        layout.addWidget(self.reset_btn, 2, 3)

        return group

    # ------------------------------------------------------------------
    # Sales Tab (Retail, Wholesale, Services bills)
    # ------------------------------------------------------------------
    def create_sales_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # Sub-filter for bill type
        filter_layout = QHBoxLayout()
        filter_layout.addWidget(QLabel("Bill Type / بل کی قسم:"))
        self.sales_type_filter = QComboBox()
        self.sales_type_filter.addItems(["All / سب", "Retail / پرچون", "Wholesale / ہول سیل", "Services / خدمات"])
        filter_layout.addWidget(self.sales_type_filter)
        filter_layout.addStretch()
        layout.addLayout(filter_layout)

        # Table
        self.sales_table = QTableWidget()
        self.sales_table.setColumnCount(7)
        self.sales_table.setHorizontalHeaderLabels([
            "Bill No", "Date", "Customer", "Type", "Amount", "Status", "Actions"
        ])
        self.sales_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.sales_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.sales_table.setAlternatingRowColors(True)
        self.sales_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        layout.addWidget(self.sales_table)

        return widget

    # ------------------------------------------------------------------
    # Credit Tab (Credit taken and payments)
    # ------------------------------------------------------------------
    def create_credit_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # Sub-filter for credit status
        filter_layout = QHBoxLayout()
        filter_layout.addWidget(QLabel("Status / حالت:"))
        self.credit_status_filter = QComboBox()
        self.credit_status_filter.addItems(["All / سب", "Pending / بقایا", "Partial / جزوی", "Paid / ادا شدہ"])
        filter_layout.addWidget(self.credit_status_filter)
        filter_layout.addStretch()
        layout.addLayout(filter_layout)

        # Table
        self.credit_table = QTableWidget()
        self.credit_table.setColumnCount(7)
        self.credit_table.setHorizontalHeaderLabels([
            "Credit ID", "Customer", "Amount", "Paid", "Balance", "Due Date", "Actions"
        ])
        self.credit_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.credit_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.credit_table.setAlternatingRowColors(True)
        layout.addWidget(self.credit_table)

        return widget

    # ------------------------------------------------------------------
    # Stock Tab (Stock in/out history)
    # ------------------------------------------------------------------
    def create_stock_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # Sub-filter for stock type
        filter_layout = QHBoxLayout()
        filter_layout.addWidget(QLabel("Transaction Type / قسم:"))
        self.stock_type_filter = QComboBox()
        self.stock_type_filter.addItems(["All / سب", "Purchase / خرید", "Sale / فروخت", "Return / واپسی", "Adjustment / ایڈجسٹمنٹ"])
        filter_layout.addWidget(self.stock_type_filter)
        filter_layout.addStretch()
        layout.addLayout(filter_layout)

        # Table
        self.stock_table = QTableWidget()
        self.stock_table.setColumnCount(6)
        self.stock_table.setHorizontalHeaderLabels([
            "Date", "Product", "Type", "Quantity", "User", "Actions"
        ])
        self.stock_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.stock_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.stock_table.setAlternatingRowColors(True)
        layout.addWidget(self.stock_table)

        return widget

    # ------------------------------------------------------------------
    # Expense Tab (Expenses history)
    # ------------------------------------------------------------------
    def create_expense_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # Sub-filter for expense category
        filter_layout = QHBoxLayout()
        filter_layout.addWidget(QLabel("Category / زمرہ:"))
        self.expense_category_filter = QComboBox()
        self.expense_category_filter.addItems(["All / سب", "Utility / بجلی پانی", "Rent / کرایہ", "Salary / تنخواہ", "Other / دیگر"])
        filter_layout.addWidget(self.expense_category_filter)
        filter_layout.addStretch()
        layout.addLayout(filter_layout)

        # Table
        self.expense_table = QTableWidget()
        self.expense_table.setColumnCount(6)
        self.expense_table.setHorizontalHeaderLabels([
            "Date", "Category", "Description", "Amount", "User", "Actions"
        ])
        self.expense_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.expense_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.expense_table.setAlternatingRowColors(True)
        layout.addWidget(self.expense_table)

        return widget

    # ------------------------------------------------------------------
    # Bottom Action Bar (Export, Print, Refresh)
    # ------------------------------------------------------------------
    def create_bottom_bar(self):
        bar = QFrame()
        bar.setFrameShape(QFrame.StyledPanel)
        layout = QHBoxLayout(bar)

        self.export_excel_btn = QPushButton("📄 Export to Excel / ایکسل میں محفوظ کریں")
        self.export_excel_btn.setIcon(_ico('export.svg'))
        self.export_excel_btn.setIconSize(QSize(18, 18))
        self.export_excel_btn.setToolTip('Export to Excel / ایکسل میں محفوظ کریں')

        self.export_pdf_btn = QPushButton("📑 Export to PDF / پی ڈی ایف میں محفوظ کریں")
        self.export_pdf_btn.setIcon(_ico('export.svg'))
        self.export_pdf_btn.setIconSize(QSize(18, 18))
        self.export_pdf_btn.setToolTip('Export to PDF / پی ڈی ایف میں محفوظ کریں')

        self.print_report_btn = QPushButton("🖨️ Print Report / رپورٹ پرنٹ کریں")
        self.print_report_btn.setIcon(_ico('print.svg'))
        self.print_report_btn.setIconSize(QSize(18, 18))
        self.print_report_btn.setToolTip('Print Report / رپورٹ پرنٹ کریں')

        self.refresh_btn = QPushButton("🔄 Refresh / ریفریش")
        self.refresh_btn.setIcon(_ico('refresh.svg'))
        self.refresh_btn.setIconSize(QSize(18, 18))
        self.refresh_btn.setToolTip('Refresh Data / ڈیٹا تازہ کریں')

        layout.addWidget(self.export_excel_btn)
        layout.addWidget(self.export_pdf_btn)
        layout.addWidget(self.print_report_btn)
        layout.addWidget(self.refresh_btn)

        return bar

    # ------------------------------------------------------------------
    # Helper: Populate tables (will be called by controller)
    # ------------------------------------------------------------------
    def set_sales_table(self, sales_list):
        """Populate sales table with list of sale records."""
        self.sales_table.setRowCount(len(sales_list))
        for row, sale in enumerate(sales_list):
            self.sales_table.setItem(row, 0, QTableWidgetItem(str(sale.get("bill_no", ""))))
            self.sales_table.setItem(row, 1, QTableWidgetItem(sale.get("date", "")))
            self.sales_table.setItem(row, 2, QTableWidgetItem(sale.get("customer", "")))
            self.sales_table.setItem(row, 3, QTableWidgetItem(sale.get("type", "")))
            self.sales_table.setItem(row, 4, QTableWidgetItem(f"{sale.get('amount', 0):.2f}"))
            status = sale.get("status", "")
            status_item = QTableWidgetItem(status)
            if status == "Paid":
                status_item.setForeground(QColor("green"))
            elif status == "Pending":
                status_item.setForeground(QColor("red"))
            elif status == "Partial":
                status_item.setForeground(QColor("orange"))
            self.sales_table.setItem(row, 5, status_item)
            # Action buttons
            self._add_action_buttons(self.sales_table, row, sale.get("id"), "sale")

    def set_credit_table(self, credit_list):
        self.credit_table.setRowCount(len(credit_list))
        for row, cred in enumerate(credit_list):
            self.credit_table.setItem(row, 0, QTableWidgetItem(str(cred.get("id", ""))))
            self.credit_table.setItem(row, 1, QTableWidgetItem(cred.get("customer", "")))
            self.credit_table.setItem(row, 2, QTableWidgetItem(f"{cred.get('amount', 0):.2f}"))
            self.credit_table.setItem(row, 3, QTableWidgetItem(f"{cred.get('paid', 0):.2f}"))
            balance = cred.get('amount', 0) - cred.get('paid', 0)
            balance_item = QTableWidgetItem(f"{balance:.2f}")
            if balance > 0:
                balance_item.setForeground(QColor("red"))
            self.credit_table.setItem(row, 4, balance_item)
            self.credit_table.setItem(row, 5, QTableWidgetItem(cred.get("due_date", "")))
            self._add_action_buttons(self.credit_table, row, cred.get("id"), "credit")

    def set_stock_table(self, stock_list):
        self.stock_table.setRowCount(len(stock_list))
        for row, stock in enumerate(stock_list):
            self.stock_table.setItem(row, 0, QTableWidgetItem(stock.get("date", "")))
            self.stock_table.setItem(row, 1, QTableWidgetItem(stock.get("product", "")))
            self.stock_table.setItem(row, 2, QTableWidgetItem(stock.get("type", "")))
            self.stock_table.setItem(row, 3, QTableWidgetItem(str(stock.get("quantity", 0))))
            self.stock_table.setItem(row, 4, QTableWidgetItem(stock.get("user", "")))
            self._add_action_buttons(self.stock_table, row, stock.get("id"), "stock")

    def set_expense_table(self, expense_list):
        self.expense_table.setRowCount(len(expense_list))
        for row, exp in enumerate(expense_list):
            self.expense_table.setItem(row, 0, QTableWidgetItem(exp.get("date", "")))
            self.expense_table.setItem(row, 1, QTableWidgetItem(exp.get("category", "")))
            self.expense_table.setItem(row, 2, QTableWidgetItem(exp.get("description", "")))
            self.expense_table.setItem(row, 3, QTableWidgetItem(f"{exp.get('amount', 0):.2f}"))
            self.expense_table.setItem(row, 4, QTableWidgetItem(exp.get("user", "")))
            self._add_action_buttons(self.expense_table, row, exp.get("id"), "expense")

    def _add_action_buttons(self, table, row, record_id, record_type):
        """Add View, Print, Delete buttons to a table row."""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        view_btn = QPushButton("👁️")
        view_btn.setToolTip("View Details / تفصیلات دیکھیں")
        view_btn.clicked.connect(lambda: self.view_details.emit(record_id, record_type))
        print_btn = QPushButton("🖨️")
        print_btn.setToolTip("Print / پرنٹ")
        print_btn.clicked.connect(lambda: self.print_record.emit(record_id, record_type))
        delete_btn = QPushButton("🗑️")
        delete_btn.setToolTip("Delete / حذف کریں")
        delete_btn.clicked.connect(lambda: self.delete_record.emit(record_id, record_type))
        layout.addWidget(view_btn)
        layout.addWidget(print_btn)
        layout.addWidget(delete_btn)
        table.setCellWidget(row, table.columnCount() - 1, widget)

    def get_search_filters(self):
        """Return current filters as dict for controller."""
        return {
            "date_from": self.date_from.date().toString("yyyy-MM-dd"),
            "date_to": self.date_to.date().toString("yyyy-MM-dd"),
            "name": self.search_name.text(),
            "id_card": self.search_id.text(),
            "phone": self.search_phone.text(),
            "sales_type": self.sales_type_filter.currentText(),
            "credit_status": self.credit_status_filter.currentText(),
            "stock_type": self.stock_type_filter.currentText(),
            "expense_category": self.expense_category_filter.currentText()
        }

    def clear_search(self):
        self.search_name.clear()
        self.search_id.clear()
        self.search_phone.clear()
        self.date_from.setDate(QDate.currentDate().addDays(-30))
        self.date_to.setDate(QDate.currentDate())