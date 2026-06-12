# services/customer_service.py
from typing import List, Dict, Optional, Tuple
from models.customer import Customer
from core.logger import app_logger
import csv
import os


class CustomerService:
    def __init__(self):
        self.model = Customer()

    def add_customer(self, data: Dict) -> Tuple[bool, int, str]:
        try:
            cid = self.model.add(data)
            if cid > 0:
                return True, cid, 'Customer added / گاہک شامل ہو گیا'
            return False, -1, 'Failed to add customer'
        except Exception as e:
            app_logger.error(f'add_customer: {e}')
            return False, -1, str(e)

    def update_customer(self, customer_id: int, data: Dict) -> Tuple[bool, str]:
        try:
            ok = self.model.update(customer_id, data)
            return (True, 'Updated / اپڈیٹ ہو گیا') if ok else (False, 'Update failed')
        except Exception as e:
            app_logger.error(f'update_customer: {e}')
            return False, str(e)

    def delete_customer(self, customer_id: int) -> Tuple[bool, str]:
        try:
            ok = self.model.delete(customer_id)
            return (True, 'Deleted / حذف ہو گیا') if ok else (False, 'Delete failed')
        except Exception as e:
            app_logger.error(f'delete_customer: {e}')
            return False, str(e)

    def get_all_customers(self) -> List[Dict]:
        return self.model.get_all()

    def get_customer(self, customer_id: int) -> Optional[Dict]:
        return self.model.get_by_id(customer_id)

    def search_customers(self, field: str, value: str) -> List[Dict]:
        return self.model.search(field, value)

    def get_customer_history(self, customer_id: int) -> List[Dict]:
        """Get purchase history for a customer from sales table."""
        try:
            from models.sale import Sale
            sale_model = Sale()
            q = 'SELECT * FROM sales WHERE customer_id=? ORDER BY created_at DESC'
            return sale_model.execute_query(q, (customer_id,))
        except Exception as e:
            app_logger.error(f'get_customer_history: {e}')
            return []

    def export_csv(self, path: str) -> Tuple[bool, str]:
        try:
            customers = self.get_all_customers()
            if not customers:
                return False, 'No customers to export'
            fields = [
                'id','name','phone','email','address','city',
                'id_card','dob','gender','cust_type',
                'credit_limit','current_balance','notes',
                'image_path','created_at'
            ]
            with open(path, 'w', newline='', encoding='utf-8-sig') as f:
                w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
                w.writeheader()
                w.writerows(customers)
            return True, f'Exported {len(customers)} customers'
        except Exception as e:
            app_logger.error(f'export_csv: {e}')
            return False, str(e)

    def import_csv(self, path: str) -> Tuple[int, int, str]:
        try:
            rows = []
            for enc in ('utf-8-sig','utf-8','cp1252','latin-1'):
                try:
                    with open(path, 'r', encoding=enc) as f:
                        rows = list(csv.DictReader(f))
                    break
                except Exception:
                    continue
            ok = fail = 0
            for row in rows:
                name = (row.get('name') or '').strip()
                if not name:
                    fail += 1
                    continue
                data = {
                    'name':    name,
                    'phone':   row.get('phone',''),
                    'email':   row.get('email',''),
                    'address': row.get('address',''),
                    'city':    row.get('city',''),
                    'id_card': row.get('id_card',''),
                    'notes':   row.get('notes',''),
                }
                success, _, _ = self.add_customer(data)
                if success:
                    ok += 1
                else:
                    fail += 1
            return ok, fail, f'Imported {ok}, Failed {fail}'
        except Exception as e:
            app_logger.error(f'import_csv: {e}')
            return 0, 0, str(e)
