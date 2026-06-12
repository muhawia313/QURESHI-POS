# models/salary.py - Salary Model (without BaseModel)
import sqlite3
from typing import Dict, List, Optional
from core.logger import app_logger


class SalaryModel:
    def __init__(self, db_path="data/pos_database.db"):
        self.db_path = db_path
        self._create_table()

    def _create_table(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS salary_payments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    employee TEXT NOT NULL,
                    designation TEXT,
                    monthly_salary REAL,
                    paid_amount REAL NOT NULL,
                    payment_date DATE NOT NULL,
                    payment_method TEXT,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

    def add(self, data: Dict) -> int:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute('''
                INSERT INTO salary_payments (
                    employee, designation, monthly_salary, paid_amount,
                    payment_date, payment_method, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                data.get('employee'), data.get('designation'), data.get('monthly_salary'),
                data.get('paid_amount'), data.get('date'), data.get('payment_method'),
                data.get('notes')
            ))
            return cursor.lastrowid

    def update(self, payment_id: int, data: Dict) -> bool:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                UPDATE salary_payments SET
                    employee=?, designation=?, monthly_salary=?, paid_amount=?,
                    payment_date=?, payment_method=?, notes=?
                WHERE id=?
            ''', (
                data.get('employee'), data.get('designation'), data.get('monthly_salary'),
                data.get('paid_amount'), data.get('date'), data.get('payment_method'),
                data.get('notes'), payment_id
            ))
            return True

    def delete(self, payment_id: int) -> bool:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM salary_payments WHERE id=?", (payment_id,))
            return True

    def get_all(self) -> List[Dict]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("SELECT * FROM salary_payments ORDER BY payment_date DESC")
            return [dict(row) for row in cursor.fetchall()]

    def get_by_id(self, payment_id: int) -> Optional[Dict]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("SELECT * FROM salary_payments WHERE id=?", (payment_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def search(self, from_date: str, to_date: str, employee_name: str) -> List[Dict]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            query = "SELECT * FROM salary_payments WHERE payment_date BETWEEN ? AND ?"
            params = [from_date, to_date]
            if employee_name:
                query += " AND employee LIKE ?"
                params.append(f"%{employee_name}%")
            query += " ORDER BY payment_date DESC"
            cursor = conn.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]