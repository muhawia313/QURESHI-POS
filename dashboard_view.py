# views/dashboard_view.py - Dashboard with KPIs, Charts, and Reports
"""
Complete Dashboard View with:
- KPI Cards (Today, Week, Month sales, Credit outstanding, Stock value, Expenses)
- Charts (Bar, Pie, Line using QtCharts)
- Recent Activities (Recent bills, Low stock alerts, Pending credits)
- Quick action buttons
- Date range filter
- Bilingual labels (English/Urdu), larger font, balanced layout
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QGroupBox,
    QLabel, QPushButton, QFrame, QScrollArea, QComboBox, QDateEdit,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
    QMessageBox
)
import os

from PySide6.QtCore import Qt, QDate, Signal, QSize
from PySide6.QtGui import QFont, QColor, QIcon

# Try to import QtCharts for professional graphs
try:
    from PySide6.QtCharts import QChart, QChartView, QBarSeries, QBarSet, QBarCategoryAxis, QPieSeries, QLineSeries, QValueAxis
    from PySide6.QtGui import QPainter
    QTCHARTS_AVAILABLE = True
except ImportError:
    QTCHARTS_AVAILABLE = False
    print("Warning: PySide6.QtCharts not available. Charts will be placeholders.")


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


class DashboardView(QWidget):
    """Main dashboard view with KPIs, charts, and recent activities."""

    # Signals for controller
    refresh_requested = Signal()
    date_filter_changed = Signal(str, str)  # from_date, to_date
    quick_action = Signal(str)  # e.g., "new_bill", "add_product", "print_report", "collect_credit"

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
        title = QLabel("📊 Dashboard / رپورٹس")
        title.setFont(QFont("Segoe UI", 16, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title)

        # Date Filter Row
        filter_widget = self.create_filter_row()
        main_layout.addWidget(filter_widget)

        # Scroll area for dashboard content
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)

        # KPI Cards (row of cards)
        scroll_layout.addWidget(self.create_kpi_cards())

        # Charts Row (Bar + Pie + Line)
        scroll_layout.addWidget(self.create_charts_row())

        # Recent Activities (split into three columns)
        scroll_layout.addWidget(self.create_recent_activities())

        # Quick Action Buttons
        scroll_layout.addWidget(self.create_quick_actions())

        scroll.setWidget(scroll_content)
        main_layout.addWidget(scroll)

    # ------------------------------------------------------------------
    # Filter Row (Date Range)
    # ------------------------------------------------------------------
    def create_filter_row(self):
        widget = QFrame()
        widget.setFrameShape(QFrame.StyledPanel)
        layout = QHBoxLayout(widget)

        layout.addWidget(QLabel("📅 Date Range / تاریخ کی حد:"))
        self.date_from = QDateEdit()
        self.date_from.setCalendarPopup(True)
        self.date_from.setDate(QDate.currentDate().addDays(-30))
        self.date_from.setDisplayFormat("dd/MM/yyyy")
        layout.addWidget(self.date_from)

        layout.addWidget(QLabel("To / تا:"))
        self.date_to = QDateEdit()
        self.date_to.setCalendarPopup(True)
        self.date_to.setDate(QDate.currentDate())
        self.date_to.setDisplayFormat("dd/MM/yyyy")
        layout.addWidget(self.date_to)

        self.filter_btn = QPushButton("🔄 Apply Filter / لاگو کریں")
        self.filter_btn.setIcon(_ico('search.svg'))
        self.filter_btn.setIconSize(QSize(18, 18))
        self.filter_btn.setToolTip('Apply Filter / فلٹر لاگو کریں')
        layout.addWidget(self.filter_btn)

        layout.addStretch()
        return widget

    # ------------------------------------------------------------------
    # KPI Cards (6 cards in a row)
    # ------------------------------------------------------------------
    def create_kpi_cards(self):
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setSpacing(15)

        # Card 1: Today's Sales
        self.today_sales_card = self._create_kpi_card(
            "💰 Today's Sales / آج کی فروخت",
            "Rs. 0.00",
            "📈 +0%",
            "#2ecc71"
        )
        layout.addWidget(self.today_sales_card)

        # Card 2: This Week Sales
        self.week_sales_card = self._create_kpi_card(
            "📅 This Week / اس ہفتہ",
            "Rs. 0.00",
            "📊",
            "#3498db"
        )
        layout.addWidget(self.week_sales_card)

        # Card 3: This Month Sales
        self.month_sales_card = self._create_kpi_card(
            "📆 This Month / اس مہینہ",
            "Rs. 0.00",
            "📈",
            "#9b59b6"
        )
        layout.addWidget(self.month_sales_card)

        # Card 4: Credit Outstanding
        self.credit_outstanding_card = self._create_kpi_card(
            "📝 Credit Outstanding / بقایا ادھار",
            "Rs. 0.00",
            "⚠️",
            "#e74c3c"
        )
        layout.addWidget(self.credit_outstanding_card)

        # Card 5: Stock Value
        self.stock_value_card = self._create_kpi_card(
            "📦 Stock Value / اسٹاک ویلیو",
            "Rs. 0.00",
            "📦",
            "#f39c12"
        )
        layout.addWidget(self.stock_value_card)

        # Card 6: Monthly Expenses
        self.expenses_card = self._create_kpi_card(
            "💰 Expenses (Month) / اخراجات",
            "Rs. 0.00",
            "📉",
            "#e67e22"
        )
        layout.addWidget(self.expenses_card)

        return widget

    def _create_kpi_card(self, title, value, trend, color):
        card = QFrame()
        card.setFrameShape(QFrame.StyledPanel)
        card.setStyleSheet(f"""
            QFrame {{
                background-color: {color};
                border-radius: 10px;
                color: white;
                padding: 10px;
            }}
        """)
        layout = QVBoxLayout(card)
        title_label = QLabel(title)
        title_label.setFont(QFont("Segoe UI", 10))
        title_label.setAlignment(Qt.AlignCenter)
        value_label = QLabel(value)
        value_label.setFont(QFont("Segoe UI", 14, QFont.Bold))
        value_label.setAlignment(Qt.AlignCenter)
        trend_label = QLabel(trend)
        trend_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        layout.addWidget(value_label)
        layout.addWidget(trend_label)
        # Store references for updating later
        setattr(self, f"kpi_{title.split('/')[0].strip().replace(' ', '_')}_value", value_label)
        return card

    # ------------------------------------------------------------------
    # Charts Row (Bar, Pie, Line)
    # ------------------------------------------------------------------
    def create_charts_row(self):
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setSpacing(15)

        if QTCHARTS_AVAILABLE:
            # Bar Chart (Daily Sales)
            bar_chart = self._create_bar_chart()
            layout.addWidget(bar_chart)

            # Pie Chart (Top Products)
            pie_chart = self._create_pie_chart()
            layout.addWidget(pie_chart)

            # Line Chart (Monthly Trend)
            line_chart = self._create_line_chart()
            layout.addWidget(line_chart)
        else:
            # Placeholders
            for title in ["Daily Sales / روزانہ فروخت", "Top Products / بہترین مصنوعات", "Monthly Trend / ماہانہ رجحان"]:
                placeholder = QGroupBox(title)
                placeholder_layout = QVBoxLayout(placeholder)
                placeholder_layout.addWidget(QLabel("Chart will be displayed here\nچارٹ یہاں دکھائی دے گا"))
                layout.addWidget(placeholder)

        return widget

    def _create_bar_chart(self):
        chart = QChart()
        chart.setTitle("Daily Sales (Last 7 days) / روزانہ فروخت")
        chart.setAnimationOptions(QChart.SeriesAnimations)

        # Sample data (will be replaced by controller)
        bar_set = QBarSet("Sales (Rs.)")
        bar_set.append([1500, 2300, 1800, 3200, 4100, 2800, 3500])
        series = QBarSeries()
        series.append(bar_set)
        chart.addSeries(series)

        categories = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        axis_x = QBarCategoryAxis()
        axis_x.append(categories)
        chart.addAxis(axis_x, Qt.AlignBottom)
        series.attachAxis(axis_x)

        axis_y = QValueAxis()
        axis_y.setTitleText("Amount (Rs.)")
        chart.addAxis(axis_y, Qt.AlignLeft)
        series.attachAxis(axis_y)

        chart_view = QChartView(chart)
        chart_view.setRenderHint(QPainter.Antialiasing)
        chart_view.setMinimumHeight(250)
        return chart_view

    def _create_pie_chart(self):
        chart = QChart()
        chart.setTitle("Top Selling Products / بہترین مصنوعات")
        chart.setAnimationOptions(QChart.SeriesAnimations)

        series = QPieSeries()
        series.append("Product A", 35)
        series.append("Product B", 25)
        series.append("Product C", 20)
        series.append("Others", 20)
        series.setLabelsVisible(True)
        chart.addSeries(series)

        chart_view = QChartView(chart)
        chart_view.setRenderHint(QPainter.Antialiasing)
        chart_view.setMinimumHeight(250)
        return chart_view

    def _create_line_chart(self):
        chart = QChart()
        chart.setTitle("Monthly Sales Trend / ماہانہ فروخت کا رجحان")
        chart.setAnimationOptions(QChart.SeriesAnimations)

        series = QLineSeries()
        series.setName("Sales (Rs.)")
        series.append(0, 45000)
        series.append(1, 52000)
        series.append(2, 48000)
        series.append(3, 61000)
        series.append(4, 58000)
        series.append(5, 72000)
        chart.addSeries(series)

        axis_x = QValueAxis()
        axis_x.setTitleText("Months")
        axis_x.setTickCount(6)
        chart.addAxis(axis_x, Qt.AlignBottom)
        series.attachAxis(axis_x)

        axis_y = QValueAxis()
        axis_y.setTitleText("Amount (Rs.)")
        chart.addAxis(axis_y, Qt.AlignLeft)
        series.attachAxis(axis_y)

        chart_view = QChartView(chart)
        chart_view.setRenderHint(QPainter.Antialiasing)
        chart_view.setMinimumHeight(250)
        return chart_view

    # ------------------------------------------------------------------
    # Recent Activities (3 columns: Recent Bills, Low Stock, Pending Credits)
    # ------------------------------------------------------------------
    def create_recent_activities(self):
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setSpacing(15)

        # Recent Bills
        recent_bills_group = QGroupBox("📋 Recent Bills / حالیہ بل")
        recent_bills_layout = QVBoxLayout(recent_bills_group)
        self.recent_bills_table = QTableWidget()
        self.recent_bills_table.setColumnCount(3)
        self.recent_bills_table.setHorizontalHeaderLabels(["Bill No", "Date", "Amount"])
        self.recent_bills_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.recent_bills_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.recent_bills_table.setMaximumHeight(200)
        recent_bills_layout.addWidget(self.recent_bills_table)
        layout.addWidget(recent_bills_group)

        # Low Stock Alerts
        low_stock_group = QGroupBox("⚠️ Low Stock Alerts / کم اسٹاک الرٹس")
        low_stock_layout = QVBoxLayout(low_stock_group)
        self.low_stock_table = QTableWidget()
        self.low_stock_table.setColumnCount(3)
        self.low_stock_table.setHorizontalHeaderLabels(["Product", "Stock", "Threshold"])
        self.low_stock_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.low_stock_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.low_stock_table.setMaximumHeight(200)
        low_stock_layout.addWidget(self.low_stock_table)
        layout.addWidget(low_stock_group)

        # Pending Credits
        pending_credit_group = QGroupBox("📝 Pending Credits / واجب الادا ادھار")
        pending_credit_layout = QVBoxLayout(pending_credit_group)
        self.pending_credit_table = QTableWidget()
        self.pending_credit_table.setColumnCount(3)
        self.pending_credit_table.setHorizontalHeaderLabels(["Customer", "Amount", "Due Date"])
        self.pending_credit_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.pending_credit_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.pending_credit_table.setMaximumHeight(200)
        pending_credit_layout.addWidget(self.pending_credit_table)
        layout.addWidget(pending_credit_group)

        return widget

    # ------------------------------------------------------------------
    # Quick Action Buttons
    # ------------------------------------------------------------------
    def create_quick_actions(self):
        group = QGroupBox("⚡ Quick Actions / فوری کارروائیاں")
        layout = QHBoxLayout(group)
        layout.setSpacing(15)

        btn_new_bill = QPushButton("🛒 New Bill / نیا بل")
        btn_new_bill.setIcon(_ico('sales.svg'))
        btn_new_bill.setIconSize(QSize(18, 18))
        btn_new_bill.setToolTip('Create New Bill / نیا بل بنائیں')

        btn_new_product = QPushButton("➕ Add Product / نیا پروڈکٹ")
        btn_new_product.setIcon(_ico('add.svg'))
        btn_new_product.setIconSize(QSize(18, 18))
        btn_new_product.setToolTip('Add New Product / نیا پروڈکٹ شامل کریں')

        btn_print_report = QPushButton("🖨️ Print Report / رپورٹ پرنٹ")
        btn_print_report.setIcon(_ico('print.svg'))
        btn_print_report.setIconSize(QSize(18, 18))
        btn_print_report.setToolTip('Print Dashboard Report / ڈیش بورڈ رپورٹ پرنٹ کریں')

        btn_collect_credit = QPushButton("💰 Collect Credit / ادھار وصول")
        btn_collect_credit.setIcon(_ico('sales.svg'))
        btn_collect_credit.setIconSize(QSize(18, 18))
        btn_collect_credit.setToolTip('Collect Outstanding Credit / بقایا ادھار وصول کریں')

        btn_new_bill.clicked.connect(lambda: self.quick_action.emit("new_bill"))
        btn_new_product.clicked.connect(lambda: self.quick_action.emit("add_product"))
        btn_print_report.clicked.connect(lambda: self.quick_action.emit("print_report"))
        btn_collect_credit.clicked.connect(lambda: self.quick_action.emit("collect_credit"))

        layout.addWidget(btn_new_bill)
        layout.addWidget(btn_new_product)
        layout.addWidget(btn_print_report)
        layout.addWidget(btn_collect_credit)

        return group

    # ------------------------------------------------------------------
    # Helper methods to update UI with real data (called by controller)
    # ------------------------------------------------------------------
    def update_kpi(self, kpi_name, value_str):
        """Update a KPI card value."""
        if hasattr(self, f"kpi_{kpi_name}_value"):
            getattr(self, f"kpi_{kpi_name}_value").setText(value_str)

    def set_recent_bills(self, bills_list):
        self.recent_bills_table.setRowCount(len(bills_list))
        for row, bill in enumerate(bills_list):
            self.recent_bills_table.setItem(row, 0, QTableWidgetItem(str(bill.get("bill_no", ""))))
            self.recent_bills_table.setItem(row, 1, QTableWidgetItem(bill.get("date", "")))
            self.recent_bills_table.setItem(row, 2, QTableWidgetItem(f"Rs. {bill.get('amount', 0):.2f}"))

    def set_low_stock_items(self, stock_list):
        self.low_stock_table.setRowCount(len(stock_list))
        for row, item in enumerate(stock_list):
            self.low_stock_table.setItem(row, 0, QTableWidgetItem(item.get("product", "")))
            self.low_stock_table.setItem(row, 1, QTableWidgetItem(str(item.get("stock", 0))))
            self.low_stock_table.setItem(row, 2, QTableWidgetItem(str(item.get("threshold", 0))))
            # Color the stock cell red if below threshold
            if item.get("stock", 0) <= item.get("threshold", 0):
                self.low_stock_table.item(row, 1).setForeground(QColor("red"))

    def set_pending_credits(self, credits_list):
        self.pending_credit_table.setRowCount(len(credits_list))
        for row, cred in enumerate(credits_list):
            self.pending_credit_table.setItem(row, 0, QTableWidgetItem(cred.get("customer", "")))
            self.pending_credit_table.setItem(row, 1, QTableWidgetItem(f"Rs. {cred.get('balance', 0):.2f}"))
            self.pending_credit_table.setItem(row, 2, QTableWidgetItem(cred.get("due_date", "")))
            # Color red if overdue
            if cred.get("overdue", False):
                self.pending_credit_table.item(row, 2).setForeground(QColor("red"))

    def refresh_charts(self, daily_data, top_products, monthly_data):
        """Update charts with new data (to be implemented by controller)."""
        # This method will be called by controller to refresh charts dynamically
        pass