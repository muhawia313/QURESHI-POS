# models/expense.py - Expense Model with better category filtering
import sqlite3
from typing import Dict, List, Optional
from core.logger import app_logger


class ExpenseModel:
    def __init__(self, db_path="data/pos_database.db"):
        self.db_path = db_path
        self._create_table()
        self._ensure_columns()

    def _create_table(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS expenses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL,
                    amount REAL NOT NULL,
                    date DATE NOT NULL,
                    payment_method TEXT,
                    description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

    def _ensure_columns(self):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("PRAGMA table_info(expenses)")
            columns = [row[1] for row in cursor.fetchall()]
            if 'date' not in columns:
                if 'expense_date' in columns:
                    conn.execute("ALTER TABLE expenses ADD COLUMN date DATE")
                    conn.execute("UPDATE expenses SET date = expense_date")
                    try:
                        app_logger.info("Migrated 'expense_date' to 'date'")
                    except:
                        pass
                else:
                    conn.execute("ALTER TABLE expenses ADD COLUMN date DATE")
            if 'payment_method' not in columns:
                conn.execute("ALTER TABLE expenses ADD COLUMN payment_method TEXT")
            if 'description' not in columns:
                conn.execute("ALTER TABLE expenses ADD COLUMN description TEXT")

    def add(self, data: Dict) -> int:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute('''
                INSERT INTO expenses (category, amount, date, payment_method, description)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                data.get('category'), data.get('amount'), data.get('date'),
                data.get('payment_method'), data.get('description')
            ))
            return cursor.lastrowid

    def update(self, expense_id: int, data: Dict) -> bool:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                UPDATE expenses SET
                    category=?, amount=?, date=?, payment_method=?, description=?
                WHERE id=?
            ''', (
                data.get('category'), data.get('amount'), data.get('date'),
                data.get('payment_method'), data.get('description'), expense_id
            ))
            return True

    def delete(self, expense_id: int) -> bool:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM expenses WHERE id=?", (expense_id,))
            return True

    def get_all(self) -> List[Dict]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("SELECT * FROM expenses ORDER BY date DESC")
            return [dict(row) for row in cursor.fetchall()]

    def get_by_id(self, expense_id: int) -> Optional[Dict]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("SELECT * FROM expenses WHERE id=?", (expense_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def search(self, from_date: str, to_date: str, category: str) -> List[Dict]:
        """
        Search expenses by date range and category.
        Supports partial category matching (e.g., "Rent" will match "Rent / کرایہ").
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            params = [from_date, to_date]
            if category == "All":
                query = "SELECT * FROM expenses WHERE date BETWEEN ? AND ? ORDER BY date DESC"
                cursor = conn.execute(query, params)
            else:
                # Map common filter names to possible stored values
                # Example: "Rent" -> "Rent / کرایہ" or "Rent"
                # We'll use LIKE with wildcards to match both parts
                query = "SELECT * FROM expenses WHERE date BETWEEN ? AND ? AND category LIKE ? ORDER BY date DESC"
                # Try to match category that contains the filter word (case-insensitive)
                # Also handle exact matches for English-only entries
                like_pattern = f"%{category}%"
                # But also include the Urdu part if needed; better to use LIKE
                params.append(like_pattern)
                cursor = conn.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]