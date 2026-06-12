# main.py - Entry point for QureshiSoft POS Application

import sys
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QTabWidget,
    QMessageBox, QStatusBar
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QFont

import database.connection  # noqa: F401

from core.config_manager import config
from core.logger import app_logger
from common.localization import load_urdu_font
from common.theme_manager import ThemeManager
from widgets.format_toolbar import FormatToolbar

from views.pos_view import POSView
from views.stock_view import StockView
from views.services_view import ServicesView
from views.credit_view import CreditView
from views.history_view import HistoryView
from views.dashboard_view import DashboardView
from views.customers_view import CustomersView
from views.suppliers_view import SuppliersView
from views.expenses_view import ExpensesView
from views.cash_view import CashView
from views.users_view import UsersView
from views.employees_view import EmployeesView
from views.login_view import LoginDialog

from controllers.employees_controller import EmployeesController
from controllers.pos_controller import POSController
from controllers.stock_controller import StockController
from controllers.customers_controller import CustomersController
from controllers.suppliers_controller import SuppliersController
from controllers.users_controller import UsersController
from controllers.cash_controller import CashController
from controllers.services_controller import ServicesController
from controllers.credit_controller import CreditController
from controllers.history_controller import HistoryController
from controllers.dashboard_controller import DashboardController
from controllers.expenses_controller import ExpensesController
from controllers.auth_controller import AuthController

import models.user as user_model


class MainWindow(QMainWindow):

    def __init__(self, logged_in_user: dict = None):
        super().__init__()
        self._logged_in_user = logged_in_user or {}
        self._user_role  = (logged_in_user or {}).get("role", "").lower()
        self._user_id    = (logged_in_user or {}).get("id", None)
        self._is_admin   = self._user_role == "admin"
        self._permissions = {}
        self._users_tab_index = None
        self._module_tab_map  = {}   # module_name -> tab_index
        self._auth_controller = AuthController(self)

        software_name = config.software_name()
        shop_name = config.shop_name() or "Point of Sale / سیلز پوائنٹ"
        self.setWindowTitle(f"{software_name} - {shop_name} | QureshiSoft POS")
        self.setGeometry(100, 100, 1280, 800)

        self.menu_bar = self.menuBar()
        self._create_file_menu()
        self._create_help_menu()

        self.format_toolbar = FormatToolbar(self)
        self.addToolBar(Qt.TopToolBarArea, self.format_toolbar)

        self.tab_widget = QTabWidget()
        self.setCentralWidget(self.tab_widget)
        self._create_tabs()

        # Apply permissions for non-admin users
        if not self._is_admin and self._user_id:
            self._permissions = user_model.get_permissions(self._user_id)
            self._apply_permissions()

        self.tab_widget.currentChanged.connect(self._on_tab_changed)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        user_name = self._logged_in_user.get("full_name") or self._logged_in_user.get("username", "")
        role_text = self._logged_in_user.get("role", "")
        self.status_bar.showMessage(f"Ready / تیار  |  صارف: {user_name}  |  کردار: {role_text}")
        sf = self.status_bar.font()
        sf.setPointSize(10)
        self.status_bar.setFont(sf)
        app_logger.info(f"Main window ready. User:{user_name} Role:{role_text}")

    # ── Menu ───────────────────────────────────────────────────────────
    def _create_file_menu(self):
        fm = self.menu_bar.addMenu("&File")
        s = QAction("Settings / ترتیبات", self)
        s.triggered.connect(self.show_settings)
        fm.addAction(s)
        fm.addSeparator()
        e = QAction("Exit / خروج", self)
        e.setShortcut("Ctrl+Q")
        e.triggered.connect(self.close)
        fm.addAction(e)

    def _create_help_menu(self):
        hm = self.menu_bar.addMenu("&Help")
        a = QAction("About / تعارف", self)
        a.triggered.connect(self.show_about)
        hm.addAction(a)

    # ── Tabs ───────────────────────────────────────────────────────────
    def _create_tabs(self):
        def add(view, label, module_key):
            idx = self.tab_widget.count()
            self.tab_widget.addTab(view, label)
            self._module_tab_map[module_key] = idx
            return idx

        self.pos_view = POSView()
        add(self.pos_view, "POS / پوائنٹ آف سیل", "POS")
        self.pos_controller = POSController(self.pos_view)

        self.stock_view = StockView()
        add(self.stock_view, "Stock / اسٹاک", "Stock")
        self.stock_controller = StockController(self.stock_view)
        self.stock_view.bind_controller(self.stock_controller)

        self.services_view = ServicesView()
        add(self.services_view, "Services / خدمات", "Services")
        self.services_controller = ServicesController(self.services_view)

        self.credit_view = CreditView()
        add(self.credit_view, "Credit / ادھار", "Credit")
        self.credit_controller = CreditController(self.credit_view)

        self.history_view = HistoryView()
        add(self.history_view, "History / تاریخچہ", "History")
        self.history_controller = HistoryController(self.history_view)

        self.dashboard_view = DashboardView()
        add(self.dashboard_view, "Dashboard / ڈیش بورڈ", "Dashboard")
        self.dashboard_controller = DashboardController(self.dashboard_view)

        self.customers_view = CustomersView()
        add(self.customers_view, "Customers / گاہک", "Customers")
        self.customers_controller = CustomersController(self.customers_view)

        self.suppliers_view = SuppliersView()
        add(self.suppliers_view, "Suppliers / سپلائرز", "Suppliers")
        self.suppliers_controller = SuppliersController(self.suppliers_view)

        self.expenses_view = ExpensesView()
        add(self.expenses_view, "Expenses / اخراجات", "Expenses")
        self.expenses_controller = ExpensesController(self.expenses_view)
        self.expenses_view.bind_controller(self.expenses_controller)

        # ─────────────────────────────────────────────────────────────
        # CONNECT: When a new product is added in Stock, auto-create a Purchase expense
        # ─────────────────────────────────────────────────────────────
        self.stock_controller.product_added_for_expense.connect(
            self.expenses_controller.add_purchase_expense_from_stock
        )

        self.cash_view = CashView()
        add(self.cash_view, "Cash / نقدی", "Cash")
        self.cash_controller = CashController(self.cash_view)

        self.users_view = UsersView()
        self._users_tab_index = self.tab_widget.count()
        add(self.users_view, "🔒 Users / صارفین", "Users")
        self.users_controller = UsersController(self.users_view)

        self.employees_view = EmployeesView()
        add(self.employees_view, "Employees / ملازمین", "Employees")
        self.employees_controller = EmployeesController(self.employees_view)
        self.employees_view.bind_controller(self.employees_controller)

    # ── Permission Enforcement ─────────────────────────────────────────
    def _apply_permissions(self):
        if self._is_admin:
            return

        for module, tab_idx in self._module_tab_map.items():
            perms    = self._permissions.get(module, {})
            can_view = perms.get("view", False)

            if not can_view:
                # Hide tab completely
                self.tab_widget.setTabVisible(tab_idx, False)
            else:
                self.tab_widget.setTabVisible(tab_idx, True)
                view = self.tab_widget.widget(tab_idx)
                self._restrict_view(view, perms)

        # Go to first visible tab
        for i in range(self.tab_widget.count()):
            if self.tab_widget.isTabVisible(i):
                self.tab_widget.setCurrentIndex(i)
                break

    def _restrict_view(self, view, perms: dict):
        """
        Disable buttons based on permissions.
        Rules:
          - can_add=False   -> disable Add/Save buttons
          - can_edit=False  -> disable Edit/Update buttons
          - can_delete=False -> disable Delete buttons
        """
        can_add    = perms.get("add",    False)
        can_edit   = perms.get("edit",   False)
        can_delete = perms.get("delete", False)

        # ────────────────────────────────────────────────────────────────────────────────
        # Exact button attribute names per view
        # ────────────────────────────────────────────────────────────────────────────────
        PERM_MAP = {
            # attr_name : permission_type
            # ── stock_view ──
            "save_btn":          "add",
            "edit_btn":          "edit",
            "delete_btn":        "delete",
            "return_btn":        "edit",    # process return = edit action
            "import_btn":        "add",
            "bulk_update_btn":   "edit",
            "transfer_btn":      "edit",
            # ── customers_view ──
            "add_customer_btn":  "add",
            "update_customer_btn": "edit",
            "delete_customer_btn": "delete",
            # ── suppliers_view ──
            "add_supplier_btn":  "add",
            "update_supplier_btn": "edit",
            "delete_supplier_btn": "delete",
            # ── employees_view ──
            "add_employee_btn":  "add",
            "update_employee_btn": "edit",
            "delete_employee_btn": "delete",
            # ── services_view ──
            "add_service_btn":   "add",
            "update_service_btn": "edit",
            "delete_service_btn": "delete",
            # ── expenses_view ──
            "add_expense_btn":   "add",
            "update_expense_btn": "edit",
            "delete_expense_btn": "delete",
            # ── cash_view ──
            "add_btn":           "add",
            "update_btn":        "edit",
            "delete_btn":        "delete",
            # ── credit_view ──
            "add_credit_btn":    "add",
            "settle_btn":        "edit",
            "delete_credit_btn": "delete",
            # ── pos_view ──
            "checkout_btn":      "add",
            "void_btn":          "delete",
            "discount_btn":      "edit",
            # ── generic fallbacks ──
            "new_btn":           "add",
            "create_btn":        "add",
            "insert_btn":        "add",
            "modify_btn":        "edit",
            "apply_btn":         "edit",
            "remove_btn":        "delete",
            "erase_btn":         "delete",
        }

        perm_values = {"add": can_add, "edit": can_edit, "delete": can_delete}

        # Apply exact attribute-based permissions
        for attr, perm_type in PERM_MAP.items():
            btn = getattr(view, attr, None)
            if btn is not None:
                enabled = perm_values[perm_type]
                btn.setEnabled(enabled)
                if not enabled:
                    btn.setToolTip("اجازت نہیں / No permission")

        # ── Keyword scan for any remaining buttons not in PERM_MAP ──
        ADD_KW    = ["add", "save", "new", "create", "insert",
                     "شامل", "محفوظ", "نیا"]
        EDIT_KW   = ["edit", "update", "modify", "change", "apply",
                     "ترمیم", "اپڈیٹ", "تبدیل"]
        DELETE_KW = ["delete", "remove", "erase",
                     "حذف", "ہٹائیں", "مٹائیں"]

        from PySide6.QtWidgets import QPushButton
        handled_attrs = set(PERM_MAP.keys())

        for btn in view.findChildren(QPushButton):
            # Skip already handled buttons
            obj_name = btn.objectName()
            if obj_name in handled_attrs:
                continue

            text = btn.text().lower()
            obj  = obj_name.lower()
            key  = obj if obj else text

            if any(k in key for k in ADD_KW):
                btn.setEnabled(can_add)
                if not can_add:
                    btn.setToolTip("اجازت نہیں / No permission")
            elif any(k in key for k in EDIT_KW):
                btn.setEnabled(can_edit)
                if not can_edit:
                    btn.setToolTip("اجازت نہیں / No permission")
            elif any(k in key for k in DELETE_KW):
                btn.setEnabled(can_delete)
                if not can_delete:
                    btn.setToolTip("اجازت نہیں / No permission")

        # Store on view for runtime checks
        view._perm_can_add    = can_add
        view._perm_can_edit   = can_edit
        view._perm_can_delete = can_delete

    # ── Tab change - Users Tab lock ────────────────────────────────────
    def _on_tab_changed(self, index):
        if index == self._users_tab_index:
            if not self._auth_controller.check_admin_access(self):
                self.tab_widget.blockSignals(True)
                self.tab_widget.setCurrentIndex(0)
                self.tab_widget.blockSignals(False)
                return
        app_logger.debug(f"Tab: {index}")

    # ── Dialogs ────────────────────────────────────────────────────────
    def show_settings(self):
        try:
            from views.settings_view import SettingsDialog
            SettingsDialog(self).exec()
        except Exception as e:
            QMessageBox.warning(self, "Settings", f"Could not open settings: {e}")

    def show_about(self):
        QMessageBox.about(
            self, f"About {config.software_name()}",
            f"<b>{config.software_name()}</b><br><br>"
            f"QureshiSoft Point of Sale System<br>"
            f"Version 1.0<br>© 2025 QureshiSoft"
        )


# ── Entry point ────────────────────────────────────────────────────────
def main():
    app = QApplication(sys.argv)
    load_urdu_font()
    app.setApplicationName(config.software_name())
    app.setFont(QFont("Segoe UI", 11))

    theme_dict = getattr(config, 'current_theme', None) or {}
    theme_manager = ThemeManager()
    theme_manager.initialize(app, theme_dict)
    theme_manager.theme_changed.connect(
        lambda data: app_logger.info(f"Theme: {data.get('name', 'custom')}")
    )

    login_dlg = LoginDialog()
    if login_dlg.exec() != LoginDialog.Accepted:
        sys.exit(0)

    logged_in_user = login_dlg.logged_in_user
    app_logger.info(f"Logged in: {logged_in_user.get('username')} | role: {logged_in_user.get('role')}")

    window = MainWindow(logged_in_user=logged_in_user)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()