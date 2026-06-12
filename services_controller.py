# controllers/services_controller.py
from PySide6.QtCore import QObject
from PySide6.QtWidgets import QMessageBox, QFileDialog
from core.logger import app_logger
import csv
import os


class ServicesController(QObject):
    def __init__(self, view):
        super().__init__()
        self.view = view
        try:
            from models.service import Service
        except ImportError:
            import importlib.util
            base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            spec = importlib.util.spec_from_file_location(
                'service', os.path.join(base, 'service.py'))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            Service = mod.Service
        self.model = Service()
        self.view.bind_controller(self)
        self.refresh()
        self._load_autocomplete()

    def _load_autocomplete(self):
        try:
            jobs = self.model.get_all()
            names   = list({j.get('name','') for j in jobs if j.get('name')})
            custs   = list({j.get('customer_name','') for j in jobs if j.get('customer_name')})
            phone_map = {j.get('customer_name',''): j.get('customer_phone','')
                         for j in jobs if j.get('customer_name')}
            # Also load from customers table
            try:
                from models.customer import Customer
                cm = Customer()
                for c in cm.get_all():
                    n = c.get('name','')
                    p = c.get('phone','')
                    if n and n not in custs:
                        custs.append(n)
                    if n and p:
                        phone_map[n] = p
            except Exception:
                pass
            self.view.set_service_names(names)
            self.view.set_customer_autocomplete(custs, phone_map)
        except Exception as e:
            app_logger.error(f'autocomplete: {e}')

    def add_job(self, data: dict):
        try:
            rid = self.model.add(data)
            if rid > 0:
                # Fetch the generated service_id and show it
                job = self.model.get_by_id(rid)
                if job:
                    self.view.service_id_edit.setText(job.get('service_id',''))
                self.refresh()
                self.view.clear_form()
                self._load_autocomplete()
                QMessageBox.information(
                    self.view, 'Success',
                    f'Service job added / خدمت شامل ہو گئی  (ID: {job.get("service_id",rid) if job else rid})')
            else:
                QMessageBox.warning(self.view, 'Error', 'Failed to add service job')
        except Exception as e:
            app_logger.error(f'add_job: {e}')
            QMessageBox.critical(self.view, 'Error', str(e))

    def bulk_delete_selected(self):
        """Delete all selected rows from table."""
        selected_rows = set()
        for item in self.view.table.selectedItems():
            selected_rows.add(item.row())
        if not selected_rows:
            QMessageBox.warning(
                self.view, 'No Selection',
                'Please select rows to delete / پہلے ریکارڈ منتخب کریں')
            return
        reply = QMessageBox.question(
            self.view, 'Bulk Delete / اکٹھا حذف',
            f'Delete {len(selected_rows)} selected jobs?\n{len(selected_rows)} سروس حذف کریں؟',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return
        ids = []
        for row in selected_rows:
            item = self.view.table.item(row, 0)
            if item:
                ids.append(int(item.text()))
        count = self.model.delete_multiple(ids)
        self.refresh()
        QMessageBox.information(
            self.view, 'Deleted',
            f'Deleted {count} jobs / {count} سروس حذف ہو گئی')

    def update_job(self, data: dict):
        try:
            if not data.get('id'):
                QMessageBox.warning(self.view, 'Select',
                    'Please select a job to update / پہلے سروس منتخب کریں')
                return
            ok = self.model.update(data['id'], data)
            if ok:
                self.refresh()
                self.view.clear_form()
                QMessageBox.information(self.view, 'Success', 'Updated / اپڈیٹ ہو گیا')
            else:
                QMessageBox.warning(self.view, 'Error', 'Update failed')
        except Exception as e:
            app_logger.error(f'update_job: {e}')
            QMessageBox.critical(self.view, 'Error', str(e))

    def delete_job(self, job_id: int):
        try:
            ok = self.model.delete(job_id)
            if ok:
                self.refresh()
                self.view.clear_form()
                QMessageBox.information(self.view, 'Deleted', 'Deleted / حذف ہو گیا')
            else:
                QMessageBox.warning(self.view, 'Error', 'Delete failed')
        except Exception as e:
            app_logger.error(f'delete_job: {e}')
            QMessageBox.critical(self.view, 'Error', str(e))

    def live_search(self, field: str, text: str):
        try:
            if field == 'status' and text == 'All Status':
                self.view._render_table(self.view.all_jobs)
                return
            if not text.strip():
                self.view._render_table(self.view.all_jobs)
                return
            results = []
            for j in self.view.all_jobs:
                if field == 'name':
                    val = j.get('name','')
                elif field == 'customer':
                    val = j.get('customer_name','')
                elif field == 'status':
                    val = j.get('status','')
                else:
                    val = ''
                if text.lower() in val.lower():
                    results.append(j)
            self.view._render_table(results)
        except Exception as e:
            app_logger.error(f'live_search: {e}')

    def refresh(self):
        try:
            jobs = self.model.get_all()
            self.view.set_jobs_table(jobs)
        except Exception as e:
            app_logger.error(f'refresh: {e}')
            QMessageBox.critical(self.view, 'Error', str(e))

    def show_import_dialog(self):
        path, _ = QFileDialog.getOpenFileName(
            self.view, 'Import Services', '',
            'CSV Files (*.csv);;All Files (*)')
        if not path:
            return
        try:
            ok = fail = 0
            for enc in ('utf-8-sig','utf-8','cp1252','latin-1'):
                try:
                    with open(path, 'r', encoding=enc) as f:
                        rows = list(csv.DictReader(f))
                    break
                except Exception:
                    continue
            for row in rows:
                name = (row.get('name') or '').strip()
                if not name:
                    fail += 1
                    continue
                rid = self.model.add({
                    'name':           name,
                    'device':         row.get('device',''),
                    'problem':        row.get('problem',''),
                    'customer_name':  row.get('customer_name',''),
                    'customer_phone': row.get('customer_phone',''),
                    'charge':         row.get('charge','0'),
                    'advance':        row.get('advance','0'),
                    'status':         row.get('status','Pending'),
                    'date_in':        row.get('date_in',''),
                    'date_out':       row.get('date_out',''),
                    'technician':     row.get('technician',''),
                    'terms':          row.get('terms',''),
                })
                if rid > 0:
                    ok += 1
                else:
                    fail += 1
            self.refresh()
            self._load_autocomplete()
            QMessageBox.information(
                self.view, 'Import',
                f'Imported {ok}, Failed {fail}')
        except Exception as e:
            app_logger.error(f'import: {e}')
            QMessageBox.critical(self.view, 'Import Error', str(e))

    def show_export_dialog(self):
        path, _ = QFileDialog.getSaveFileName(
            self.view, 'Export Services', 'services.csv',
            'CSV Files (*.csv)')
        if not path:
            return
        try:
            jobs = self.model.get_all()
            fields = [
                'id','service_id','name','device','problem',
                'customer_name','customer_phone','status',
                'charge','advance','date_in','date_out',
                'technician','category','terms','image_path','created_at'
            ]
            with open(path, 'w', newline='', encoding='utf-8-sig') as f:
                w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
                w.writeheader()
                w.writerows(jobs)
            QMessageBox.information(
                self.view, 'Export',
                f'Exported {len(jobs)} service jobs')
        except Exception as e:
            app_logger.error(f'export: {e}')
            QMessageBox.warning(self.view, 'Export Error', str(e))
