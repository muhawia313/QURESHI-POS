# models/supplier.py
from typing import List, Dict, Optional
from models.base_model import BaseModel
from core.logger import app_logger
import sqlite3
import os


class Supplier(BaseModel):
    def __init__(self, db_path: str = 'data/pos_database.db'):
        super().__init__(db_path, 'suppliers')
        self._ensure_columns()

    def _ensure_columns(self):
        """Add missing columns if they don't exist yet."""
        extra = [
            ('bank_account', 'TEXT DEFAULT ""'),
            ('city',         'TEXT DEFAULT ""'),
            ('balance',      'REAL DEFAULT 0'),
            ('image_path',   'TEXT DEFAULT ""'),
        ]
        try:
            conn = sqlite3.connect(self.db_path)
            cur  = conn.cursor()
            cur.execute('PRAGMA table_info(suppliers)')
            existing = {row[1] for row in cur.fetchall()}
            for col, definition in extra:
                if col not in existing:
                    cur.execute(f'ALTER TABLE suppliers ADD COLUMN {col} {definition}')
                    app_logger.info(f'Added column suppliers.{col}')
            conn.commit()
            conn.close()
        except Exception as e:
            app_logger.error(f'_ensure_columns: {e}')

    def add(self, data: Dict) -> int:
        try:
            query = '''
                INSERT INTO suppliers
                (name, contact_person, phone, email, address, notes, tax_no,
                 bank_account, city, balance, image_path)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            '''
            params = (
                data.get('name', ''),
                data.get('contact_person', ''),
                data.get('phone', ''),
                data.get('email', ''),
                data.get('address', ''),
                data.get('notes', ''),
                data.get('tax_no', ''),
                data.get('bank_account', ''),
                data.get('city', ''),
                float(data.get('balance') or 0),
                data.get('image_path', ''),
            )
            sid = self.execute_insert(query, params)
            if sid > 0:
                app_logger.info(f"Supplier added: {data.get('name')} (ID:{sid})")
            return sid
        except Exception as e:
            app_logger.error(f'add supplier: {e}')
            return -1

    def update(self, supplier_id: int, data: Dict) -> bool:
        try:
            query = '''
                UPDATE suppliers SET
                    name=?, contact_person=?, phone=?, email=?, address=?,
                    notes=?, tax_no=?, bank_account=?, city=?, balance=?,
                    image_path=?,
                    updated_at=datetime('now','localtime')
                WHERE id=?
            '''
            params = (
                data.get('name', ''),
                data.get('contact_person', ''),
                data.get('phone', ''),
                data.get('email', ''),
                data.get('address', ''),
                data.get('notes', ''),
                data.get('tax_no', ''),
                data.get('bank_account', ''),
                data.get('city', ''),
                float(data.get('balance') or 0),
                data.get('image_path', ''),
                supplier_id,
            )
            result = self.execute_update(query, params)
            if result:
                app_logger.info(f'Supplier updated: ID {supplier_id}')
            return result
        except Exception as e:
            app_logger.error(f'update supplier: {e}')
            return False

    def delete(self, supplier_id: int) -> bool:
        try:
            result = self.execute_update('DELETE FROM suppliers WHERE id=?', (supplier_id,))
            if result:
                app_logger.info(f'Supplier deleted: ID {supplier_id}')
            return result
        except Exception as e:
            app_logger.error(f'delete supplier: {e}')
            return False

    def get_all(self) -> List[Dict]:
        try:
            return self.execute_query('SELECT * FROM suppliers ORDER BY name')
        except Exception as e:
            app_logger.error(f'get_all: {e}')
            return []

    def get_by_id(self, supplier_id: int) -> Optional[Dict]:
        try:
            results = self.execute_query('SELECT * FROM suppliers WHERE id=?', (supplier_id,))
            return results[0] if results else None
        except Exception as e:
            app_logger.error(f'get_by_id: {e}')
            return None

    def get_by_name(self, name: str) -> Optional[Dict]:
        try:
            results = self.execute_query('SELECT * FROM suppliers WHERE name=?', (name,))
            return results[0] if results else None
        except Exception as e:
            app_logger.error(f'get_by_name: {e}')
            return None

    def search(self, search_type: str, value: str) -> List[Dict]:
        try:
            if search_type == 'phone':
                q = 'SELECT * FROM suppliers WHERE phone LIKE ? ORDER BY phone'
            elif search_type == 'email':
                q = 'SELECT * FROM suppliers WHERE email LIKE ? ORDER BY email'
            elif search_type == 'tax':
                q = 'SELECT * FROM suppliers WHERE tax_no LIKE ? ORDER BY name'
            else:
                q = 'SELECT * FROM suppliers WHERE name LIKE ? ORDER BY name'
            return self.execute_query(q, (f'%{value}%',))
        except Exception as e:
            app_logger.error(f'search: {e}')
            return []

    def add_supplier(self, data: Dict) -> tuple:
        sid = self.add(data)
        return (True, 'Supplier added') if sid > 0 else (False, 'Failed')

    def update_supplier(self, supplier_id: int, data: Dict) -> tuple:
        ok = self.update(supplier_id, data)
        return (True, 'Updated') if ok else (False, 'Failed')

    def delete_supplier(self, supplier_id: int) -> tuple:
        ok = self.delete(supplier_id)
        return (True, 'Deleted') if ok else (False, 'Failed')
