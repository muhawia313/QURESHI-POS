from typing import List, Dict
from models.base_model import BaseModel
from core.logger import app_logger


class StockMovement(BaseModel):
    def __init__(self, db_path: str = "data/pos_database.db"):
        super().__init__(db_path, "stock_movements")
        self._ensure_table()

    def _ensure_table(self):
        try:
            with self.get_connection() as conn:
                conn.execute(
                    """CREATE TABLE IF NOT EXISTS stock_movements (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        product_id INTEGER,
                        product_name TEXT,
                        change_qty INTEGER NOT NULL,
                        direction TEXT NOT NULL,
                        reason TEXT,
                        balance_after INTEGER,
                        created_at TEXT DEFAULT (datetime('now','localtime'))
                    )""")
                conn.commit()
        except Exception as e:
            app_logger.error(f"stock_movements create error: {e}")

    def log(self, product_id, product_name, change_qty, direction, reason='', balance_after=None) -> int:
        try:
            return self.execute_insert(
                """INSERT INTO stock_movements
                   (product_id, product_name, change_qty, direction, reason, balance_after)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (product_id, product_name, int(change_qty), direction, reason, balance_after))
        except Exception as e:
            app_logger.error(f"stock_movements log error: {e}")
            return -1

    def get_all(self, limit: int = 500) -> List[Dict]:
        try:
            return self.execute_query("SELECT * FROM stock_movements ORDER BY id DESC LIMIT ?", (limit,))
        except Exception as e:
            app_logger.error(f"stock_movements read error: {e}")
            return []

    def get_for_product(self, product_id: int, limit: int = 500) -> List[Dict]:
        try:
            return self.execute_query(
                "SELECT * FROM stock_movements WHERE product_id=? ORDER BY id DESC LIMIT ?",
                (product_id, limit))
        except Exception as e:
            app_logger.error(f"stock_movements product read error: {e}")
            return []
