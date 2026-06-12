# models/cash_register.py - Cash Register Model (Complete)

import sqlite3
from typing import List, Dict, Optional
from models.base_model import BaseModel
from core.logger import app_logger


class CashRegister(BaseModel):
    """Cash Register model - manages shifts and transactions."""

    def __init__(self, db_path: str = "data/pos_database.db"):
        super().__init__(db_path, "cash_register")
        self._migrate()

    def _migrate(self):
        """Create tables if not exist."""
        try:
            with self.get_connection() as conn:
                conn.executescript('''
                    CREATE TABLE IF NOT EXISTS cash_register (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        opening_balance REAL DEFAULT 0,
                        closing_balance REAL DEFAULT 0,
                        opening_date TEXT DEFAULT (datetime('now','localtime')),
                        closing_date TEXT,
                        cashier TEXT,
                        user_id INTEGER,
                        notes TEXT
                    );
                    CREATE TABLE IF NOT EXISTS cash_transactions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        shift_id INTEGER,
                        type TEXT,
                        amount REAL DEFAULT 0,
                        reason TEXT,
                        notes TEXT,
                        cashier TEXT,
                        balance_after REAL DEFAULT 0,
                        created_at TEXT DEFAULT (datetime('now','localtime')),
                        FOREIGN KEY (shift_id) REFERENCES cash_register(id)
                    );
                ''')
                conn.commit()
        except Exception as e:
            app_logger.error(f"Cash migrate error: {e}")

    # ------------------------------------------------------------------
    # Shift Management
    # ------------------------------------------------------------------
    def open_shift(self, opening_balance: float, cashier: str, user_id: int = 1) -> int:
        try:
            qry = '''
                INSERT INTO cash_register (opening_balance, closing_balance, cashier, user_id)
                VALUES (?, ?, ?, ?)
            '''
            shift_id = self.execute_insert(qry, (opening_balance, opening_balance, cashier, user_id))
            if shift_id > 0:
                self.add_transaction(shift_id, 'shift_start', opening_balance,
                                     'Opening Balance', '', cashier, opening_balance)
                app_logger.info(f"Shift opened: ID {shift_id}")
            return shift_id
        except Exception as e:
            app_logger.error(f"open_shift error: {e}")
            return -1

    def close_shift(self, shift_id: int, closing_balance: float, cashier: str = '') -> bool:
        try:
            qry = '''
                UPDATE cash_register
                SET closing_balance=?, closing_date=datetime('now','localtime')
                WHERE id=?
            '''
            result = self.execute_update(qry, (closing_balance, shift_id))
            if result:
                self.add_transaction(shift_id, 'shift_close', closing_balance,
                                     'Closing Balance', '', cashier, closing_balance)
                app_logger.info(f"Shift closed: ID {shift_id}")
            return result
        except Exception as e:
            app_logger.error(f"close_shift error: {e}")
            return False

    def get_current_shift(self) -> Optional[Dict]:
        try:
            rows = self.execute_query(
                "SELECT * FROM cash_register WHERE closing_date IS NULL ORDER BY opening_date DESC LIMIT 1"
            )
            return rows[0] if rows else None
        except Exception as e:
            app_logger.error(f"get_current_shift error: {e}")
            return None

    def get_all_shifts(self) -> List[Dict]:
        try:
            return self.execute_query(
                "SELECT * FROM cash_register ORDER BY opening_date DESC"
            )
        except Exception as e:
            app_logger.error(f"get_all_shifts error: {e}")
            return []

    def get_shift_summary(self, shift_id: int) -> Dict:
        try:
            shift = self.execute_query(
                "SELECT * FROM cash_register WHERE id=?", (shift_id,)
            )
            if not shift:
                return {}
            s = shift[0]
            txs = self.get_transactions(shift_id=shift_id)
            total_in  = sum(t['amount'] for t in txs if t['type'] == 'cash_in')
            total_out = sum(t['amount'] for t in txs if t['type'] == 'cash_out')
            expected  = s['opening_balance'] + total_in - total_out
            return {
                'opening_balance': s['opening_balance'],
                'closing_balance': s.get('closing_balance', 0),
                'total_in':  total_in,
                'total_out': total_out,
                'expected_closing': expected,
                'variance': s.get('closing_balance', expected) - expected,
            }
        except Exception as e:
            app_logger.error(f"get_shift_summary error: {e}")
            return {}

    # ------------------------------------------------------------------
    # Transactions
    # ------------------------------------------------------------------
    def add_transaction(self, shift_id: int, tx_type: str, amount: float,
                        reason: str, notes: str, cashier: str,
                        balance_after: float) -> int:
        try:
            qry = '''
                INSERT INTO cash_transactions
                (shift_id, type, amount, reason, notes, cashier, balance_after)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            '''
            return self.execute_insert(
                qry, (shift_id, tx_type, amount, reason, notes, cashier, balance_after)
            )
        except Exception as e:
            app_logger.error(f"add_transaction error: {e}")
            return -1

    def get_transactions(self, shift_id: int = None,
                         from_date: str = None, to_date: str = None,
                         tx_type: str = None) -> List[Dict]:
        try:
            conditions = []
            params = []
            if shift_id:
                conditions.append("shift_id=?")
                params.append(shift_id)
            if from_date:
                conditions.append("created_at >= ?")
                params.append(from_date)
            if to_date:
                conditions.append("created_at <= ?")
                params.append(to_date)
            if tx_type and tx_type != 'All':
                type_map = {
                    'Shift Start': 'shift_start', 'Cash In': 'cash_in',
                    'Cash Out': 'cash_out', 'No Sale': 'no_sale',
                    'Shift Close': 'shift_close'
                }
                conditions.append("type=?")
                params.append(type_map.get(tx_type, tx_type))
            where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
            return self.execute_query(
                f"SELECT * FROM cash_transactions {where} ORDER BY created_at DESC",
                tuple(params)
            )
        except Exception as e:
            app_logger.error(f"get_transactions error: {e}")
            return []

    def search_transactions(self, query: str) -> List[Dict]:
        try:
            return self.execute_query(
                "SELECT * FROM cash_transactions "
                "WHERE reason LIKE ? OR notes LIKE ? OR cashier LIKE ? "
                "ORDER BY created_at DESC",
                (f"%{query}%", f"%{query}%", f"%{query}%")
            )
        except Exception as e:
            app_logger.error(f"search_transactions error: {e}")
            return []

    def delete_transaction(self, tx_id: int) -> bool:
        try:
            result = self.execute_update(
                "DELETE FROM cash_transactions WHERE id=?", (tx_id,)
            )
            if result:
                app_logger.info(f"Transaction deleted: ID {tx_id}")
            return result
        except Exception as e:
            app_logger.error(f"delete_transaction error: {e}")
            return False

    def get_current_balance(self, shift_id: int) -> float:
        try:
            shift = self.execute_query(
                "SELECT * FROM cash_register WHERE id=?", (shift_id,)
            )
            if not shift:
                return 0.0
            s = shift[0]
            txs = self.get_transactions(shift_id=shift_id)
            total_in  = sum(t['amount'] for t in txs if t['type'] == 'cash_in')
            total_out = sum(t['amount'] for t in txs if t['type'] == 'cash_out')
            return s['opening_balance'] + total_in - total_out
        except Exception as e:
            app_logger.error(f"get_current_balance error: {e}")
            return 0.0

    # Legacy aliases
    def open_register(self, user_id: int, opening_balance: float) -> int:
        return self.open_shift(opening_balance, '', user_id)

    def close_register(self, register_id: int, closing_balance: float) -> bool:
        return self.close_shift(register_id, closing_balance)

    def get_all(self) -> List[Dict]:
        return self.get_all_shifts()

    def get_by_id(self, register_id: int) -> Optional[Dict]:
        rows = self.execute_query("SELECT * FROM cash_register WHERE id=?", (register_id,))
        return rows[0] if rows else None

    def get_open_register(self, user_id: int) -> Optional[Dict]:
        rows = self.execute_query(
            "SELECT * FROM cash_register WHERE user_id=? AND closing_date IS NULL "
            "ORDER BY opening_date DESC LIMIT 1", (user_id,)
        )
        return rows[0] if rows else None
