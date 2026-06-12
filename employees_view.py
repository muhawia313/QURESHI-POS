# views/employees_view.py - Complete Employee Management (Improved UI, larger fonts, compact layout)
"""
Employees Management View with:
- Personal, ID, Education, Employment tabs
- Save, Update, Cancel, Search (with autocomplete), Export, Import, Refresh
- Double-click to edit, delete confirmation
- Improved UI: reduced empty space, larger fonts, resizable splitter
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QGroupBox,
    QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QComboBox, QDateEdit, QTextEdit, QTabWidget,
    QFrame, QMessageBox, QFileDialog, QAbstractItemView, QDoubleSpinBox,
    QSplitter, QCompleter
)
from PySide6.QtCore import Qt, QDate, Signal, QSize
from PySide6.QtGui import QFont, QColor, QIcon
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


class EmployeesView(QWidget):
    """Main employee management view (fully functional)."""

    employee_added = Signal(dict)
    employee_updated = Signal(dict)
    employee_deleted = Signal(int)
    search_employees = Signal(str, str)
    export_requested = Signal()
    import_requested = Signal(str)
    refresh_requested = Signal()
    edit_requested = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_id = None
        self.all_names = []
        self.setup_ui()
        self.setup_fonts()

    def setup_fonts(self):
        font = QFont("Segoe UI", 12)  # <--- larger font
        self.setFont(font)

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(4, 4, 4, 4)   # <--- minimal margins
        main_layout.setSpacing(4)                   # <--- reduced spacing

        # Title - smaller top space
        title = QLabel("👥 Employees Management / ملازمین مینجمنٹ")
        title.setFont(QFont("Segoe UI", 13, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title)

        # Main splitter (already has arrow handle)
        splitter = QSplitter(Qt.Horizontal)
        splitter.setHandleWidth(8)                  # <--- thicker handle (arrow)
        splitter.addWidget(self.create_form_panel())
        splitter.addWidget(self.create_list_panel())
        splitter.setSizes([450, 550])               # <--- balanced initial sizes
        main_layout.addWidget(splitter, 1)          # <--- stretch factor 1

        # Bottom bar
        main_layout.addWidget(self.create_bottom_bar())

    # ------------------------------------------------------------------
    # Left Panel: Form (Tabs) - larger fields
    # ------------------------------------------------------------------
    def create_form_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        self.employee_tabs = QTabWidget()
        self.employee_tabs.setTabPosition(QTabWidget.North)
        self.employee_tabs.addTab(self.create_personal_tab(), "👤 Personal")
        self.employee_tabs.addTab(self.create_id_tab(), "🆔 ID")
        self.employee_tabs.addTab(self.create_education_tab(), "🎓 Education")
        self.employee_tabs.addTab(self.create_employment_tab(), "💼 Employment")
        layout.addWidget(self.employee_tabs, 1)

        # Buttons - larger
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(12)
        self.save_btn = QPushButton()
        self.save_btn.setIcon(_ico('save.svg'))
        self.save_btn.setIconSize(QSize(20, 20))
        self.save_btn.setFixedSize(36, 32)
        self.save_btn.setToolTip('Save / محفوظ کریں')
        self.save_btn.setStyleSheet('QPushButton{background:transparent;border:none;}QPushButton:hover{background:#e8f5e9;border-radius:4px;}')

        self.update_btn = QPushButton()
        self.update_btn.setIcon(_ico('edit.svg'))
        self.update_btn.setIconSize(QSize(20, 20))
        self.update_btn.setFixedSize(36, 32)
        self.update_btn.setToolTip('Update / ترمیم کریں')
        self.update_btn.setStyleSheet('QPushButton{background:transparent;border:none;}QPushButton:hover{background:#e3f2fd;border-radius:4px;}')

        self.cancel_btn = QPushButton()
        self.cancel_btn.setIcon(_ico('cancel.svg'))
        self.cancel_btn.setIconSize(QSize(20, 20))
        self.cancel_btn.setFixedSize(36, 32)
        self.cancel_btn.setToolTip('Cancel / منسوخ کریں')
        self.cancel_btn.setStyleSheet('QPushButton{background:transparent;border:none;}QPushButton:hover{background:#fdecea;border-radius:4px;}')

        btn_layout.addWidget(self.save_btn)
        btn_layout.addWidget(self.update_btn)
        btn_layout.addWidget(self.cancel_btn)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        return panel

    def create_personal_tab(self):
        widget = QWidget()
        layout = QGridLayout(widget)
        layout.setVerticalSpacing(8)
        layout.setHorizontalSpacing(12)

        # Bigger labels and line edits
        layout.addWidget(QLabel("Full Name *:"), 0, 0)
        self.name = QLineEdit()
        self.name.setMinimumHeight(30)
        layout.addWidget(self.name, 0, 1)

        layout.addWidget(QLabel("Father Name:"), 1, 0)
        self.father_name = QLineEdit()
        self.father_name.setMinimumHeight(30)
        layout.addWidget(self.father_name, 1, 1)

        layout.addWidget(QLabel("DOB:"), 2, 0)
        self.dob = QDateEdit()
        self.dob.setCalendarPopup(True)
        self.dob.setDate(QDate.currentDate().addYears(-25))
        self.dob.setDisplayFormat("dd/MM/yyyy")
        self.dob.setMinimumHeight(30)
        layout.addWidget(self.dob, 2, 1)

        layout.addWidget(QLabel("Gender:"), 3, 0)
        self.gender = QComboBox()
        self.gender.addItems(["Male", "Female", "Other"])
        self.gender.setMinimumHeight(30)
        layout.addWidget(self.gender, 3, 1)

        layout.addWidget(QLabel("Phone:"), 4, 0)
        self.phone = QLineEdit()
        self.phone.setMinimumHeight(30)
        layout.addWidget(self.phone, 4, 1)

        layout.addWidget(QLabel("Email:"), 5, 0)
        self.email = QLineEdit()
        self.email.setMinimumHeight(30)
        layout.addWidget(self.email, 5, 1)

        layout.addWidget(QLabel("Address:"), 6, 0)
        self.address = QLineEdit()
        self.address.setMinimumHeight(30)
        layout.addWidget(self.address, 6, 1)

        layout.addWidget(QLabel("City:"), 7, 0)
        self.city = QLineEdit()
        self.city.setMinimumHeight(30)
        layout.addWidget(self.city, 7, 1)

        return widget

    def create_id_tab(self):
        widget = QWidget()
        layout = QGridLayout(widget)
        layout.setVerticalSpacing(8)

        layout.addWidget(QLabel("CNIC Number:"), 0, 0)
        self.cnic = QLineEdit()
        self.cnic.setPlaceholderText("12345-1234567-1")
        self.cnic.setMinimumHeight(30)
        layout.addWidget(self.cnic, 0, 1)

        def add_upload_row(label, path_edit, btn):
            row = layout.rowCount()
            layout.addWidget(QLabel(label), row, 0)
            h = QHBoxLayout()
            path_edit.setReadOnly(True)
            path_edit.setMinimumHeight(30)
            btn.setMinimumHeight(30)
            h.addWidget(path_edit, 1)
            h.addWidget(btn)
            layout.addLayout(h, row, 1)

        self.cnic_front_path = QLineEdit()
        self.cnic_front_btn = QPushButton("📁")
        add_upload_row("CNIC Front:", self.cnic_front_path, self.cnic_front_btn)

        self.cnic_back_path = QLineEdit()
        self.cnic_back_btn = QPushButton("📁")
        add_upload_row("CNIC Back:", self.cnic_back_path, self.cnic_back_btn)

        self.profile_path = QLineEdit()
        self.profile_btn = QPushButton("📁")
        add_upload_row("Profile Pic:", self.profile_path, self.profile_btn)

        return widget

    def create_education_tab(self):
        widget = QWidget()
        layout = QGridLayout(widget)
        layout.setVerticalSpacing(8)

        layout.addWidget(QLabel("Qualification:"), 0, 0)
        self.qualification = QComboBox()
        self.qualification.addItems(["Matric", "Intermediate", "Bachelor", "Master", "PhD", "Other"])
        self.qualification.setMinimumHeight(30)
        layout.addWidget(self.qualification, 0, 1)

        layout.addWidget(QLabel("Degree:"), 1, 0)
        self.degree = QLineEdit()
        self.degree.setMinimumHeight(30)
        layout.addWidget(self.degree, 1, 1)

        layout.addWidget(QLabel("Institute:"), 2, 0)
        self.institute = QLineEdit()
        self.institute.setMinimumHeight(30)
        layout.addWidget(self.institute, 2, 1)

        layout.addWidget(QLabel("Passing Year:"), 3, 0)
        self.passing_year = QComboBox()
        self.passing_year.addItems([str(y) for y in range(1980, 2031)])
        self.passing_year.setMinimumHeight(30)
        layout.addWidget(self.passing_year, 3, 1)

        layout.addWidget(QLabel("Certificate:"), 4, 0)
        h = QHBoxLayout()
        self.certificate_path = QLineEdit()
        self.certificate_path.setReadOnly(True)
        self.certificate_path.setMinimumHeight(30)
        self.certificate_btn = QPushButton("📁")
        self.certificate_btn.setMinimumHeight(30)
        h.addWidget(self.certificate_path, 1)
        h.addWidget(self.certificate_btn)
        layout.addLayout(h, 4, 1)

        return widget

    def create_employment_tab(self):
        widget = QWidget()
        layout = QGridLayout(widget)
        layout.setVerticalSpacing(8)

        layout.addWidget(QLabel("Designation:"), 0, 0)
        self.designation = QLineEdit()
        self.designation.setMinimumHeight(30)
        layout.addWidget(self.designation, 0, 1)

        layout.addWidget(QLabel("Department:"), 1, 0)
        self.department = QLineEdit()
        self.department.setMinimumHeight(30)
        layout.addWidget(self.department, 1, 1)

        layout.addWidget(QLabel("Joining Date:"), 2, 0)
        self.joining_date = QDateEdit()
        self.joining_date.setCalendarPopup(True)
        self.joining_date.setDate(QDate.currentDate())
        self.joining_date.setDisplayFormat("dd/MM/yyyy")
        self.joining_date.setMinimumHeight(30)
        layout.addWidget(self.joining_date, 2, 1)

        layout.addWidget(QLabel("Monthly Salary:"), 3, 0)
        self.monthly_salary = QDoubleSpinBox()
        self.monthly_salary.setRange(0, 99999999)
        self.monthly_salary.setPrefix("Rs. ")
        self.monthly_salary.setMinimumHeight(30)
        layout.addWidget(self.monthly_salary, 3, 1)

        layout.addWidget(QLabel("Bank Account:"), 4, 0)
        self.bank_account = QLineEdit()
        self.bank_account.setMinimumHeight(30)
        layout.addWidget(self.bank_account, 4, 1)

        layout.addWidget(QLabel("Remarks:"), 5, 0)
        self.remarks = QTextEdit()
        self.remarks.setMaximumHeight(80)
        layout.addWidget(self.remarks, 5, 1)

        return widget

    # ------------------------------------------------------------------
    # Right Panel: Search and Table (larger table)
    # ------------------------------------------------------------------
    def create_list_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setSpacing(6)

        # Search row - bigger buttons
        search_group = QGroupBox("🔍 Search")
        search_layout = QHBoxLayout(search_group)
        search_layout.addWidget(QLabel("By:"))
        self.search_type = QComboBox()
        self.search_type.addItems(["Name", "CNIC", "Phone", "Designation"])
        self.search_type.setMinimumHeight(30)
        search_layout.addWidget(self.search_type)
        self.search_text = QLineEdit()
        self.search_text.setPlaceholderText("Type to search...")
        self.search_text.setMinimumHeight(30)
        search_layout.addWidget(self.search_text)
        self.search_btn = QPushButton()
        self.search_btn.setIcon(_ico('search.svg'))
        self.search_btn.setIconSize(QSize(18, 18))
        self.search_btn.setToolTip('Search / تلاش کریں')
        self.search_btn.setMinimumHeight(30)
        self.search_btn.setFixedWidth(36)
        self.reset_btn = QPushButton()
        self.reset_btn.setIcon(_ico('refresh.svg'))
        self.reset_btn.setIconSize(QSize(18, 18))
        self.reset_btn.setToolTip('Reset / ری سیٹ کریں')
        self.reset_btn.setMinimumHeight(30)
        self.reset_btn.setFixedWidth(36)
        search_layout.addWidget(self.search_btn)
        search_layout.addWidget(self.reset_btn)
        layout.addWidget(search_group)

        # Table - larger
        table_group = QGroupBox("Employees List")
        table_layout = QVBoxLayout(table_group)
        self.employees_table = QTableWidget()
        self.employees_table.setColumnCount(7)
        self.employees_table.setHorizontalHeaderLabels(
            ["ID", "Name", "Phone", "CNIC", "Designation", "Salary", "Actions"]
        )
        self.employees_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.employees_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.employees_table.setAlternatingRowColors(True)
        self.employees_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.employees_table.setSortingEnabled(True)
        self.employees_table.setMinimumHeight(300)
        table_layout.addWidget(self.employees_table)
        layout.addWidget(table_group, 1)

        return panel

    # ------------------------------------------------------------------
    # Bottom Bar
    # ------------------------------------------------------------------
    def create_bottom_bar(self):
        bar = QFrame()
        bar.setFrameShape(QFrame.StyledPanel)
        layout = QHBoxLayout(bar)
        self.export_btn = QPushButton()
        self.export_btn.setIcon(_ico('export.svg'))
        self.export_btn.setIconSize(QSize(20, 20))
        self.export_btn.setToolTip('Export Data / ایکسل برآمد کریں')
        self.export_btn.setMinimumHeight(32)
        self.export_btn.setFixedWidth(40)

        self.import_btn = QPushButton()
        self.import_btn.setIcon(_ico('import.svg'))
        self.import_btn.setIconSize(QSize(20, 20))
        self.import_btn.setToolTip('Import Data / ایکسل درآمد کریں')
        self.import_btn.setMinimumHeight(32)
        self.import_btn.setFixedWidth(40)

        self.refresh_btn = QPushButton()
        self.refresh_btn.setIcon(_ico('refresh.svg'))
        self.refresh_btn.setIconSize(QSize(20, 20))
        self.refresh_btn.setToolTip('Refresh Data / تازہ کریں')
        self.refresh_btn.setMinimumHeight(32)
        self.refresh_btn.setFixedWidth(40)

        layout.addWidget(self.export_btn)
        layout.addWidget(self.import_btn)
        layout.addWidget(self.refresh_btn)
        layout.addStretch()
        return bar

    # ------------------------------------------------------------------
    # All data methods remain exactly as before (unchanged)
    # ------------------------------------------------------------------
    def get_form_data(self):
        return {
            "id": self.current_id,
            "name": self.name.text(),
            "father_name": self.father_name.text(),
            "dob": self.dob.date().toString("yyyy-MM-dd"),
            "gender": self.gender.currentText(),
            "phone": self.phone.text(),
            "email": self.email.text(),
            "address": self.address.text(),
            "city": self.city.text(),
            "cnic": self.cnic.text(),
            "cnic_front_image": self.cnic_front_path.text(),
            "cnic_back_image": self.cnic_back_path.text(),
            "profile_image": self.profile_path.text(),
            "qualification": self.qualification.currentText(),
            "degree": self.degree.text(),
            "institute": self.institute.text(),
            "passing_year": self.passing_year.currentText(),
            "certificate_image": self.certificate_path.text(),
            "designation": self.designation.text(),
            "department": self.department.text(),
            "joining_date": self.joining_date.date().toString("yyyy-MM-dd"),
            "monthly_salary": self.monthly_salary.value(),
            "bank_account": self.bank_account.text(),
            "remarks": self.remarks.toPlainText()
        }

    def set_form_data(self, data):
        self.current_id = data.get("id")
        self.name.setText(data.get("name", ""))
        self.father_name.setText(data.get("father_name", ""))
        if data.get("dob"):
            self.dob.setDate(QDate.fromString(data["dob"], "yyyy-MM-dd"))
        self.gender.setCurrentText(data.get("gender", "Male"))
        self.phone.setText(data.get("phone", ""))
        self.email.setText(data.get("email", ""))
        self.address.setText(data.get("address", ""))
        self.city.setText(data.get("city", ""))
        self.cnic.setText(data.get("cnic", ""))
        self.cnic_front_path.setText(data.get("cnic_front_image", ""))
        self.cnic_back_path.setText(data.get("cnic_back_image", ""))
        self.profile_path.setText(data.get("profile_image", ""))
        self.qualification.setCurrentText(data.get("qualification", "Matric"))
        self.degree.setText(data.get("degree", ""))
        self.institute.setText(data.get("institute", ""))
        self.passing_year.setCurrentText(data.get("passing_year", "2000"))
        self.certificate_path.setText(data.get("certificate_image", ""))
        self.designation.setText(data.get("designation", ""))
        self.department.setText(data.get("department", ""))
        if data.get("joining_date"):
            self.joining_date.setDate(QDate.fromString(data["joining_date"], "yyyy-MM-dd"))
        self.monthly_salary.setValue(data.get("monthly_salary", 0))
        self.bank_account.setText(data.get("bank_account", ""))
        self.remarks.setText(data.get("remarks", ""))

    def clear_form(self):
        self.current_id = None
        self.name.clear()
        self.father_name.clear()
        self.dob.setDate(QDate.currentDate().addYears(-25))
        self.gender.setCurrentIndex(0)
        self.phone.clear()
        self.email.clear()
        self.address.clear()
        self.city.clear()
        self.cnic.clear()
        self.cnic_front_path.clear()
        self.cnic_back_path.clear()
        self.profile_path.clear()
        self.qualification.setCurrentIndex(0)
        self.degree.clear()
        self.institute.clear()
        self.passing_year.setCurrentIndex(20)
        self.certificate_path.clear()
        self.designation.clear()
        self.department.clear()
        self.joining_date.setDate(QDate.currentDate())
        self.monthly_salary.setValue(0)
        self.bank_account.clear()
        self.remarks.clear()

    def set_employees_table(self, employees):
        self.employees_table.setRowCount(len(employees))
        for row, emp in enumerate(employees):
            self.employees_table.setItem(row, 0, QTableWidgetItem(str(emp.get("id", ""))))
            self.employees_table.setItem(row, 1, QTableWidgetItem(emp.get("name", "")))
            self.employees_table.setItem(row, 2, QTableWidgetItem(emp.get("phone", "")))
            self.employees_table.setItem(row, 3, QTableWidgetItem(emp.get("cnic", "")))
            self.employees_table.setItem(row, 4, QTableWidgetItem(emp.get("designation", "")))
            self.employees_table.setItem(row, 5, QTableWidgetItem(f"Rs. {emp.get('monthly_salary', 0):.2f}"))
            widget = QWidget()
            hbox = QHBoxLayout(widget)
            hbox.setContentsMargins(0, 0, 0, 0)
            edit_btn = QPushButton()
            edit_btn.setIcon(_ico('edit.svg'))
            edit_btn.setIconSize(QSize(18, 18))
            edit_btn.setFixedSize(28, 28)
            edit_btn.setToolTip('Edit / ترمیم کریں')
            edit_btn.setStyleSheet('QPushButton{background:transparent;border:none;}QPushButton:hover{background:#dbeafe;border-radius:3px;}')
            edit_btn.clicked.connect(lambda ch, eid=emp.get("id"): self.edit_requested.emit(eid))
            del_btn = QPushButton()
            del_btn.setIcon(_ico('delete.svg'))
            del_btn.setIconSize(QSize(18, 18))
            del_btn.setFixedSize(28, 28)
            del_btn.setToolTip('Delete / حذف کریں')
            del_btn.setStyleSheet('QPushButton{background:transparent;border:none;}QPushButton:hover{background:#fdecea;border-radius:3px;}')
            del_btn.clicked.connect(lambda ch, eid=emp.get("id"): self.confirm_delete(eid))
            hbox.addWidget(edit_btn)
            hbox.addWidget(del_btn)
            self.employees_table.setCellWidget(row, 6, widget)
        self.all_names = [emp.get("name", "") for emp in employees if emp.get("name")]
        self.setup_autocomplete()

    def setup_autocomplete(self):
        completer = QCompleter(self.all_names)
        completer.setCaseSensitivity(Qt.CaseInsensitive)
        completer.setFilterMode(Qt.MatchContains)
        self.search_text.setCompleter(completer)

    def confirm_delete(self, emp_id):
        reply = QMessageBox.question(self, "Confirm Delete",
                                     "Delete this employee?\nکیا آپ اس ملازم کو حذف کرنا چاہتے ہیں؟",
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.employee_deleted.emit(emp_id)

    def show_import_dialog(self):
        path, _ = QFileDialog.getOpenFileName(self, "Import Excel", "", "Excel (*.xlsx *.xls)")
        if path:
            self.import_requested.emit(path)

    def show_export_dialog(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export Excel", "employees.xlsx", "Excel (*.xlsx)")
        if path:
            self.export_requested.emit()

    def load_employee_for_edit(self, emp_id):
        self.edit_requested.emit(emp_id)

    def upload_image(self, line_edit):
        path, _ = QFileDialog.getOpenFileName(self, "Select Image", "", "Images (*.png *.jpg *.jpeg)")
        if path:
            line_edit.setText(path)

    def bind_controller(self, controller):
        self.save_btn.clicked.connect(lambda: controller.add_employee(self.get_form_data()))
        self.update_btn.clicked.connect(lambda: controller.update_employee(self.get_form_data()))
        self.cancel_btn.clicked.connect(self.clear_form)
        self.search_btn.clicked.connect(lambda: controller.search_employees(
            self.search_type.currentText(), self.search_text.text()))
        self.reset_btn.clicked.connect(lambda: self.search_text.clear())
        self.refresh_btn.clicked.connect(lambda: controller.refresh())
        self.export_btn.clicked.connect(self.show_export_dialog)
        self.import_btn.clicked.connect(self.show_import_dialog)
        self.edit_requested.connect(controller.load_employee)
        self.cnic_front_btn.clicked.connect(lambda: self.upload_image(self.cnic_front_path))
        self.cnic_back_btn.clicked.connect(lambda: self.upload_image(self.cnic_back_path))
        self.profile_btn.clicked.connect(lambda: self.upload_image(self.profile_path))
        self.certificate_btn.clicked.connect(lambda: self.upload_image(self.certificate_path))