# models/service.py  -  Service Job model (repair/service tracking)
from typing import List, Dict, Optional
from models.base_model import BaseModel
from core.logger import app_logger
import sqlite3
import random
import string


class Service(BaseModel):
    def __init__(self, db_path: str = 'data/pos_database.db'):
        super().__init__(db_path, 'services')
        self._ensure_table()
        self._ensure_columns()

    def _ensure_table(self):
        """Create services table if it doesn't exist."""
        try:
            conn = sqlite3.connect(self.db_path)
            cur  = conn.cursor()
            cur.execute('''
                CREATE TABLE IF NOT EXISTS services (
                    id             INTEGER PRIMARY KEY AUTOINCREMENT,
                    service_id     TEXT DEFAULT "",
                    name           TEXT DEFAULT "",
                    description    TEXT DEFAULT "",
                    price          REAL DEFAULT 0,
                    category       TEXT DEFAULT "",
                    customer_name  TEXT DEFAULT "",
                    customer_phone TEXT DEFAULT "",
                    device         TEXT DEFAULT "",
                    problem        TEXT DEFAULT "",
                    status         TEXT DEFAULT "Pending",
                    charge         REAL DEFAULT 0,
                    advance        REAL DEFAULT 0,
                    date_in        TEXT DEFAULT "",
                    date_out       TEXT DEFAULT "",
                    technician     TEXT DEFAULT "",
                    image_path     TEXT DEFAULT "",
                    terms          TEXT DEFAULT "",
                    created_at     TEXT DEFAULT (datetime('now','localtime')),
                    updated_at     TEXT DEFAULT (datetime('now','localtime'))
                )
            ''')
            conn.commit()
            conn.close()
        except Exception as e:
            app_logger.error(f'_ensure_table: {e}')

    def _ensure_columns(self):
        """Add missing columns to existing table."""
        extra = [
            ('service_id',    'TEXT DEFAULT ""'),
            ('customer_name', 'TEXT DEFAULT ""'),
            ('customer_phone','TEXT DEFAULT ""'),
            ('device',        'TEXT DEFAULT ""'),
            ('problem',       'TEXT DEFAULT ""'),
            ('status',        'TEXT DEFAULT "Pending"'),
            ('charge',        'REAL DEFAULT 0'),
            ('advance',       'REAL DEFAULT 0'),
            ('date_in',       'TEXT DEFAULT ""'),
            ('date_out',      'TEXT DEFAULT ""'),
            ('technician',    'TEXT DEFAULT ""'),
            ('image_path',    'TEXT DEFAULT ""'),
            ('terms',         'TEXT DEFAULT ""'),
            ('code',          'TEXT DEFAULT ""'),
        ]
        try:
            conn = sqlite3.connect(self.db_path)
            cur  = conn.cursor()
            cur.execute('PRAGMA table_info(services)')
            cols_info = cur.fetchall()
            existing = {row[1] for row in cols_info}

            # Fix: if code column exists but is NOT NULL, make it nullable
            # by recreating is not possible in SQLite, so we just ensure
            # we always provide a value for code in insert.
            for col, defn in extra:
                if col not in existing:
                    cur.execute(f'ALTER TABLE services ADD COLUMN {col} {defn}')
                    app_logger.info(f'Added column services.{col}')
            conn.commit()
            conn.close()

            # Store which columns exist for use in add()
            self._has_code_col = 'code' in existing or True
        except Exception as e:
            app_logger.error(f'_ensure_columns: {e}')
            self._has_code_col = True

    def _gen_service_id(self) -> str:
        """Generate unique service ID like SRV-A1B2C3."""
        while True:
            sid = 'SRV-' + ''.join(random.choices(
                string.ascii_uppercase + string.digits, k=6))
            existing = self.execute_query(
                'SELECT id FROM services WHERE service_id=?', (sid,))
            if not existing:
                return sid

    def _f(self, data: dict, key: str, alt: str = None) -> float:
        """Safely convert a field to float."""
        val = data.get(key) or (data.get(alt) if alt else None) or 0
        try:
            return float(str(val).replace(',', '').strip() or 0)
        except (ValueError, TypeError):
            return 0.0

    def add(self, data: Dict) -> int:
        try:
            sid = data.get('service_id') or self._gen_service_id()
            query = '''
                INSERT INTO services
                (service_id, name, description, price, category, code,
                 customer_name, customer_phone, device, problem,
                 status, charge, advance, date_in, date_out,
                 technician, image_path, terms)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            '''
            params = (
                sid,
                data.get('name', ''),
                data.get('description', data.get('problem', '')),
                self._f(data, 'price', 'charge'),
                data.get('category', ''),
                sid,                                   # code = service_id
                data.get('customer_name', ''),
                data.get('customer_phone', ''),
                data.get('device', ''),
                data.get('problem', ''),
                data.get('status', 'Pending'),
                self._f(data, 'charge'),
                self._f(data, 'advance'),
                data.get('date_in', ''),
                data.get('date_out', ''),
                data.get('technician', ''),
                data.get('image_path', ''),
                data.get('terms', ''),
            )
            rid = self.execute_insert(query, params)
            if rid > 0:
                app_logger.info(f'Service added: {sid}')
            return rid
        except Exception as e:
            app_logger.error(f'add service: {e}')
            return -1

    def update(self, service_id: int, data: Dict) -> bool:
        try:
            query = '''
                UPDATE services SET
                    name=?, description=?, price=?, category=?,
                    customer_name=?, customer_phone=?, device=?, problem=?,
                    status=?, charge=?, advance=?, date_in=?, date_out=?,
                    technician=?, image_path=?, terms=?,
                    updated_at=datetime('now','localtime')
                WHERE id=?
            '''
            params = (
                data.get('name', ''),
                data.get('description', data.get('problem', '')),
                self._f(data, 'price', 'charge'),
                data.get('category', ''),
                data.get('customer_name', ''),
                data.get('customer_phone', ''),
                data.get('device', ''),
                data.get('problem', ''),
                data.get('status', 'Pending'),
                self._f(data, 'charge'),
                self._f(data, 'advance'),
                data.get('date_in', ''),
                data.get('date_out', ''),
                data.get('technician', ''),
                data.get('image_path', ''),
                data.get('terms', ''),
                service_id,
            )
            ok = self.execute_update(query, params)
            if ok:
                app_logger.info(f'Service updated: ID {service_id}')
            return ok
        except Exception as e:
            app_logger.error(f'update service: {e}')
            return False

    def delete(self, service_id: int) -> bool:
        try:
            ok = self.execute_update(
                'DELETE FROM services WHERE id=?', (service_id,))
            if ok:
                app_logger.info(f'Service deleted: ID {service_id}')
            return ok
        except Exception as e:
            app_logger.error(f'delete service: {e}')
            return False

    def delete_multiple(self, ids: list) -> int:
        """Delete multiple service jobs. Returns count deleted."""
        count = 0
        for sid in ids:
            if self.delete(sid):
                count += 1
        return count

    def get_all(self) -> List[Dict]:
        try:
            return self.execute_query(
                'SELECT * FROM services ORDER BY created_at DESC')
        except Exception as e:
            app_logger.error(f'get_all: {e}')
            return []

    def get_by_id(self, service_id: int) -> Optional[Dict]:
        try:
            r = self.execute_query(
                'SELECT * FROM services WHERE id=?', (service_id,))
            return r[0] if r else None
        except Exception as e:
            app_logger.error(f'get_by_id: {e}')
            return None

    def search(self, field: str, value: str) -> List[Dict]:
        try:
            col_map = {
                'name':       'name',
                'customer':   'customer_name',
                'phone':      'customer_phone',
                'device':     'device',
                'status':     'status',
                'service_id': 'service_id',
            }
            col = col_map.get(field, 'name')
            return self.execute_query(
                f'SELECT * FROM services WHERE {col} LIKE ? ORDER BY created_at DESC',
                (f'%{value}%',))
        except Exception as e:
            app_logger.error(f'search: {e}')
            return []
