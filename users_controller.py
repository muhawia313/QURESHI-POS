# controllers/users_controller.py - Users Management Controller

from PySide6.QtWidgets import QMessageBox
from PySide6.QtCore import QObject

import models.user as user_model
from models.employee import Employee
from core.logger import app_logger


class UsersController(QObject):
    """Full users management controller."""

    def __init__(self, view):
        super().__init__()
        self.view = view
        self._employee_model = Employee()
        self._setup()

    def _setup(self):
        self._refresh_admin_status()
        self._load_employees()
        self.refresh()
        self.view.bind_controller(self)

    # ── Admin Password ─────────────────────────────────────────────────
    def _refresh_admin_status(self):
        self.view.update_admin_status(user_model.admin_password_exists())

    def set_admin_password(self, new_password: str):
        if user_model.admin_password_exists():
            QMessageBox.warning(
                self.view, "Already Set / پہلے سے سیٹ",
                "Admin password already set. Use Change. / پاس ورڈ پہلے سے موجود ہے۔ تبدیل کریں۔"
            )
            return
        if user_model.set_admin_password(new_password):
            QMessageBox.information(
                self.view, "Success / کامیاب",
                "Admin password set! / ایڈمن پاس ورڈ سیٹ ہو گیا!"
            )
            self.view.clear_admin_fields()
            self._refresh_admin_status()
        else:
            QMessageBox.critical(self.view, "Error", "Failed to set password.")

    def change_admin_password(self, old_password: str, new_password: str):
        if user_model.change_admin_password(old_password, new_password):
            QMessageBox.information(
                self.view, "Success / کامیاب",
                "Password changed! / پاس ورڈ تبدیل ہو گیا!"
            )
            self.view.clear_admin_fields()
            self._refresh_admin_status()
        else:
            QMessageBox.warning(
                self.view, "Failed / ناکام",
                "Old password incorrect / پرانا پاس ورڈ غلط ہے"
            )

    def remove_admin_password(self, old_password: str):
        if user_model.remove_admin_password(old_password):
            QMessageBox.information(
                self.view, "Removed / ہٹا دیا",
                "Admin password removed. / ایڈمن پاس ورڈ ہٹا دیا گیا۔"
            )
            self.view.clear_admin_fields()
            self._refresh_admin_status()
        else:
            QMessageBox.warning(
                self.view, "Failed / ناکام",
                "Old password incorrect / پرانا پاس ورڈ غلط ہے"
            )

    # ── Employees (auto-suggest) ───────────────────────────────────────
    def _load_employees(self):
        try:
            employees = self._employee_model.get_all()
            self.view.set_employee_list(employees)
        except Exception as e:
            app_logger.error(f"_load_employees error: {e}")

    # ── Users CRUD ─────────────────────────────────────────────────────
    def add_user(self, data: dict):
        if not data.get("name") or not data.get("username"):
            QMessageBox.warning(
                self.view, "Validation / توثیق",
                "Name and Username are required / نام اور یوزر نیم ضروری ہیں"
            )
            return
        if not data.get("password"):
            QMessageBox.warning(
                self.view, "Validation / توثیق",
                "Password is required for new user / نئے صارف کے لیے پاس ورڈ ضروری ہے"
            )
            return
        result = user_model.add_user(data)
        if result == -2:
            QMessageBox.warning(
                self.view, "Duplicate / ڈپلیکیٹ",
                "Username already exists / یوزر نیم پہلے سے موجود ہے"
            )
        elif result > 0:
            QMessageBox.information(self.view, "Added / شامل", "User added! / صارف شامل ہو گیا!")
            self.view.clear_user_form()
            self.refresh()
        else:
            QMessageBox.critical(self.view, "Error", "Failed to add user.")

    def update_user(self, data: dict):
        uid = data.get("id")
        if not uid:
            QMessageBox.warning(
                self.view, "No User",
                "Select a user to edit / ترمیم کے لیے صارف منتخب کریں"
            )
            return
        if not data.get("name") or not data.get("username"):
            QMessageBox.warning(
                self.view, "Validation / توثیق",
                "Name and Username are required / نام اور یوزر نیم ضروری ہیں"
            )
            return
        if user_model.update_user(uid, data):
            QMessageBox.information(self.view, "Updated / ترمیم", "User updated! / صارف اپڈیٹ ہو گیا!")
            self.view.clear_user_form()
            self.refresh()
        else:
            QMessageBox.critical(self.view, "Error", "Failed to update user.")

    def delete_user(self, user_id: int):
        if user_model.delete_user(user_id):
            self.refresh()
        else:
            QMessageBox.critical(self.view, "Error", "Failed to delete user.")

    def load_user_for_edit(self, user_id: int):
        user = user_model.get_user_by_id(user_id)
        if user:
            self.view.load_user_into_form(user)
            perms = user_model.get_permissions(user_id)
            self.view.set_permissions(perms)

    def search_users(self, search_type: str, value: str):
        if not value.strip():
            self.refresh()
            return
        self.view.set_users_table(user_model.search_users(search_type, value))

    def refresh(self):
        self.view.set_users_table(user_model.get_all_users())

    # ── Permissions ────────────────────────────────────────────────────
    def save_permissions(self, user_id: int, perms: dict, admin_password: str):
        if user_model.admin_password_exists():
            if not user_model.verify_admin_password(admin_password):
                QMessageBox.warning(
                    self.view, "Wrong Password / غلط پاس ورڈ",
                    "Admin password incorrect / ایڈمن پاس ورڈ غلط ہے"
                )
                return
        if user_model.save_permissions(user_id, perms):
            QMessageBox.information(
                self.view, "Saved / محفوظ",
                "Permissions saved! / اجازتیں محفوظ ہو گئیں!"
            )
        else:
            QMessageBox.critical(self.view, "Error", "Failed to save permissions.")
