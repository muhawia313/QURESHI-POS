# controllers/customers_controller.py
from PySide6.QtCore import QObject
from PySide6.QtWidgets import QMessageBox, QFileDialog
from core.logger import app_logger
import os, sys


class CustomersController(QObject):
    def __init__(self, view):
        super().__init__()
        self.view = view
        try:
            from services.customer_service import CustomerService
        except ImportError:
            import importlib.util
            base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            spec = importlib.util.spec_from_file_location(
                'customer_service', os.path.join(base, 'customer_service.py'))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            CustomerService = mod.CustomerService
        self.service = CustomerService()
        self.view.bind_controller(self)
        self.refresh()
        self._load_autocomplete()

    def _load_autocomplete(self):
        try:
            customers = self.service.get_all_customers()
            names  = [c.get('name','')  for c in customers if c.get('name')]
            phones = [c.get('phone','') for c in customers if c.get('phone')]
            self.view.set_customer_names(names)
            self.view.set_phone_autocomplete(phones)
        except Exception as e:
            app_logger.error(f'autocomplete: {e}')

    def add_customer(self, data: dict):
        try:
            ok, cid, msg = self.service.add_customer(data)
            if ok:
                self.refresh()
                self.view.clear_form()
                self._load_autocomplete()
                QMessageBox.information(self.view, 'Success', msg)
            else:
                QMessageBox.warning(self.view, 'Error', msg)
        except Exception as e:
            app_logger.error(f'add_customer: {e}')
            QMessageBox.critical(self.view, 'Error', str(e))

    def update_customer(self, data: dict):
        try:
            if not data.get('id'):
                QMessageBox.warning(self.view, 'Select',
                    'Please select a customer to update / پہلے گاہک منتخب کریں')
                return
            ok, msg = self.service.update_customer(data['id'], data)
            if ok:
                self.refresh()
                self.view.clear_form()
                QMessageBox.information(self.view, 'Success', msg)
            else:
                QMessageBox.warning(self.view, 'Error', msg)
        except Exception as e:
            app_logger.error(f'update_customer: {e}')
            QMessageBox.critical(self.view, 'Error', str(e))

    def delete_customer(self, customer_id: int):
        try:
            ok, msg = self.service.delete_customer(customer_id)
            if ok:
                self.refresh()
                self.view.clear_form()
                QMessageBox.information(self.view, 'Deleted', msg)
            else:
                QMessageBox.warning(self.view, 'Error', msg)
        except Exception as e:
            app_logger.error(f'delete_customer: {e}')
            QMessageBox.critical(self.view, 'Error', str(e))

    def live_search(self, field: str, text: str):
        try:
            if not text.strip():
                self.view._render_table(self.view.all_customers)
                return
            results = [c for c in self.view.all_customers
                       if text.lower() in str(c.get(
                           'name' if field=='name' else
                           'phone' if field=='phone' else 'id_card',
                           '')).lower()]
            self.view._render_table(results)
        except Exception as e:
            app_logger.error(f'live_search: {e}')

    def refresh(self):
        try:
            customers = self.service.get_all_customers()
            self.view.set_customers_table(customers)
        except Exception as e:
            app_logger.error(f'refresh: {e}')
            QMessageBox.critical(self.view, 'Error', str(e))

    def show_import_dialog(self):
        path, _ = QFileDialog.getOpenFileName(
            self.view, 'Import Customers', '',
            'CSV Files (*.csv);;All Files (*)')
        if not path:
            return
        ok, fail, msg = self.service.import_csv(path)
        self.refresh()
        self._load_autocomplete()
        QMessageBox.information(self.view, 'Import', msg)

    def show_export_dialog(self):
        path, _ = QFileDialog.getSaveFileName(
            self.view, 'Export Customers', 'customers.csv',
            'CSV Files (*.csv)')
        if not path:
            return
        ok, msg = self.service.export_csv(path)
        if ok:
            QMessageBox.information(self.view, 'Export', msg)
        else:
            QMessageBox.warning(self.view, 'Export Error', msg)

    def add_customer_from_pos(self, data: dict) -> int:
        """Called from POS when new customer bill is created."""
        try:
            ok, cid, msg = self.service.add_customer(data)
            if ok:
                self.refresh()
                return cid
            return -1
        except Exception as e:
            app_logger.error(f'add_customer_from_pos: {e}')
            return -1
