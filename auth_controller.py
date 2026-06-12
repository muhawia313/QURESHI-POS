# auth_controller.py - auth controller# controllers/auth_controller.py - Authentication Controller

from PySide6.QtWidgets import QMessageBox
from PySide6.QtCore import QObject, Signal

import models.user as user_model
from core.logger import app_logger


class AuthController(QObject):
    """
    Handles Users Tab access lock via Admin Password.
    Call check_admin_access(parent_widget) before showing the Users tab.
    Returns True if access granted.
    """

    def __init__(self, parent=None):
        super().__init__(parent)

    def check_admin_access(self, parent_widget=None) -> bool:
        if not user_model.admin_password_exists():
            return True  # No password set - open freely

        from views.users_view import AdminPasswordDialog
        dlg = AdminPasswordDialog(
            parent_widget,
            "Users Tab / صارفین ٹیب - Admin Access"
        )
        if dlg.exec():
            pwd = dlg.get_password()
            if user_model.verify_admin_password(pwd):
                app_logger.info("Users tab: admin access granted.")
                return True
            else:
                QMessageBox.warning(
                    parent_widget,
                    "Access Denied / رسائی سے انکار",
                    "Wrong admin password / غلط ایڈمن پاس ورڈ"
                )
                app_logger.warning("Users tab: wrong admin password.")
                return False
        return False
