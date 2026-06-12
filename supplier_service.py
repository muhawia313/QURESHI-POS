# services/supplier_service.py
from typing import List, Dict, Optional, Tuple
from models.supplier import Supplier
from core.logger import app_logger
import csv
import os


class SupplierService:
    def __init__(self):
        self.model = Supplier()

    def add_supplier(self, data: Dict) -> Tuple[bool, int, str]:
        try:
            if not data.get('name', '').strip():
                return False, -1, 'Supplier name is required / نام ضروری ہے'
            sid = self.model.add(data)
            if sid > 0:
                return True, sid, 'Supplier added / سپلائر شامل ہو گیا'
            return False, -1, 'Failed to add supplier'
        except Exception as e:
            app_logger.error(f'add_supplier: {e}')
            return False, -1, str(e)

    def update_supplier(self, supplier_id: int, data: Dict) -> Tuple[bool, str]:
        try:
            if not data.get('name', '').strip():
                return False, 'Supplier name is required / نام ضروری ہے'
            ok = self.model.update(supplier_id, data)
            return (True, 'Updated / اپڈیٹ ہو گیا') if ok else (False, 'Update failed')
        except Exception as e:
            app_logger.error(f'update_supplier: {e}')
            return False, str(e)

    def delete_supplier(self, supplier_id: int) -> Tuple[bool, str]:
        try:
            ok = self.model.delete(supplier_id)
            return (True, 'Deleted / حذف ہو گیا') if ok else (False, 'Delete failed')
        except Exception as e:
            app_logger.error(f'delete_supplier: {e}')
            return False, str(e)

    def get_all(self) -> List[Dict]:
        try:
            return self.model.get_all()
        except Exception as e:
            app_logger.error(f'get_all: {e}')
            return []

    def get_by_id(self, sid: int) -> Optional[Dict]:
        try:
            return self.model.get_by_id(sid)
        except Exception as e:
            app_logger.error(f'get_by_id: {e}')
            return None

    def search(self, field: str, value: str) -> List[Dict]:
        try:
            return self.model.search(field, value)
        except Exception as e:
            app_logger.error(f'search: {e}')
            return []

    def export_csv(self, path: str) -> Tuple[bool, str]:
        try:
            suppliers = self.get_all()
            if not suppliers:
                return False, 'No suppliers to export'
            fields = [
                'id', 'name', 'phone', 'contact_person', 'email',
                'address', 'city', 'tax_no', 'bank_account',
                'balance', 'notes', 'image_path', 'created_at'
            ]
            with open(path, 'w', newline='', encoding='utf-8-sig') as f:
                w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
                w.writeheader()
                w.writerows(suppliers)
            return True, f'Exported {len(suppliers)} suppliers'
        except Exception as e:
            app_logger.error(f'export_csv: {e}')
            return False, str(e)

    def import_csv(self, path: str) -> Tuple[int, int, str]:
        """Returns (success_count, fail_count, message)"""
        try:
            ok = fail = 0
            for enc in ('utf-8-sig', 'utf-8', 'cp1252', 'latin-1'):
                try:
                    with open(path, 'r', encoding=enc) as f:
                        rows = list(csv.DictReader(f))
                    break
                except Exception:
                    continue
            else:
                return 0, 0, 'Could not read file'
            for row in rows:
                name = (row.get('name') or row.get('Name') or '').strip()
                if not name:
                    fail += 1
                    continue
                data = {
                    'name':           name,
                    'contact_person': row.get('contact_person',''),
                    'phone':          row.get('phone',''),
                    'email':          row.get('email',''),
                    'address':        row.get('address',''),
                    'tax_no':         row.get('tax_no',''),
                    'notes':          row.get('notes',''),
                }
                success, _, _ = self.add_supplier(data)
                if success:
                    ok += 1
                else:
                    fail += 1
            return ok, fail, f'Imported {ok}, Failed {fail}'
        except Exception as e:
            app_logger.error(f'import_csv: {e}')
            return 0, 0, str(e)
