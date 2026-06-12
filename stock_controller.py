# controllers/stock_controller.py - Stock/Inventory Management Controller (Fully Updated + Fixed for Dynamic Form)

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtWidgets import QMessageBox, QFileDialog, QInputDialog
from PySide6.QtGui import QPixmap
from views.stock_view import StockView, AdvancedLabelDialog
from services.stock_service import StockService
from core.logger import app_logger
import tempfile
import os
import csv
import shutil
import random
import string
from datetime import datetime
import barcode
from barcode.writer import ImageWriter
from io import BytesIO
from PIL import Image as PILImage


class StockController(QObject):
    """Stock/Inventory management controller with all enhanced features."""

    # Signal emitted when a new product is successfully added (for automatic expense recording)
    product_added_for_expense = Signal(dict)

    def __init__(self, view: StockView):
        super().__init__()
        self.view = view
        self.service = StockService()

        # Caching
        self.cached_products = []
        self.cached_suppliers = {}  # {name: supplier_dict}
        self.cache_valid = False
        self.supplier_cache_valid = False
        self.signals_bound = False

        self.bind_signals()
        self.refresh_table()
        self.load_supplier_names_for_autocomplete()
        self.load_products_for_search_autocomplete()
        self.load_stock_history()

    # ------------------------------------------------------------------
    # Helper: get form widget safely from dynamic form
    # ------------------------------------------------------------------
    def _fw(self, key):
        """Safely get a form widget by field key."""
        return self.view._form_widgets.get(key)

    # ------------------------------------------------------------------
    # BARCODE GENERATION (Professional & Scannable)
    # ------------------------------------------------------------------
    def generate_professional_barcode(self, number=None, product_name=""):
        if number and len(str(number)) >= 8:
            barcode_str = str(number)
        else:
            first12 = ''.join(str(random.randint(0, 9)) for _ in range(12))

            def ean_checksum(code):
                sum_odd = sum(int(code[i]) for i in range(0, 12, 2))
                sum_even = sum(int(code[i]) for i in range(1, 12, 2))
                total = sum_odd * 3 + sum_even
                check = (10 - (total % 10)) % 10
                return str(check)

            barcode_str = first12 + ean_checksum(first12)

        from models.product import Product
        prod_model = Product()
        existing = prod_model.get_by_barcode(barcode_str)
        if existing:
            return self.generate_professional_barcode(number=None, product_name=product_name + "_")
        return barcode_str

    def generate_unique_serial(self):
        from models.product import Product
        prod_model = Product()
        while True:
            serial = "PRD-" + ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
            existing = prod_model.get_by_code(serial)
            if not existing:
                return serial

    def generate_unique_barcode(self):
        from models.product import Product
        prod_model = Product()
        while True:
            barcode_str = self.generate_professional_barcode()
            existing = prod_model.get_by_barcode(barcode_str)
            if not existing:
                return barcode_str

    # ------------------------------------------------------------------
    # Supplier Autocomplete
    # ------------------------------------------------------------------
    def load_supplier_names_for_autocomplete(self):
        try:
            from models.supplier import Supplier
            supplier_model = Supplier()
            suppliers = supplier_model.get_all()
            names = []
            phones = []
            self.cached_suppliers = {}
            for s in suppliers:
                if s.get('name'):
                    names.append(s.get('name', ''))
                    self.cached_suppliers[s.get('name', '')] = s
                if s.get('phone'):
                    phones.append(s.get('phone', ''))
            self.view.set_supplier_names(names)
            self.view.set_phone_numbers(phones)
            self.view.supplier_records = suppliers
            self.supplier_cache_valid = True
            app_logger.info(f"Loaded {len(names)} suppliers for autocomplete")
        except Exception as e:
            app_logger.error(f"Error loading suppliers: {e}")

    def on_supplier_name_changed(self, text: str):
        try:
            # Get supplier_phone widget from dynamic form
            phone_widget = self._fw('supplier_phone')
            if not phone_widget:
                return
            if not text:
                phone_widget.clear()
                return
            text = text.strip()
            if text in self.cached_suppliers:
                phone = self.cached_suppliers[text].get('phone', '')
                phone_widget.setText(phone)
            else:
                phone_widget.clear()
        except Exception as e:
            app_logger.error(f"Supplier autocomplete error: {e}")

    def _ensure_supplier_exists(self, supplier_name: str, supplier_phone: str = ""):
        if not supplier_name:
            return
        if supplier_name in self.cached_suppliers:
            return
        try:
            from models.supplier import Supplier
            supplier_model = Supplier()
            supplier_data = {
                'name': supplier_name,
                'phone': supplier_phone,
                'address': '',
                'tax_no': '',
                'notes': ''
            }
            success, _ = supplier_model.add_supplier(supplier_data)
            if success:
                app_logger.info(f"Auto-added new supplier: {supplier_name}")
                self.load_supplier_names_for_autocomplete()
        except Exception as e:
            app_logger.error(f"Error auto-adding supplier {supplier_name}: {e}")

    # ------------------------------------------------------------------
    # Load products for search autocomplete
    # ------------------------------------------------------------------
    def load_products_for_search_autocomplete(self):
        try:
            products = self.service.get_all_products()
            names = [p.get('name', '') for p in products if p.get('name')]
            categories = set()
            for p in products:
                if p.get('category'):
                    categories.add(p.get('category'))
            categories = sorted(list(categories))
            self.cached_products = products
            self.cache_valid = True
            self.view.set_search_autocomplete(names)
            self.view.set_categories(categories)
            app_logger.info(f"Loaded {len(names)} products, {len(categories)} categories")
        except Exception as e:
            app_logger.error(f"Error loading product names: {e}")

    # ------------------------------------------------------------------
    # Basic CRUD
    # ------------------------------------------------------------------
    def add_product(self, data: dict):
        try:
            if not data.get('barcode'):
                data['barcode'] = self.generate_unique_barcode()
            if not data.get('serial'):
                data['serial'] = self.generate_unique_serial()

            supplier_name = data.get('supplier', '')
            supplier_phone = data.get('supplier_phone', '')
            if supplier_name:
                self._ensure_supplier_exists(supplier_name, supplier_phone)

            success, product_id, msg = self.service.add_product(data)
            if success:
                self.cache_valid = False
                app_logger.info(f"Product added ID {product_id} (serial: {data['serial']}, barcode: {data['barcode']})")

                expense_data = {
                    'product_id': product_id,
                    'product_name': data.get('name', ''),
                    'purchase_price': float(data.get('purchase_price', 0)),
                    'barcode': data.get('barcode', ''),
                    'serial': data.get('serial', ''),
                    'supplier': supplier_name,
                    'quantity': int(data.get('stock', 0)),
                    'date': datetime.now().strftime("%Y-%m-%d")
                }
                self.product_added_for_expense.emit(expense_data)

                self.refresh_table()
                self.view.clear_form()
                QMessageBox.information(self.view, "Success", msg)
            else:
                QMessageBox.warning(self.view, "Error", msg)
        except Exception as e:
            app_logger.error(f"Add product error: {e}")
            QMessageBox.critical(self.view, "Error", str(e))

    def update_product(self, data: dict):
        try:
            product_id = data.get('id')
            if product_id:
                saved_image = (data.get('image') or '').strip()
                success, msg = self.service.update_product(product_id, data)
                if success:
                    self.cache_valid = False
                    app_logger.info(f"Product {product_id} updated")
                    self.refresh_table()
                    if saved_image:
                        for p in self.cached_products:
                            if p.get('id') == product_id:
                                p['image_path'] = saved_image
                                break
                    self.view.clear_form()
                    QMessageBox.information(self.view, "Success", msg)
                else:
                    QMessageBox.warning(self.view, "Error", msg)
        except Exception as e:
            app_logger.error(f"Update product error: {e}")
            QMessageBox.critical(self.view, "Error", str(e))

    def delete_product(self, product_id: int):
        try:
            reply = QMessageBox.question(self.view, "Confirm Delete", "Delete this product?")
            if reply == QMessageBox.StandardButton.Yes:
                success, msg = self.service.delete_product(product_id)
                if success:
                    self.cache_valid = False
                    self.refresh_table()
                    self.load_stock_history()
                    QMessageBox.information(self.view, "Success", msg)
                else:
                    QMessageBox.warning(self.view, "Error", msg)
        except Exception as e:
            app_logger.error(f"Delete product error: {e}")
            QMessageBox.critical(self.view, "Error", str(e))

    def delete_selected(self):
        """Delete selected product(s) supporting multi‑selection."""
        items = self.view.products_table.selectedItems()
        if not items:
            QMessageBox.warning(self.view, "No Selection", "Please select a product.")
            return
        rows = set(item.row() for item in items)
        pids = []
        for row in rows:
            pid_item = self.view.products_table.item(row, 0)
            if pid_item:
                try:
                    pids.append(int(pid_item.text()))
                except (ValueError, TypeError):
                    pass
        if not pids:
            return
        if len(pids) == 1:
            self.delete_product(pids[0])
        else:
            if QMessageBox.question(self.view, "Confirm Delete",
                                    f"Delete {len(pids)} selected products?",
                                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) == QMessageBox.StandardButton.No:
                return
            count = 0
            for pid in pids:
                success, _ = self.service.delete_product(pid)
                if success:
                    count += 1
            if count > 0:
                self.cache_valid = False
                self.refresh_table()
                self.load_stock_history()
                QMessageBox.information(self.view, "Success", f"Deleted {count} product(s).")

    # ------------------------------------------------------------------
    # Real-time Search
    # ------------------------------------------------------------------
    def perform_live_search(self):
        try:
            name = self.view.search_name.text().strip().lower()
            barcode_text = self.view.search_barcode.text().strip().lower()
            serial = self.view.search_serial.text().strip().lower()
            if not name and not barcode_text and not serial:
                self.refresh_table()
                return
            products = self.cached_products if (self.cache_valid and self.cached_products) else self.service.get_all_products()
            if not self.cache_valid:
                self.cached_products = products
                self.cache_valid = True
            results = []
            for p in products:
                p_name = str(p.get('name', '')).lower()
                p_barcode = str(p.get('barcode', '')).lower()
                p_serial = str(p.get('code', '')).lower()
                if ((name and name in p_name) or
                        (barcode_text and barcode_text in p_barcode) or
                        (serial and serial in p_serial)):
                    results.append(p)
            self.view.set_products_table(results)
        except Exception as e:
            app_logger.error(f"Live search error: {e}")
            QMessageBox.critical(self.view, "Error", str(e))

    def search_products(self, field: str, text: str):
        self.perform_live_search()

    # ------------------------------------------------------------------
    # Refresh
    # ------------------------------------------------------------------
    def refresh_table(self):
        try:
            products = self.service.get_all_products()
            self.cached_products = products
            self.cache_valid = True
            self.view.set_products_table(products)
            names = [p.get('name', '') for p in products if p.get('name')]
            self.view.set_search_autocomplete(names)
            app_logger.info("Products table refreshed")
        except Exception as e:
            app_logger.error(f"Refresh error: {e}")
            QMessageBox.critical(self.view, "Error", str(e))

    def refresh(self):
        self.refresh_table()

    # ------------------------------------------------------------------
    # Import / Export
    # ------------------------------------------------------------------
    def import_products(self, file_path: str):
        try:
            count = self.service.import_from_file(file_path)
            self.cache_valid = False
            self.refresh_table()
            self.load_products_for_search_autocomplete()
            QMessageBox.information(self.view, "Import", f"Imported {count} products")
        except Exception as e:
            app_logger.error(f"Import error: {e}")
            QMessageBox.critical(self.view, "Error", str(e))

    def import_products_with_mapping(self, file_path: str, field_mapping: dict):
        try:
            rows = []
            if file_path.lower().endswith(('.xlsx', '.xls')):
                try:
                    import openpyxl
                    wb = openpyxl.load_workbook(file_path, data_only=True)
                    ws = wb.active
                    headers = [str(c.value).strip() if c.value else '' for c in next(ws.iter_rows(min_row=1, max_row=1))]
                    for excel_row in ws.iter_rows(min_row=2, values_only=True):
                        rows.append(dict(zip(headers, [str(v) if v is not None else '' for v in excel_row])))
                except ImportError:
                    QMessageBox.warning(self.view, "Excel Error",
                                        "openpyxl not installed. Please install it or use CSV format.")
                    return
            else:
                for enc in ('utf-8-sig', 'utf-8', 'cp1252', 'latin-1'):
                    try:
                        with open(file_path, 'r', encoding=enc) as f:
                            reader = csv.DictReader(f)
                            rows = [dict(r) for r in reader]
                        break
                    except Exception:
                        continue

            products = []
            for row in rows:
                product = {}
                for field, col in field_mapping.items():
                    if col and col != '-- ignore --':
                        product[field] = str(row.get(col, '') or '').strip()
                if not product.get('retail_price') and product.get('sale_price'):
                    product['retail_price'] = product['sale_price']
                if not product.get('retail_price'):
                    for price_key in ('retail_price', 'sale_price', 'price', 'selling_price'):
                        val = str(row.get(price_key, '') or '').strip()
                        if val:
                            product['retail_price'] = val
                            break
                for num_field in ['purchase_price', 'retail_price', 'wholesale_price',
                                  'stock', 'low_stock', 'warranty']:
                    if num_field in product:
                        try:
                            product[num_field] = float(str(product[num_field]).replace(',', '')) if product[num_field] else 0
                        except Exception:
                            product[num_field] = 0
                if product.get('name'):
                    products.append(product)

            if not products:
                QMessageBox.warning(self.view, "Import",
                                    "No valid products found.\n\nMake sure:\n"
                                    "1. 'name' column is mapped\n"
                                    "2. File has data rows\n"
                                    "3. Correct file encoding (UTF-8 recommended)")
                return

            count = 0
            errors = []
            for p in products:
                try:
                    sup_name = p.get('supplier', '')
                    sup_phone = p.get('supplier_phone', '')
                    if sup_name:
                        self._ensure_supplier_exists(sup_name, sup_phone)
                    if not p.get('barcode'):
                        p['barcode'] = self.generate_unique_barcode()
                    if not p.get('serial'):
                        p['serial'] = self.generate_unique_serial()
                    success, _, msg = self.service.add_product(p)
                    if success:
                        expense_data = {
                            'product_id': None,
                            'product_name': p.get('name', ''),
                            'purchase_price': float(p.get('purchase_price', 0)),
                            'barcode': p.get('barcode', ''),
                            'serial': p.get('serial', ''),
                            'supplier': sup_name,
                            'quantity': int(p.get('stock', 0)),
                            'date': datetime.now().strftime("%Y-%m-%d")
                        }
                        self.product_added_for_expense.emit(expense_data)
                        count += 1
                    else:
                        errors.append(f"{p.get('name')}: {msg}")
                except Exception as ex:
                    errors.append(f"{p.get('name', '?')}: {ex}")

            self.cache_valid = False
            self.refresh_table()
            self.load_products_for_search_autocomplete()
            msg = f"Imported {count} of {len(products)} products successfully."
            if errors:
                msg += f"\n\nFailed ({len(errors)}):\n" + "\n".join(errors[:5])
            QMessageBox.information(self.view, "Import Complete", msg)
        except Exception as e:
            app_logger.error(f"Import mapping error: {e}")
            QMessageBox.critical(self.view, "Import Error", str(e))

    def export_products(self):
        try:
            file_path, _ = QFileDialog.getSaveFileName(self.view, "Export Products", "products.csv", "CSV Files (*.csv)")
            if file_path:
                self.service.export_to_file(file_path)
                QMessageBox.information(self.view, "Export", f"Exported to {file_path}")
        except Exception as e:
            app_logger.error(f"Export error: {e}")
            QMessageBox.critical(self.view, "Error", str(e))

    def export_products_with_options(self, file_path: str, selected_fields: list):
        try:
            products = self.service.get_all_products()
            with open(file_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=selected_fields)
                writer.writeheader()
                for prod in products:
                    row = {field: prod.get(field, '') for field in selected_fields}
                    writer.writerow(row)
            QMessageBox.information(self.view, "Export", f"Exported {len(products)} products")
        except Exception as e:
            app_logger.error(f"Export options error: {e}")
            QMessageBox.critical(self.view, "Error", str(e))

    # ------------------------------------------------------------------
    # Batch Update
    # ------------------------------------------------------------------
    def batch_update_products(self, criteria: dict):
        try:
            action = criteria.get('action')
            value = criteria.get('value')
            category = criteria.get('category')
            products = self.service.get_all_products()
            updated = 0
            for prod in products:
                if category and prod.get('category') != category:
                    continue
                pid = prod.get('id')
                if 'Increase Retail Price by %' in action:
                    new_price = prod.get('sale_price', 0) * (1 + value / 100)
                    self.service.update_product(pid, {'sale_price': new_price})
                    updated += 1
                elif 'Decrease Retail Price by %' in action:
                    new_price = prod.get('sale_price', 0) * (1 - value / 100)
                    self.service.update_product(pid, {'sale_price': new_price})
                    updated += 1
                elif 'Set Stock to' in action:
                    new_stock = int(value)
                    if new_stock < 0:
                        QMessageBox.warning(self.view, "Warning", "Stock cannot be negative. Operation skipped.")
                        continue
                    self.service.update_product(pid, {'stock_quantity': new_stock})
                    updated += 1
                elif 'Add to Stock' in action:
                    current = prod.get('stock_quantity', 0)
                    new_stock = current + int(value)
                    if new_stock < 0:
                        QMessageBox.warning(self.view, "Warning",
                                            f"Cannot reduce stock below zero for product {prod.get('name')}. Skipped.")
                        continue
                    self.service.update_product(pid, {'stock_quantity': new_stock})
                    updated += 1
            self.cache_valid = False
            self.refresh_table()
            QMessageBox.information(self.view, "Batch Update", f"Updated {updated} products")
        except Exception as e:
            app_logger.error(f"Batch update error: {e}")
            QMessageBox.critical(self.view, "Error", str(e))

    # ------------------------------------------------------------------
    # Backup
    # ------------------------------------------------------------------
    def backup_database(self, backup_path: str):
        try:
            db_path = 'data/pos_database.db'
            if not os.path.exists(db_path):
                db_path = 'pos.db'
            if os.path.exists(db_path):
                shutil.copy2(db_path, backup_path)
                QMessageBox.information(self.view, "Backup", f"Backed up to {backup_path}")
            else:
                QMessageBox.warning(self.view, "Backup", "Database file not found.")
        except Exception as e:
            app_logger.error(f"Backup error: {e}")
            QMessageBox.critical(self.view, "Error", str(e))

    # ------------------------------------------------------------------
    # Theme
    # ------------------------------------------------------------------
    def on_theme_changed(self, theme: str):
        app_logger.info(f"Theme changed to {theme}")

    # ------------------------------------------------------------------
    # Dashboard
    # ------------------------------------------------------------------
    def refresh_dashboard(self):
        try:
            products = self.service.get_all_products()
            total = len(products)
            low_stock_products = [p for p in products if p.get('stock_quantity', 0) <= p.get('low_stock_alert', 5)]
            low_stock_count = len(low_stock_products)
            inv_value = sum(p.get('stock_quantity', 0) * p.get('purchase_price', 0) for p in products)
            cat_data = {}
            for p in products:
                cat = p.get('category', 'Uncategorized')
                cat_data[cat] = cat_data.get(cat, 0) + 1
            self.view.update_dashboard(total, low_stock_count, inv_value, cat_data, low_stock_products)
            app_logger.info("Dashboard refreshed")
        except Exception as e:
            app_logger.error(f"Dashboard error: {e}")

    # ------------------------------------------------------------------
    # Stock Transfer
    # ------------------------------------------------------------------
    def transfer_stock(self, data: dict):
        try:
            from_product_id = data.get('from_product')
            to_product_id = data.get('to_product')
            qty = data.get('quantity')
            reason = data.get('reason', '')

            if not from_product_id or not to_product_id or qty <= 0:
                QMessageBox.warning(self.view, "Error", "Invalid transfer parameters.")
                return

            from_product = self.service.get_product_by_id(from_product_id)
            if not from_product:
                QMessageBox.warning(self.view, "Error", "Source product not found.")
                return
            current_stock = from_product.get('stock_quantity', 0)
            if current_stock < qty:
                QMessageBox.warning(self.view, "Error",
                                    f"Insufficient stock in source product (available: {current_stock})")
                return

            success1, msg1 = self.service.update_stock_quantity(from_product_id, -qty)
            if not success1:
                QMessageBox.warning(self.view, "Error", f"Failed to deduct from source: {msg1}")
                return

            success2, msg2 = self.service.update_stock_quantity(to_product_id, qty)
            if not success2:
                self.service.update_stock_quantity(from_product_id, qty)  # rollback
                QMessageBox.warning(self.view, "Error", f"Failed to add to destination: {msg2}")
                return

            self.refresh_table()
            QMessageBox.information(self.view, "Success",
                                    f"Transferred {qty} units from Product {from_product_id} to {to_product_id}. Reason: {reason}")
        except Exception as e:
            app_logger.error(f"Transfer error: {e}")
            QMessageBox.critical(self.view, "Error", str(e))

    # ------------------------------------------------------------------
    # Stock History
    # ------------------------------------------------------------------
    def load_stock_history(self):
        try:
            direction = self.view.history_type_filter.currentData()
            rows = self.service.get_all_stock_history(direction=direction)
            self.view.set_history_table(rows)
        except Exception as e:
            app_logger.error(f"Load history error: {e}")

    def show_stock_history(self, product_id: int):
        try:
            self.view._set_view('history')
        except Exception as e:
            app_logger.error(f"History error: {e}")

    # ------------------------------------------------------------------
    # Low Stock Alert
    # ------------------------------------------------------------------
    def check_low_stock(self):
        self._show_low_stock_warning()

    def auto_check_low_stock(self):
        try:
            low = self.service.get_low_stock_products()
            if low:
                msg_box = QMessageBox(self.view)
                msg_box.setWindowTitle("Low Stock Alert")
                msg_box.setText(f"There are {len(low)} low stock items.")
                msg_box.setIcon(QMessageBox.Icon.Warning)
                msg_box.setStandardButtons(QMessageBox.StandardButton.NoButton)
                QTimer.singleShot(3000, msg_box.accept)
                msg_box.show()
                app_logger.warning(f"Auto low stock alert: {len(low)} items")
        except Exception as e:
            app_logger.error(f"Auto low stock error: {e}")

    def _show_low_stock_warning(self):
        try:
            low = self.service.get_low_stock_products()
            if low:
                msg = f"Low stock items ({len(low)}):\n"
                for p in low[:15]:
                    msg += f"- {p.get('name')}: {p.get('stock_quantity')} left (alert at {p.get('low_stock_alert')})\n"
                if len(low) > 15:
                    msg += f"... and {len(low) - 15} more."
                QMessageBox.warning(self.view, "Low Stock Alert", msg)
            else:
                QMessageBox.information(self.view, "Low Stock", "No low stock items.")
        except Exception as e:
            app_logger.error(f"Low stock error: {e}")
            QMessageBox.critical(self.view, "Error", str(e))

    # ------------------------------------------------------------------
    # Process Return
    # ------------------------------------------------------------------
    def process_return(self, product_id: int, quantity: int):
        try:
            if product_id <= 0 or quantity <= 0:
                QMessageBox.warning(self.view, "Warning", "Enter valid product ID and quantity.")
                return
            # Check product was sold before allowing return
            history = self.service.get_stock_history(product_id)
            sold = any(m.get('direction') == 'OUT' for m in history)
            if not sold:
                t = self.view._t if hasattr(self.view, '_t') else (lambda en, ur: en)
                QMessageBox.warning(self.view,
                    t('Cannot Return', 'واپسی ممکن نہیں'),
                    t('This product has not been sold yet. Only sold products can be returned.',
                      'یہ پروڈکٹ ابھی تک فروخت نہیں ہوئی۔ صرف فروخت شدہ پروڈکٹس واپس کی جا سکتی ہیں۔'))
                return
            success, msg = self.service.update_stock_quantity(product_id, quantity)
            if success:
                self.refresh_table()
                QMessageBox.information(self.view, "Success", msg)
            else:
                QMessageBox.warning(self.view, "Error", msg)
        except Exception as e:
            app_logger.error(f"Return error: {e}")
            QMessageBox.critical(self.view, "Error", str(e))

    # ------------------------------------------------------------------
    # Upload Image
    # ------------------------------------------------------------------
    def upload_image(self):
        try:
            file_path, _ = QFileDialog.getOpenFileName(self.view, "Select Image", "",
                                                       "Images (*.png *.jpg *.jpeg *.bmp)")
            if file_path:
                self.view.image_path.setText(file_path)
        except Exception as e:
            app_logger.error(f"Image upload error: {e}")
            QMessageBox.critical(self.view, "Error", str(e))

    # ------------------------------------------------------------------
    # Load product (edit) and barcode scan
    # ------------------------------------------------------------------
    def load_product(self, product_id: int):
        try:
            product = self.service.get_product_by_id(product_id)
            if product:
                # Pass the full product record so the view's set_form_data can
                # populate every dynamic field by its db_field name. We also
                # include legacy keys (name, serial, stock, low_stock, batch,
                # expiry, image) so the form's fallback logic in set_form_data
                # works for any field whose db_field matches a legacy alias.
                data = dict(product)
                data.setdefault("name", product.get("name", ""))
                data.setdefault("serial", product.get("code", ""))
                data.setdefault("barcode", product.get("barcode", ""))
                data.setdefault("purchase_price", product.get("purchase_price", 0))
                data.setdefault("retail_price", product.get("sale_price", 0))
                data.setdefault("wholesale_price", product.get("wholesale_price", 0))
                data.setdefault("stock", product.get("stock_quantity", 0))
                data.setdefault("low_stock", product.get("low_stock_alert", 5))
                data.setdefault("supplier", product.get("supplier", ""))
                data.setdefault("supplier_phone", product.get("supplier_phone", ""))
                data.setdefault("warranty", product.get("warranty", 0))
                data.setdefault("category", product.get("category", ""))
                data.setdefault("batch", product.get("batch_no", ""))
                data.setdefault("expiry", product.get("expiry_date", ""))
                data.setdefault("location", product.get("location", ""))
                data.setdefault("image", product.get("image_path", ""))
                data.setdefault("image_path", product.get("image_path", ""))
                self.view.set_form_data(data)
                # Expand the form panel if collapsed
                if hasattr(self.view, '_collapsible_form') and not self.view._collapsible_form._expanded:
                    self.view._collapsible_form._toggle()
                # Focus on product name field
                name_w = self._fw('product_name')
                if name_w:
                    name_w.setFocus()
                app_logger.info(f"Loaded product {product_id} for editing")
            else:
                QMessageBox.warning(self.view, "Not Found", f"Product ID {product_id} not found.")
        except Exception as e:
            app_logger.error(f"Load product error: {e}")
            QMessageBox.critical(self.view, "Error", str(e))

    def barcode_scanned(self, barcode_val: str):
        try:
            product = self.service.get_product_by_barcode(barcode_val)
            if product:
                data = {
                    "id": product.get("id"),
                    "name": product.get("name"),
                    "serial": product.get("code", ""),
                    "barcode": product.get("barcode", ""),
                    "purchase_price": product.get("purchase_price", 0),
                    "retail_price": product.get("sale_price", 0),
                    "wholesale_price": product.get("wholesale_price", 0),
                    "stock": product.get("stock_quantity", 0),
                    "low_stock": product.get("low_stock_alert", 5),
                    "supplier": product.get("supplier", ""),
                    "supplier_phone": product.get("supplier_phone", ""),
                    "warranty": product.get("warranty", 0),
                    "category": product.get("category", ""),
                    "batch": product.get("batch_no", ""),
                    "expiry": product.get("expiry_date", ""),
                    "location": product.get("location", ""),
                    "image": product.get("image_path", "")
                }
                self.view.set_form_data(data)
                # Focus on product name field (replaces old self.view.name_edit.setFocus())
                name_w = self._fw('product_name')
                if name_w:
                    name_w.setFocus()
                app_logger.info(f"Barcode scan loaded product {product.get('id')}")
            else:
                QMessageBox.warning(self.view, "Not Found", f"No product with barcode: {barcode_val}")
        except Exception as e:
            app_logger.error(f"Barcode scan error: {e}")
            QMessageBox.critical(self.view, "Error", str(e))

    # ------------------------------------------------------------------
    # Batch Print Handler
    # ------------------------------------------------------------------
    def handle_batch_print(self, request_type: str):
        try:
            if request_type == "all":
                products = self.service.get_all_products()
            elif request_type == "selected":
                selected_rows = set()
                for item in self.view.products_table.selectedItems():
                    selected_rows.add(item.row())
                if not selected_rows:
                    QMessageBox.warning(self.view, "No Selection", "Please select products from the table.")
                    return
                products = []
                for row in selected_rows:
                    pid_item = self.view.products_table.item(row, 0)
                    if pid_item:
                        try:
                            pid = int(pid_item.text())
                            prod = self.service.get_product_by_id(pid)
                            if prod:
                                products.append(prod)
                        except (ValueError, TypeError):
                            pass
            elif request_type == "category":
                all_prods = self.service.get_all_products()
                categories = list(set(p.get('category', '') for p in all_prods if p.get('category')))
                if not categories:
                    QMessageBox.warning(self.view, "No Categories", "No categories found.")
                    return
                category, ok = QInputDialog.getItem(self.view, "Select Category", "Category:", categories, 0, False)
                if ok and category:
                    products = [p for p in all_prods if p.get('category') == category]
                else:
                    return
            elif request_type == "search":
                if hasattr(self.view, 'all_products') and self.view.all_products:
                    products = self.view.all_products
                else:
                    products = self.service.get_all_products()
            else:
                return

            if not products:
                QMessageBox.warning(self.view, "No Products", "No products to print.")
                return

            from views.stock_view import ShopBrandingManager
            shop_info = ShopBrandingManager.load()

            dialog = AdvancedLabelDialog(products, self.view, shop_info)
            dialog.exec()
        except Exception as e:
            app_logger.error(f"Batch print error: {e}")
            QMessageBox.critical(self.view, "Error", f"Failed to open label dialog: {str(e)}")

    # ------------------------------------------------------------------
    # Bind signals
    # ------------------------------------------------------------------
    def bind_signals(self):
        if self.signals_bound:
            return
        self.signals_bound = True

        # View signals
        self.view.product_saved.connect(self.add_product)
        self.view.product_updated.connect(self.update_product)
        self.view.product_deleted.connect(self.delete_product)

        # Search
        self.view.search_name.textChanged.connect(self.perform_live_search)
        self.view.search_barcode.textChanged.connect(self.perform_live_search)
        self.view.search_serial.textChanged.connect(self.perform_live_search)

        # Buttons
        self.view.refresh_btn.clicked.connect(self.refresh)
        self.view.delete_btn.clicked.connect(self.delete_selected)

        # Import / Export signals
        self.view.import_products.connect(self.import_products)
        self.view.export_products.connect(self.export_products)

        # Stock operations
        self.view.stock_transfer.connect(self.transfer_stock)
        self.view.stock_history.connect(self.show_stock_history)
        self.view.low_stock_alert.connect(self.check_low_stock)

        # Return button — connects via lambda to pick up spinbox values at click time
        self.view.return_btn.clicked.connect(
            lambda: self.process_return(
                self.view.return_product_id.value(),
                self.view.return_qty.value()
            )
        )

        # Image upload
        self.view.upload_image_btn.clicked.connect(self.upload_image)

        # Barcode & product edit
        self.view.barcode_scanned.connect(self.barcode_scanned)
        self.view.product_edit_requested.connect(self.load_product)

        # ── Dynamic form: supplier_name widget ──────────────────────
        # Connect after a short delay so dynamic form has time to build
        def _connect_supplier_widget():
            sup_w = self._fw('supplier_name')
            if sup_w:
                sup_w.textChanged.connect(self.on_supplier_name_changed)

        QTimer.singleShot(500, _connect_supplier_widget)

        # Other signals
        self.view.import_with_mapping.connect(self.import_products_with_mapping)
        self.view.export_with_options.connect(self.export_products_with_options)
        self.view.batch_update.connect(self.batch_update_products)
        self.view.backup_database.connect(self.backup_database)
        self.view.theme_changed.connect(self.on_theme_changed)
        self.view.refresh_dashboard_needed.connect(self.refresh_dashboard)
        self.view.auto_low_stock_check.connect(self.auto_check_low_stock)
        self.view.batch_print_requested.connect(self.handle_batch_print)
        self.view.history_refresh_requested.connect(self.load_stock_history)