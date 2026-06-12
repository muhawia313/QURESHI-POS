# models/customer.py
from typing import List, Dict, Optional
from models.base_model import BaseModel
from core.logger import app_logger
import sqlite3


class Customer(BaseModel):
    def __init__(self, db_path: str = 'data/pos_database.db'):
        super().__init__(db_path, 'customers')
        self._ensure_columns()

    def _ensure_columns(self):
        extra = [
            ('city',        'TEXT DEFAULT ""'),
            ('id_card',     'TEXT DEFAULT ""'),
            ('dob',         'TEXT DEFAULT ""'),
            ('gender',      'TEXT DEFAULT ""'),
            ('cust_type',   'TEXT DEFAULT "Regular"'),
            ('image_path',  'TEXT DEFAULT ""'),
        ]
        try:
            conn = sqlite3.connect(self.db_path)
            cur  = conn.cursor()
            cur.execute('PRAGMA table_info(customers)')
            existing = {row[1] for row in cur.fetchall()}
            for col, defn in extra:
                if col not in existing:
                    cur.execute(f'ALTER TABLE customers ADD COLUMN {col} {defn}')
                    app_logger.info(f'Added column customers.{col}')
            conn.commit()
            conn.close()
        except Exception as e:
            app_logger.error(f'_ensure_columns: {e}')

    def add(self, data: Dict) -> int:
        try:
            query = '''
                INSERT INTO customers
                (name, phone, email, address, city, id_card, dob, gender,
                 cust_type, credit_limit, current_balance, notes, image_path)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
            '''
            params = (
                data.get('name',''),
                data.get('phone',''),
                data.get('email',''),
                data.get('address',''),
                data.get('city',''),
                data.get('id_card',''),
                data.get('dob',''),
                data.get('gender',''),
                data.get('cust_type', data.get('type','Regular')),
                float(data.get('credit_limit', 0)),
                float(data.get('current_balance', data.get('opening_balance', 0))),
                data.get('notes', data.get('remarks','')),
                data.get('image_path',''),
            )
            cid = self.execute_insert(query, params)
            if cid > 0:
                app_logger.info(f"Customer added: {data.get('name')} (ID:{cid})")
            return cid
        except Exception as e:
            app_logger.error(f'add customer: {e}')
            return -1

    def update(self, customer_id: int, data: Dict) -> bool:
        try:
            query = '''
                UPDATE customers SET
                    name=?, phone=?, email=?, address=?, city=?, id_card=?,
                    dob=?, gender=?, cust_type=?, credit_limit=?,
                    current_balance=?, notes=?, image_path=?,
                    updated_at=datetime('now','localtime')
                WHERE id=?
            '''
            params = (
                data.get('name',''),
                data.get('phone',''),
                data.get('email',''),
                data.get('address',''),
                data.get('city',''),
                data.get('id_card',''),
                data.get('dob',''),
                data.get('gender',''),
                data.get('cust_type', data.get('type','Regular')),
                float(data.get('credit_limit', 0)),
                float(data.get('current_balance', data.get('opening_balance', 0))),
                data.get('notes', data.get('remarks','')),
                data.get('image_path',''),
                customer_id,
            )
            ok = self.execute_update(query, params)
            if ok:
                app_logger.info(f'Customer updated: ID {customer_id}')
            return ok
        except Exception as e:
            app_logger.error(f'update customer: {e}')
            return False

    def delete(self, customer_id: int) -> bool:
        try:
            ok = self.execute_update('DELETE FROM customers WHERE id=?', (customer_id,))
            if ok:
                app_logger.info(f'Customer deleted: ID {customer_id}')
            return ok
        except Exception as e:
            app_logger.error(f'delete customer: {e}')
            return False

    def get_all(self) -> List[Dict]:
        try:
            return self.execute_query('SELECT * FROM customers ORDER BY name')
        except Exception as e:
            app_logger.error(f'get_all: {e}')
            return []

    def get_by_id(self, customer_id: int) -> Optional[Dict]:
        try:
            r = self.execute_query('SELECT * FROM customers WHERE id=?', (customer_id,))
            return r[0] if r else None
        except Exception as e:
            app_logger.error(f'get_by_id: {e}')
            return None

    def search(self, field: str, value: str) -> List[Dict]:
        try:
            if field == 'phone':
                q = 'SELECT * FROM customers WHERE phone LIKE ? ORDER BY name'
            elif field == 'id_card':
                q = 'SELECT * FROM customers WHERE id_card LIKE ? ORDER BY name'
            else:
                q = 'SELECT * FROM customers WHERE name LIKE ? ORDER BY name'
            return self.execute_query(q, (f'%{value}%',))
        except Exception as e:
            app_logger.error(f'search: {e}')
            return []

    def update_balance(self, customer_id: int, amount_change: float) -> bool:
        try:
            ok = self.execute_update(
                "UPDATE customers SET current_balance=current_balance+?,"
                "updated_at=datetime('now','localtime') WHERE id=?",
                (amount_change, customer_id))
            return ok
        except Exception as e:
            app_logger.error(f'update_balance: {e}')
            return False

    def get_balance(self, customer_id: int) -> float:
        c = self.get_by_id(customer_id)
        return float(c.get('current_balance', 0)) if c else 0.0

    def can_buy_on_credit(self, customer_id: int, amount: float) -> bool:
        c = self.get_by_id(customer_id)
        if not c:
            return False
        return (float(c.get('credit_limit', 0)) - float(c.get('current_balance', 0))) >= amount
