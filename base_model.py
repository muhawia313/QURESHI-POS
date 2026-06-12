# models/base_model.py - Base model class for all models

import sqlite3
from typing import Optional, List, Dict
from core.logger import app_logger


class BaseModel:
    """Base model class with common database operations."""
    
    def __init__(self, db_path: str = "data/pos_database.db", table_name: str = ""):
        self.db_path = db_path
        self.table_name = table_name
    
    def get_connection(self) -> sqlite3.Connection:
        """Get a database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn
    
    def execute_query(self, query: str, params: tuple = ()) -> List[Dict]:
        """Execute a SELECT query and return results."""
        try:
            with self.get_connection() as conn:
                cursor = conn.execute(query, params)
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            app_logger.error(f"Query error: {e}")
            return []
    
    def execute_update(self, query: str, params: tuple = ()) -> bool:
        """Execute an INSERT/UPDATE/DELETE query."""
        try:
            with self.get_connection() as conn:
                conn.execute(query, params)
                conn.commit()
            return True
        except Exception as e:
            app_logger.error(f"Update error: {e}")
            return False
    
    def execute_insert(self, query: str, params: tuple = ()) -> int:
        """Execute an INSERT query and return the last row ID."""
        try:
            with self.get_connection() as conn:
                cursor = conn.execute(query, params)
                conn.commit()
                return cursor.lastrowid
        except Exception as e:
            app_logger.error(f"Insert error: {e}")
            return -1
