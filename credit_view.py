# views/credit_view.py - Credit / Debt Management Tab (Full UI)
"""
Credit Management View with:
- Auto-sync from POS billing (to be connected via controller)
- Manual credit entry (customer name, ID, photo, phone, address, amount, dates)
- Search by name, phone, ID
- Table of all credit records with status
- Outstanding balance display (large font, centered)
- Partial payment recording
- Delete credit record
- Payment history dialog
- Export to Excel and Print buttons
- Filter by status (Pending, Partial, Paid, Overdue)
- Bilingual labels (English/Urdu), larger font, balanced layout
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QGroupBox,
    QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QSpinBox, QDoubleSpinBox, QComboBox, QDateEdit,
    QDialog, QFormLayout, QDialogButtonBox, QScrollArea, QSplitter,
    QFrame, QMessageBox, QFileDialog, QTextEdit, QAbstractItemView
)
from PySide6.QtCore import Qt, QDate, Signal, QDateTime
from PySide6.QtGui import QFont, QIcon, QPixmap, QColor


class CreditView(QWidget):
    """Main credit management view with full UI components."""

    # Signals for later controller binding
    credit_added = Signal(dict)
    payment_recorded = Signal(dict)
    credit_deleted = Signal(int)  # credit_id
    credit_updated = Signal(dict)
    search_credits = Signal(str, str)  # search_type, value
    filter_changed = Signal(str)  # status filter
    export_credits = Signal()
    print_credits = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        self.setup_fonts()

    def setup_fonts(self):
        """Set slightly larger default font for better readability."""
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
        title = QLabel("📝 Credit Management / ادھار مینجمنٹ")
        title.setFont(QFont("Segoe UI", 14, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title)

        # Outstanding Balance Display (large, centered)
        self.outstanding_widget = self.create_outstanding_display()
        main_layout.addWidget(self.outstanding_widget)

        # Main splitter: left form, right list
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(self.create_form_panel())
        splitter.addWidget(self.create_list_panel())
        splitter.setSizes([400, 600])
        main_layout.addWidget(splitter)

        # Bottom: Partial payment section + action buttons
        bottom_layout = QHBoxLayout()
        bottom_layout.addWidget(self.create_payment_section())
        bottom_layout.addWidget(self.create_action_buttons())
        main_layout.addLayout(bottom_layout)

    # ------------------------------------------------------------------
    # Outstanding Balance Display (Large Font, Centered)
    # ------------------------------------------------------------------
    def create_outstanding_display(self):
        widget = QFrame()
        widget.setFrameShape(QFrame.StyledPanel)
        widget.setStyleSheet("QFrame { background-color: #f0f0f0; border-radius: 8px; }")
        layout = QHBoxLayout(widget)

        self.total_outstanding_label = QLabel("Total Outstanding / کل بقایا: Rs. 0.00")
        self.total_outstanding_label.setFont(QFont("Segoe UI", 16, QFont.Bold))
        self.total_outstanding_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.total_outstanding_label)

        return widget

    # ------------------------------------------------------------------
    # Left Panel: Manual Credit Entry Form
    # ------------------------------------------------------------------
    def create_form_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        form_widget = QWidget()
        form_layout = QFormLayout(form_widget)
        form_layout.setVerticalSpacing(12)
        form_layout.setLabelAlignment(Qt.AlignRight)

        # Customer Name (required)
        self.customer_name = QLineEdit()
        self.customer_name.setPlaceholderText("Full name / پورا نام")
        form_layout.addRow("👤 Customer Name / نام:", self.customer_name)

        # ID Card Number (optional)
        self.id_card = QLineEdit()
        self.id_card.setPlaceholderText("CNIC / ID card number")
        form_layout.addRow("🆔 ID Card No / شناختی کارڈ نمبر:", self.id_card)

        # ID Card Photo (optional)
        photo_layout = QHBoxLayout()
        self.id_photo_path = QLineEdit()
        self.id_photo_path.setReadOnly(True)
        self.id_photo_path.setPlaceholderText("No photo selected")
        self.upload_photo_btn = QPushButton("📸 Upload Photo")
        photo_layout.addWidget(self.id_photo_path)
        photo_layout.addWidget(self.upload_photo_btn)
        form_layout.addRow("📷 ID Photo / تصویر:", photo_layout)

        # Phone Number (optional)
        self.phone = QLineEdit()
        self.phone.setPlaceholderText("Phone number")
        form_layout.addRow("📞 Phone / فون:", self.phone)

        # Address (optional)
        self.address = QLineEdit()
        self.address.setPlaceholderText("Address / پتہ")
        form_layout.addRow("🏠 Address / پتہ:", self.address)

        # Amount Taken (required)
        self.amount_taken = QDoubleSpinBox()
        self.amount_taken.setRange(0, 99999999)
        self.amount_taken.setPrefix("Rs. ")
        self.amount_taken.setValue(0)
        form_layout.addRow("💰 Amount Taken / لی گئی رقم:", self.amount_taken)

        # Date Taken (auto, but editable)
        self.date_taken = QDateEdit()
        self.date_taken.setCalendarPopup(True)
        self.date_taken.setDate(QDate.currentDate())
        self.date_taken.setDisplayFormat("dd/MM/yyyy")
        form_layout.addRow("📅 Date Taken / تاریخ (لی):", self.date_taken)

        # Due Date (required)
        self.due_date = QDateEdit()
        self.due_date.setCalendarPopup(True)
        self.due_date.setDate(QDate.currentDate().addDays(30))
        self.due_date.setDisplayFormat("dd/MM/yyyy")
        form_layout.addRow("⚠️ Due Date / واپسی کی تاریخ:", self.due_date)

        # Notes (optional)
        self.notes = QTextEdit()
        self.notes.setMaximumHeight(60)
        form_layout.addRow("📝 Notes / نوٹس:", self.notes)

        # Form buttons (Save, Clear)
        btn_layout = QHBoxLayout()
        self.save_credit_btn = QPushButton("💾 Save Credit / ادھار محفوظ کریں")
        self.clear_form_btn = QPushButton("🗑️ Clear Form / فارم صاف کریں")
        btn_layout.addWidget(self.save_credit_btn)
        btn_layout.addWidget(self.clear_form_btn)
        form_layout.addRow(btn_layout)

        scroll.setWidget(form_widget)
        layout.addWidget(scroll)
        return panel

    # ------------------------------------------------------------------
    # Right Panel: Search, Filter, and Credits Table
    # ------------------------------------------------------------------
    def create_list_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)

        # Search and Filter row
        search_group = QGroupBox("🔍 Search & Filter / تلاش اور فلٹر")
        search_layout = QGridLayout(search_group)

        search_layout.addWidget(QLabel("🔤 Name:"), 0, 0)
        self.search_name = QLineEdit()
        self.search_name.setPlaceholderText("Customer name")
        search_layout.addWidget(self.search_name, 0, 1)

        search_layout.addWidget(QLabel("📞 Phone:"), 1, 0)
        self.search_phone = QLineEdit()
        self.search_phone.setPlaceholderText("Phone number")
        search_layout.addWidget(self.search_phone, 1, 1)

        search_layout.addWidget(QLabel("🆔 ID:"), 2, 0)
        self.search_id = QLineEdit()
        self.search_id.setPlaceholderText("ID card number")
        search_layout.addWidget(self.search_id, 2, 1)

        search_layout.addWidget(QLabel("📊 Status:"), 3, 0)
        self.status_filter = QComboBox()
        self.status_filter.addItems(["All / سب", "Pending / بقایا", "Partial / جزوی", "Paid / ادا شدہ", "Overdue / گزر چکی"])
        search_layout.addWidget(self.status_filter, 3, 1)

        self.search_btn = QPushButton("🔍 Search / تلاش کریں")
        self.reset_search_btn = QPushButton("🔄 Reset / ری سیٹ")
        search_layout.addWidget(self.search_btn, 4, 0)
        search_layout.addWidget(self.reset_search_btn, 4, 1)

        layout.addWidget(search_group)

        # Credits Table
        table_group = QGroupBox("📋 Credits List / ادھار کی فہرست")
        table_layout = QVBoxLayout(table_group)
        self.credits_table = QTableWidget()
        self.credits_table.setColumnCount(8)
        self.credits_table.setHorizontalHeaderLabels([
            "ID", "Name / نام", "Phone / فون", "Amount / رقم",
            "Paid / ادا", "Balance / بقیہ", "Due Date", "Actions"
        ])
        self.credits_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.credits_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.credits_table.setAlternatingRowColors(True)
        self.credits_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table_layout.addWidget(self.credits_table)
        layout.addWidget(table_group)

        return panel

    # ------------------------------------------------------------------
    # Bottom Left: Partial Payment Section
    # ------------------------------------------------------------------
    def create_payment_section(self):
        group = QGroupBox("💰 Record Payment / ادائیگی ریکارڈ کریں")
        layout = QFormLayout(group)
        layout.setLabelAlignment(Qt.AlignRight)

        self.payment_credit_id = QSpinBox()
        self.payment_credit_id.setRange(0, 999999)
        self.payment_credit_id.setToolTip("Credit ID / ادھار نمبر")
        # QSpinBox has no setPlaceholderText, use setToolTip or setSpecialValueText
        self.payment_credit_id.setSpecialValueText("Enter ID")
        layout.addRow("Credit ID / ادھار نمبر:", self.payment_credit_id)

        self.payment_amount = QDoubleSpinBox()
        self.payment_amount.setRange(0, 99999999)
        self.payment_amount.setPrefix("Rs. ")
        layout.addRow("Amount Paid / ادا کردہ رقم:", self.payment_amount)

        self.payment_date = QDateEdit()
        self.payment_date.setCalendarPopup(True)
        self.payment_date.setDate(QDate.currentDate())
        self.payment_date.setDisplayFormat("dd/MM/yyyy")
        layout.addRow("Payment Date / تاریخ ادائیگی:", self.payment_date)

        self.payment_method = QComboBox()
        self.payment_method.addItems(["Cash / نقد", "EasyPaisa", "JazzCash", "Bank Transfer", "Other"])
        layout.addRow("Method / طریقہ:", self.payment_method)

        self.record_payment_btn = QPushButton("✅ Record Payment / ادائیگی محفوظ کریں")
        layout.addRow(self.record_payment_btn)

        return group

    # ------------------------------------------------------------------
    # Bottom Right: Action Buttons (Delete, History, Export, Print)
    # ------------------------------------------------------------------
    def create_action_buttons(self):
        group = QGroupBox("⚙️ Actions / کارروائیاں")
        layout = QVBoxLayout(group)

        self.delete_btn = QPushButton("🗑️ Delete Selected / منتخب حذف کریں")
        self.history_btn = QPushButton("📜 Payment History / ادائیگیوں کی تاریخ")
        self.export_btn = QPushButton("📄 Export to Excel / ایکسل میں محفوظ کریں")
        self.print_btn = QPushButton("🖨️ Print Report / رپورٹ پرنٹ کریں")
        self.refresh_btn = QPushButton("🔄 Refresh / ریفریش")

        layout.addWidget(self.delete_btn)
        layout.addWidget(self.history_btn)
        layout.addWidget(self.export_btn)
        layout.addWidget(self.print_btn)
        layout.addWidget(self.refresh_btn)

        return group

    # ------------------------------------------------------------------
    # Dialogs for Payment History and other actions (UI only)
    # ------------------------------------------------------------------
    def show_payment_history_dialog(self, credit_id=None):
        """Show payment history for a specific credit record."""
        dialog = QDialog(self)
        dialog.setWindowTitle("Payment History / ادائیگیوں کی تاریخ")
        dialog.setMinimumSize(600, 400)
        layout = QVBoxLayout(dialog)

        if credit_id is None:
            # Ask for credit ID if not provided
            id_input = QSpinBox()
            id_input.setRange(0, 999999)
            id_input.setSpecialValueText("Enter Credit ID")
            layout.addWidget(QLabel("Credit ID / ادھار نمبر:"))
            layout.addWidget(id_input)
            btn_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
            layout.addWidget(btn_box)
            # We need to handle dialog exec differently because we are already in a dialog
            # For simplicity, we just accept and continue
            if btn_box.exec() != QDialogButtonBox.Ok:
                return
            credit_id = id_input.value()

        # Create a dummy history table (will be populated by controller)
        history_table = QTableWidget()
        history_table.setColumnCount(5)
        history_table.setHorizontalHeaderLabels(["Date", "Amount", "Method", "Notes", "User"])
        layout.addWidget(history_table)

        close_btn = QPushButton("Close / بند کریں")
        close_btn.clicked.connect(dialog.accept)
        layout.addWidget(close_btn)

        dialog.exec()
        QMessageBox.information(self, "Info", f"Showing history for Credit ID {credit_id} (UI only)")

    def show_export_dialog(self):
        file_path, _ = QFileDialog.getSaveFileName(self, "Export Credits", "credits.xlsx", "Excel Files (*.xlsx)")
        if file_path:
            self.export_credits.emit()
            QMessageBox.information(self, "Info", f"Exporting to {file_path} (UI only)")

    def show_print_dialog(self):
        self.print_credits.emit()
        QMessageBox.information(self, "Info", "Printing credit report (UI only)")

    def show_photo_upload(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Select ID Photo", "", "Images (*.png *.jpg *.jpeg)")
        if file_path:
            self.id_photo_path.setText(file_path)
            QMessageBox.information(self, "Info", f"Photo selected: {file_path} (UI only)")

    # ------------------------------------------------------------------
    # Helper: Update table with credit data (will be called by controller)
    # ------------------------------------------------------------------
    def set_credits_table(self, credits):
        """Populate table with list of credit records."""
        self.credits_table.setRowCount(len(credits))
        for row, cred in enumerate(credits):
            self.credits_table.setItem(row, 0, QTableWidgetItem(str(cred.get("id", ""))))
            self.credits_table.setItem(row, 1, QTableWidgetItem(cred.get("customer_name", "")))
            self.credits_table.setItem(row, 2, QTableWidgetItem(cred.get("phone", "")))
            self.credits_table.setItem(row, 3, QTableWidgetItem(f"{cred.get('amount_taken', 0):.2f}"))
            self.credits_table.setItem(row, 4, QTableWidgetItem(f"{cred.get('amount_paid', 0):.2f}"))
            balance = cred.get('amount_taken', 0) - cred.get('amount_paid', 0)
            balance_item = QTableWidgetItem(f"{balance:.2f}")
            # Color red if balance > 0 and overdue
            due_date = cred.get('due_date')
            if due_date and balance > 0:
                if isinstance(due_date, str):
                    from datetime import datetime
                    due_date_obj = datetime.strptime(due_date, "%d/%m/%Y").date()
                else:
                    due_date_obj = due_date
                if due_date_obj < QDate.currentDate().toPython():
                    balance_item.setForeground(QColor("red"))
            self.credits_table.setItem(row, 5, balance_item)
            due_date_str = cred.get("due_date", "")
            due_item = QTableWidgetItem(str(due_date_str))
            if due_date_str and balance > 0:
                # Simplified check: just compare string (better to use date objects)
                pass
            self.credits_table.setItem(row, 6, due_item)

            # Action buttons (view history, edit, delete)
            widget = QWidget()
            hbox = QHBoxLayout(widget)
            hbox.setContentsMargins(0, 0, 0, 0)
            history_btn = QPushButton("📜")
            history_btn.setToolTip("Payment History")
            history_btn.clicked.connect(lambda ch, rid=cred.get("id"): self.show_payment_history_dialog(rid))
            edit_btn = QPushButton("✏️")
            edit_btn.setToolTip("Edit / ترمیم")
            del_btn = QPushButton("🗑️")
            del_btn.setToolTip("Delete / حذف")
            del_btn.clicked.connect(lambda ch, rid=cred.get("id"): self.credit_deleted.emit(rid))
            hbox.addWidget(history_btn)
            hbox.addWidget(edit_btn)
            hbox.addWidget(del_btn)
            self.credits_table.setCellWidget(row, 7, widget)

    def update_outstanding(self, total):
        self.total_outstanding_label.setText(f"Total Outstanding / کل بقایا: Rs. {total:.2f}")

    def clear_form(self):
        self.customer_name.clear()
        self.id_card.clear()
        self.id_photo_path.clear()
        self.phone.clear()
        self.address.clear()
        self.amount_taken.setValue(0)
        self.date_taken.setDate(QDate.currentDate())
        self.due_date.setDate(QDate.currentDate().addDays(30))
        self.notes.clear()