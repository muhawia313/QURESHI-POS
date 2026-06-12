# controllers/suppliers_controller.py
from PySide6.QtCore import QObject
from PySide6.QtWidgets import QMessageBox, QFileDialog
from views.suppliers_view import SuppliersView
from core.logger import app_logger
import os
import sys


class SuppliersController(QObject):
    def __init__(self, view: SuppliersView):
        super().__init__()
        self.view = view
        # Import service - try multiple paths
        try:
            from services.supplier_service import SupplierService
        except ImportError:
            try:
                from supplier_service import SupplierService
            except ImportError:
                # Use the uploaded file directly
                import importlib.util
                base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                spec = importlib.util.spec_from_file_location(
                    'supplier_service',
                    os.path.join(base, 'supplier_service.py'))
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                SupplierService = mod.SupplierService
        self.service = SupplierService()
        self.view.bind_controller(self)
        self.refresh()
        self._load_autocomplete()

    # ------------------------------------------------------------------ AUTOCOMPLETE
    def _load_autocomplete(self):
        try:
            suppliers = self.service.get_all()
            names  = [s.get('name','')  for s in suppliers if s.get('name')]
            phones = [s.get('phone','') for s in suppliers if s.get('phone')]
            self.view.set_supplier_names(names)
            self.view.set_phone_autocomplete(phones)
            # Also load from products table for cross-tab autocomplete
            try:
                from models.product import Product
                pm = Product()
                prods = pm.get_all()
                prod_suppliers = list({p.get('supplier','') for p in prods if p.get('supplier')})
                all_names = list(set(names + prod_suppliers))
                self.view.set_supplier_names(all_names)
            except Exception:
                pass
        except Exception as e:
            app_logger.error(f'autocomplete: {e}')

    # ------------------------------------------------------------------ CRUD
    def add_supplier(self, data: dict):
        try:
            if not data.get('name','').strip():
                QMessageBox.warning(self.view, 'Required',
                    'Supplier name is required / نام ضروری ہے')
                return
            ok, sid, msg = self.service.add_supplier(data)
            if ok:
                self.refresh()
                self.view.clear_form()
                self._load_autocomplete()
                QMessageBox.information(self.view, 'Success', msg)
            else:
                QMessageBox.warning(self.view, 'Error', msg)
        except Exception as e:
            app_logger.error(f'add_supplier: {e}')
            QMessageBox.critical(self.view, 'Error', str(e))

    def update_supplier(self, data: dict):
        try:
            if not data.get('id'):
                QMessageBox.warning(self.view, 'Select',
                    'Please select a supplier to update / پہلے سپلائر منتخب کریں')
                return
            ok, msg = self.service.update_supplier(data['id'], data)
            if ok:
                self.refresh()
                self.view.clear_form()
                QMessageBox.information(self.view, 'Success', msg)
            else:
                QMessageBox.warning(self.view, 'Error', msg)
        except Exception as e:
            app_logger.error(f'update_supplier: {e}')
            QMessageBox.critical(self.view, 'Error', str(e))

    def delete_supplier(self, supplier_id: int):
        try:
            ok, msg = self.service.delete_supplier(supplier_id)
            if ok:
                self.refresh()
                self.view.clear_form()
                QMessageBox.information(self.view, 'Deleted', msg)
            else:
                QMessageBox.warning(self.view, 'Error', msg)
        except Exception as e:
            app_logger.error(f'delete_supplier: {e}')
            QMessageBox.critical(self.view, 'Error', str(e))

    # ------------------------------------------------------------------ SEARCH
    def live_search(self, field: str, text: str):
        try:
            if not text.strip():
                self.view._render_table(self.view.all_suppliers)
                return
            results = []
            for s in self.view.all_suppliers:
                if field == 'name':
                    val = s.get('name','')
                elif field == 'phone':
                    val = s.get('phone','')
                else:
                    val = s.get('tax_no','')
                if text.lower() in val.lower():
                    results.append(s)
            self.view._render_table(results)
        except Exception as e:
            app_logger.error(f'live_search: {e}')

    # ------------------------------------------------------------------ REFRESH
    def refresh(self):
        try:
            suppliers = self.service.get_all()
            self.view.set_suppliers_table(suppliers)
            app_logger.info(f'Suppliers refreshed: {len(suppliers)}')
        except Exception as e:
            app_logger.error(f'refresh: {e}')
            QMessageBox.critical(self.view, 'Error', str(e))

    # ------------------------------------------------------------------ IMPORT / EXPORT
    def show_import_dialog(self):
        path, _ = QFileDialog.getOpenFileName(
            self.view, 'Import Suppliers', '',
            'CSV Files (*.csv);;All Files (*)')
        if not path:
            return
        ok, fail, msg = self.service.import_csv(path)
        self.refresh()
        self._load_autocomplete()
        QMessageBox.information(self.view, 'Import', msg)

    def show_export_dialog(self):
        path, _ = QFileDialog.getSaveFileName(
            self.view, 'Export Suppliers', 'suppliers.csv',
            'CSV Files (*.csv)')
        if not path:
            return
        ok, msg = self.service.export_csv(path)
        if ok:
            QMessageBox.information(self.view, 'Export', msg)
        else:
            QMessageBox.warning(self.view, 'Export Error', msg)
