# views/users_view.py - Users Management View (Full - Bilingual)

import csv
import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QGroupBox,
    QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QComboBox, QCheckBox, QTabWidget, QFrame,
    QMessageBox, QAbstractItemView, QScrollArea, QSplitter,
    QCompleter, QDialog, QDialogButtonBox, QFileDialog
)
from PySide6.QtCore import Qt, Signal, QStringListModel, QSize
from PySide6.QtGui import QFont, QColor, QIcon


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


class AdminPasswordDialog(QDialog):
    def __init__(self, parent=None, title="Admin Password / ایڈمن پاس ورڈ"):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(320)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("ایڈمن پاس ورڈ درج کریں / Enter Admin Password:"))
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setPlaceholderText("Password / پاس ورڈ")
        layout.addWidget(self.password_input)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.password_input.returnPressed.connect(self.accept)

    def get_password(self):
        return self.password_input.text()


class UsersView(QWidget):

    admin_password_set    = Signal(str)
    admin_password_change = Signal(str, str)
    admin_password_remove = Signal(str)
    user_added            = Signal(dict)
    user_updated          = Signal(dict)
    user_deleted          = Signal(int)
    search_users          = Signal(str, str)
    refresh_requested     = Signal()
    permissions_save      = Signal(int, dict, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._selected_user_id = None
        self._employee_map = {}
        self._all_users = []
        self.setup_ui()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)
        title = QLabel("👥 Users Management / صارفین مینجمنٹ")
        title.setFont(QFont("Segoe UI", 14, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title)
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(self._build_left_panel())
        splitter.addWidget(self._build_right_panel())
        splitter.setSizes([370, 680])
        main_layout.addWidget(splitter)
        main_layout.addWidget(self._build_bottom_bar())

    # ── Left Panel ─────────────────────────────────────────────────────
    def _build_left_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        content = QWidget()
        cl = QVBoxLayout(content)
        cl.addWidget(self._build_admin_password_group())
        cl.addWidget(self._build_user_form_group())
        cl.addStretch()
        scroll.setWidget(content)
        layout.addWidget(scroll)
        return panel

    def _build_admin_password_group(self):
        group = QGroupBox("🔐 Admin Password / ایڈمن پاس ورڈ")
        gl = QGridLayout(group)
        gl.setVerticalSpacing(8)
        gl.addWidget(QLabel("Old Password / پرانا پاس ورڈ:"), 0, 0)
        self.old_password = QLineEdit()
        self.old_password.setEchoMode(QLineEdit.Password)
        self.old_password.setPlaceholderText("Required for Change / Remove")
        gl.addWidget(self.old_password, 0, 1)
        gl.addWidget(QLabel("New Password / نیا پاس ورڈ:"), 1, 0)
        self.new_password = QLineEdit()
        self.new_password.setEchoMode(QLineEdit.Password)
        gl.addWidget(self.new_password, 1, 1)
        gl.addWidget(QLabel("Confirm / تصدیق:"), 2, 0)
        self.confirm_password = QLineEdit()
        self.confirm_password.setEchoMode(QLineEdit.Password)
        gl.addWidget(self.confirm_password, 2, 1)
        self.admin_info_label = QLabel("")
        self.admin_info_label.setStyleSheet("color: gray; font-size: 10px;")
        gl.addWidget(self.admin_info_label, 3, 0, 1, 2)
        btn_row = QHBoxLayout()
        self.set_admin_btn    = QPushButton("🔐 Set / سیٹ")
        self.change_admin_btn = QPushButton("🔄 Change / تبدیل")
        self.remove_admin_btn = QPushButton("❌ Remove / ہٹائیں")
        for b in [self.set_admin_btn, self.change_admin_btn, self.remove_admin_btn]:
            btn_row.addWidget(b)
        gl.addLayout(btn_row, 4, 0, 1, 2)
        self.set_admin_btn.clicked.connect(self._on_set_admin)
        self.change_admin_btn.clicked.connect(self._on_change_admin)
        self.remove_admin_btn.clicked.connect(self._on_remove_admin)
        return group

    def _build_user_form_group(self):
        group = QGroupBox("➕ Add / Edit User / صارف شامل یا ترمیم")
        fl = QGridLayout(group)
        fl.setVerticalSpacing(8)
        fl.addWidget(QLabel("Full Name / پورا نام:"), 0, 0)
        self.user_name = QLineEdit()
        self.user_name.setPlaceholderText("ملازم تلاش کریں / Type to search")
        fl.addWidget(self.user_name, 0, 1)
        self._name_completer = QCompleter([])
        self._name_completer.setCaseSensitivity(Qt.CaseInsensitive)
        self._name_completer.setFilterMode(Qt.MatchContains)
        self.user_name.setCompleter(self._name_completer)
        self._name_completer.activated.connect(self._on_employee_selected)
        fl.addWidget(QLabel("Username / یوزر نیم:"), 1, 0)
        self.username = QLineEdit()
        fl.addWidget(self.username, 1, 1)
        fl.addWidget(QLabel("Password / پاس ورڈ:"), 2, 0)
        pwd_row = QHBoxLayout()
        self.user_password = QLineEdit()
        self.user_password.setEchoMode(QLineEdit.Password)
        self.user_password.setPlaceholderText("Leave blank to keep current")
        pwd_row.addWidget(self.user_password)
        self.pwd_eye_btn = QPushButton("👁️")
        self.pwd_eye_btn.setFixedSize(32, 28)
        self.pwd_eye_btn.setToolTip("دبائیں تو پاس ورڈ نظر آئے / Hold to show")
        self.pwd_eye_btn.setStyleSheet("QPushButton{border:1px solid #bbb;border-radius:4px;background:#f5f5f5;font-size:14px;}QPushButton:pressed{background:#ddd;}")
        self.pwd_eye_btn.pressed.connect(lambda: self.user_password.setEchoMode(QLineEdit.Normal))
        self.pwd_eye_btn.released.connect(lambda: self.user_password.setEchoMode(QLineEdit.Password))
        pwd_row.addWidget(self.pwd_eye_btn)
        fl.addLayout(pwd_row, 2, 1)
        fl.addWidget(QLabel("Role / کردار:"), 3, 0)
        self.user_role = QComboBox()
        self.user_role.addItems(["Admin", "Manager", "Cashier", "Viewer"])
        fl.addWidget(self.user_role, 3, 1)
        fl.addWidget(QLabel("Status / حیثیت:"), 4, 0)
        self.user_status = QComboBox()
        self.user_status.addItems(["Active / فعال", "Inactive / غیر فعال"])
        fl.addWidget(self.user_status, 4, 1)
        self.current_user_id = None
        btn_row2 = QHBoxLayout()
        self.add_user_btn    = QPushButton("➕ Add / شامل")
        self.update_user_btn = QPushButton("✏️ Update / ترمیم")
        self.cancel_user_btn = QPushButton("❌ Cancel / منسوخ")
        for b in [self.add_user_btn, self.update_user_btn, self.cancel_user_btn]:
            btn_row2.addWidget(b)
        fl.addLayout(btn_row2, 5, 0, 1, 2)
        self.cancel_user_btn.clicked.connect(self.clear_user_form)
        return group

    # ── Right Panel ────────────────────────────────────────────────────
    def _build_right_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)

        # Search with auto-suggest
        sg = QGroupBox("🔍 Search / تلاش")
        sl = QHBoxLayout(sg)
        sl.addWidget(QLabel("By / بذریعہ:"))
        self.search_type = QComboBox()
        self.search_type.addItems(["Name / نام", "Username / یوزر نیم", "Role / کردار"])
        sl.addWidget(self.search_type)
        self.search_text = QLineEdit()
        self.search_text.setPlaceholderText("تلاش کریں...")
        sl.addWidget(self.search_text)
        self.search_btn       = QPushButton("🔍")
        self.reset_search_btn = QPushButton("🔄")
        sl.addWidget(self.search_btn)
        sl.addWidget(self.reset_search_btn)
        layout.addWidget(sg)

        # Auto-suggest completer for search
        self._search_completer = QCompleter([])
        self._search_completer.setCaseSensitivity(Qt.CaseInsensitive)
        self._search_completer.setFilterMode(Qt.MatchContains)
        self.search_text.setCompleter(self._search_completer)
        self.search_type.currentIndexChanged.connect(self._update_search_completer)
        self.search_text.returnPressed.connect(self.search_btn.click)
        self.reset_search_btn.clicked.connect(self._on_reset_search)

        # Users Table
        tg = QGroupBox("📋 Users List / صارفین فہرست")
        tl = QVBoxLayout(tg)
        self.users_table = QTableWidget()
        self.users_table.setColumnCount(7)
        self.users_table.setHorizontalHeaderLabels([
            "ID", "Name / نام", "Username", "Role / کردار",
            "Status", "Last Login", "Actions"
        ])
        self.users_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.users_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.users_table.setAlternatingRowColors(True)
        self.users_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.users_table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.users_table.itemSelectionChanged.connect(self._on_table_selection_changed)
        tl.addWidget(self.users_table)
        layout.addWidget(tg)

        # Permissions
        pg = QGroupBox("🔑 Permissions / اجازتیں")
        pl = QVBoxLayout(pg)
        self.perm_user_label = QLabel("صارف منتخب کریں / Select a user")
        self.perm_user_label.setAlignment(Qt.AlignCenter)
        self.perm_user_label.setStyleSheet("color: gray;")
        pl.addWidget(self.perm_user_label)
        self.permission_tabs = QTabWidget()
        self.permission_widgets = {}
        for module in ["POS","Stock","Services","Credit","History",
                       "Dashboard","Customers","Suppliers","Expenses",
                       "Cash","Employees","Users"]:
            tab = QWidget()
            tbl = QVBoxLayout(tab)
            view_cb = QCheckBox("✓ View / دیکھیں")
            add_cb  = QCheckBox("➕ Add / شامل")
            edit_cb = QCheckBox("✏️ Edit / ترمیم")
            del_cb  = QCheckBox("🗑️ Delete / حذف")
            for cb in [view_cb, add_cb, edit_cb, del_cb]:
                tbl.addWidget(cb)
            tbl.addStretch()
            self.permission_tabs.addTab(tab, module)
            self.permission_widgets[module] = {
                "view": view_cb, "add": add_cb,
                "edit": edit_cb, "delete": del_cb
            }
        pl.addWidget(self.permission_tabs)
        self.save_permissions_btn = QPushButton("💾 Save Permissions / اجازتیں محفوظ کریں")
        self.save_permissions_btn.clicked.connect(self._on_save_permissions)
        pl.addWidget(self.save_permissions_btn)
        layout.addWidget(pg)
        return panel

    # ── Bottom Bar ─────────────────────────────────────────────────────
    def _build_bottom_bar(self):
        bar = QFrame()
        bar.setFrameShape(QFrame.StyledPanel)
        bl = QHBoxLayout(bar)
        self.export_btn  = QPushButton("📄 Export CSV / ایکسپورٹ")
        self.refresh_btn = QPushButton("🔄 Refresh / ریفریش")
        bl.addWidget(self.export_btn)
        bl.addStretch()
        bl.addWidget(self.refresh_btn)
        self.export_btn.clicked.connect(self._on_export)
        self.refresh_btn.clicked.connect(self.refresh_requested.emit)
        return bar

    # ── Admin Password ─────────────────────────────────────────────────
    def _on_set_admin(self):
        new = self.new_password.text().strip()
        confirm = self.confirm_password.text().strip()
        if not new:
            QMessageBox.warning(self, "Error", "نیا پاس ورڈ خالی نہیں ہو سکتا")
            return
        if new != confirm:
            QMessageBox.warning(self, "Error", "پاس ورڈ مماثل نہیں")
            return
        self.admin_password_set.emit(new)

    def _on_change_admin(self):
        old = self.old_password.text().strip()
        new = self.new_password.text().strip()
        confirm = self.confirm_password.text().strip()
        if not old:
            QMessageBox.warning(self, "Error", "پرانا پاس ورڈ ضروری ہے")
            return
        if not new:
            QMessageBox.warning(self, "Error", "نیا پاس ورڈ خالی نہیں ہو سکتا")
            return
        if new != confirm:
            QMessageBox.warning(self, "Error", "پاس ورڈ مماثل نہیں")
            return
        self.admin_password_change.emit(old, new)

    def _on_remove_admin(self):
        old = self.old_password.text().strip()
        if not old:
            QMessageBox.warning(self, "Error", "پرانا پاس ورڈ ضروری ہے")
            return
        if QMessageBox.question(self, "Confirm", "ایڈمن پاس ورڈ ہٹائیں؟",
                                QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            self.admin_password_remove.emit(old)

    def update_admin_status(self, password_set: bool):
        if password_set:
            self.admin_info_label.setText("✅ پاس ورڈ سیٹ ہے / Password is set")
            self.admin_info_label.setStyleSheet("color:green;font-size:10px;")
            self.set_admin_btn.setEnabled(False)
            self.change_admin_btn.setEnabled(True)
            self.remove_admin_btn.setEnabled(True)
        else:
            self.admin_info_label.setText("⚠️ پاس ورڈ سیٹ نہیں / No password set")
            self.admin_info_label.setStyleSheet("color:orange;font-size:10px;")
            self.set_admin_btn.setEnabled(True)
            self.change_admin_btn.setEnabled(False)
            self.remove_admin_btn.setEnabled(False)

    def clear_admin_fields(self):
        self.old_password.clear()
        self.new_password.clear()
        self.confirm_password.clear()

    # ── Employee Auto-suggest ──────────────────────────────────────────
    def set_employee_list(self, employees: list):
        self._employee_map = {}
        names = []
        for emp in employees:
            name = emp.get("name", "")
            if name:
                names.append(name)
                self._employee_map[name] = emp
        self._name_completer.setModel(QStringListModel(names))

    def _on_employee_selected(self, name: str):
        emp = self._employee_map.get(name)
        if emp:
            designation = emp.get("designation", "") or ""
            role_map = {"manager":"Manager","cashier":"Cashier","admin":"Admin","viewer":"Viewer"}
            role = role_map.get(designation.lower(), "Cashier")
            idx = self.user_role.findText(role)
            if idx >= 0:
                self.user_role.setCurrentIndex(idx)
            if not self.username.text().strip():
                self.username.setText(name.lower().replace(" ", "_"))

    # ── Search Auto-suggest ────────────────────────────────────────────
    def _update_search_completer(self, index=None):
        search_type = self.search_type.currentText()
        values = []
        for u in self._all_users:
            if "Name" in search_type:
                v = u.get("full_name", "")
            elif "Username" in search_type:
                v = u.get("username", "")
            else:
                v = u.get("role", "")
            if v and v not in values:
                values.append(v)
        self._search_completer.setModel(QStringListModel(values))

    def _on_reset_search(self):
        self.search_text.clear()
        self.refresh_requested.emit()

    # ── Users Table ────────────────────────────────────────────────────
    def set_users_table(self, users: list):
        self._all_users = users
        self._update_search_completer()
        self.users_table.setRowCount(0)
        self.users_table.setRowCount(len(users))

        edit_icon_path   = os.path.join("assets", "icons", "edit.png")
        delete_icon_path = os.path.join("assets", "icons", "delete.png")

        for row, user in enumerate(users):
            uid = user.get("id", "")
            self.users_table.setItem(row, 0, QTableWidgetItem(str(uid)))
            self.users_table.setItem(row, 1, QTableWidgetItem(user.get("full_name", "")))
            self.users_table.setItem(row, 2, QTableWidgetItem(user.get("username", "")))
            self.users_table.setItem(row, 3, QTableWidgetItem(user.get("role", "")))
            is_active = user.get("is_active", 1)
            status_item = QTableWidgetItem("Active / فعال" if is_active else "Inactive / غیر فعال")
            if not is_active:
                status_item.setForeground(QColor("red"))
            self.users_table.setItem(row, 4, status_item)
            self.users_table.setItem(row, 5, QTableWidgetItem(user.get("last_login") or "Never"))

            w  = QWidget()
            hb = QHBoxLayout(w)
            hb.setContentsMargins(2, 2, 2, 2)
            hb.setSpacing(4)

            edit_btn = QPushButton()
            edit_btn.setFixedSize(30, 26)
            edit_btn.setToolTip("ترمیم / Edit")
            edit_btn.setStyleSheet("border:none;background:transparent;")
            if os.path.exists(edit_icon_path):
                edit_btn.setIcon(QIcon(edit_icon_path))
                edit_btn.setIconSize(QSize(18, 18))
            else:
                edit_btn.setText("✏️")

            del_btn = QPushButton()
            del_btn.setFixedSize(30, 26)
            del_btn.setToolTip("حذف / Delete")
            del_btn.setStyleSheet("border:none;background:transparent;")
            if os.path.exists(delete_icon_path):
                del_btn.setIcon(QIcon(delete_icon_path))
                del_btn.setIconSize(QSize(18, 18))
            else:
                del_btn.setText("🗑️")

            edit_btn.clicked.connect(lambda _, uid=uid: self._request_edit(uid))
            del_btn.clicked.connect(lambda _, uid=uid: self._request_delete(uid))
            hb.addWidget(edit_btn)
            hb.addWidget(del_btn)
            self.users_table.setCellWidget(row, 6, w)

    def _on_table_selection_changed(self):
        row = self.users_table.currentRow()
        if row < 0:
            return
        uid_item  = self.users_table.item(row, 0)
        name_item = self.users_table.item(row, 1)
        if uid_item:
            self._selected_user_id = int(uid_item.text())
            name = name_item.text() if name_item else ""
            self.perm_user_label.setText(f"اجازتیں: {name} / Permissions for: {name}")
            self.perm_user_label.setStyleSheet("color:#1a237e;font-weight:bold;")

    def _request_edit(self, user_id):
        self.user_updated.emit({"id": user_id})

    def _request_delete(self, user_id):
        if QMessageBox.question(
            self, "حذف کی تصدیق / Confirm Delete",
            "اس صارف کو حذف کریں؟ / Delete this user?",
            QMessageBox.Yes | QMessageBox.No
        ) == QMessageBox.Yes:
            self.user_deleted.emit(user_id)

    # ── User Form ──────────────────────────────────────────────────────
    def get_user_form_data(self):
        return {
            "id":       self.current_user_id,
            "name":     self.user_name.text().strip(),
            "username": self.username.text().strip(),
            "password": self.user_password.text(),
            "role":     self.user_role.currentText(),
            "status":   self.user_status.currentText(),
        }

    def load_user_into_form(self, user: dict):
        self.current_user_id = user.get("id")
        self.user_name.setText(user.get("full_name", ""))
        self.username.setText(user.get("username", ""))
        self.user_password.clear()
        idx = self.user_role.findText(user.get("role", "Cashier"))
        self.user_role.setCurrentIndex(idx if idx >= 0 else 2)
        self.user_status.setCurrentIndex(0 if user.get("is_active", 1) else 1)

    def clear_user_form(self):
        self.current_user_id = None
        self.user_name.clear()
        self.username.clear()
        self.user_password.clear()
        self.user_role.setCurrentIndex(0)
        self.user_status.setCurrentIndex(0)

    # ── Permissions ────────────────────────────────────────────────────
    def get_permissions(self):
        return {
            module: {
                "view":   w["view"].isChecked(),
                "add":    w["add"].isChecked(),
                "edit":   w["edit"].isChecked(),
                "delete": w["delete"].isChecked(),
            }
            for module, w in self.permission_widgets.items()
        }

    def set_permissions(self, module_perms: dict):
        for module, perms in module_perms.items():
            if module in self.permission_widgets:
                self.permission_widgets[module]["view"].setChecked(perms.get("view", False))
                self.permission_widgets[module]["add"].setChecked(perms.get("add", False))
                self.permission_widgets[module]["edit"].setChecked(perms.get("edit", False))
                self.permission_widgets[module]["delete"].setChecked(perms.get("delete", False))

    def _on_save_permissions(self):
        if self._selected_user_id is None:
            QMessageBox.warning(self, "No User", "پہلے صارف منتخب کریں / Please select a user first")
            return
        dlg = AdminPasswordDialog(self, "تصدیق / Confirm")
        if dlg.exec() == QDialog.Accepted:
            self.permissions_save.emit(self._selected_user_id, self.get_permissions(), dlg.get_password())

    # ── Export CSV ─────────────────────────────────────────────────────
    def _on_export(self):
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export Users", "users.csv", "CSV Files (*.csv)"
        )
        if not file_path:
            return
        try:
            rows = self.users_table.rowCount()
            cols = self.users_table.columnCount() - 1
            headers = [self.users_table.horizontalHeaderItem(c).text() for c in range(cols)]
            with open(file_path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(headers)
                for r in range(rows):
                    writer.writerow([
                        (self.users_table.item(r, c).text() if self.users_table.item(r, c) else "")
                        for c in range(cols)
                    ])
            QMessageBox.information(self, "Export", f"Exported to:\n{file_path}")
        except Exception as e:
            QMessageBox.critical(self, "Export Error", str(e))

    # ── Bind Controller ────────────────────────────────────────────────
    def bind_controller(self, controller):
        self.admin_password_set.connect(controller.set_admin_password)
        self.admin_password_change.connect(controller.change_admin_password)
        self.admin_password_remove.connect(controller.remove_admin_password)
        self.add_user_btn.clicked.connect(lambda: controller.add_user(self.get_user_form_data()))
        self.update_user_btn.clicked.connect(lambda: controller.update_user(self.get_user_form_data()))
        self.user_deleted.connect(controller.delete_user)
        self.user_updated.connect(lambda d: controller.load_user_for_edit(d["id"]))
        self.search_btn.clicked.connect(
            lambda: controller.search_users(self.search_type.currentText(), self.search_text.text())
        )
        self.refresh_requested.connect(controller.refresh)
        self.permissions_save.connect(controller.save_permissions)
