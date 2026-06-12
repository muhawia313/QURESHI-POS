# database/connection.py - SQLite database connection and initialization

import sqlite3
import os
from core.logger import app_logger

class Database:
    """Manages the SQLite database connection and schema initialization."""
    
    def __init__(self, db_path: str = "data/pos_database.db", schema_path: str = "data/schema.sql"):
        """
        :param db_path: Relative or absolute path to the SQLite file.
        :param schema_path: Path to the SQL schema file.
        """
        self.db_path = db_path
        self.schema_path = schema_path
        self.conn: sqlite3.Connection = None
        self._connect()
        self._initialize_schema()

    def _connect(self):
        """Establish connection to the database (creates file if not exists)."""
        # Ensure the data directory exists
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        try:
            self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row  # Access columns by name
            self.conn.execute("PRAGMA foreign_keys = ON")  # Enable FK support
            app_logger.info(f"Database connected: {self.db_path}")
        except sqlite3.Error as e:
            app_logger.error(f"Database connection failed: {e}")
            raise

    def _initialize_schema(self):
        """Create tables if they don't exist by running the schema file."""
        if not os.path.exists(self.schema_path):
            app_logger.warning(f"Schema file not found: {self.schema_path}")
            return
        try:
            with open(self.schema_path, 'r', encoding='utf-8') as f:
                schema_sql = f.read()
            with self.conn:
                self.conn.executescript(schema_sql)
            app_logger.info("Database schema initialized successfully.")

            # Create default admin user if the table is empty
            cursor = self.conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM users")
            if cursor.fetchone()[0] == 0:
                import hashlib
                password_hash = hashlib.sha256("admin".encode()).hexdigest()
                cursor.execute(
                    "INSERT INTO users (username, password_hash, full_name, role, is_active) VALUES (?, ?, ?, ?, ?)",
                    ("admin", password_hash, "Administrator", "Admin", 1)
                )
                self.conn.commit()
                app_logger.info("Default admin user (admin/admin) created.")
        except Exception as e:
            app_logger.error(f"Failed to initialize schema: {e}")
            raise

    def get_connection(self) -> sqlite3.Connection:
        """Return the active connection."""
        return self.conn

    def close(self):
        """Close the database connection."""
        if self.conn:
            self.conn.close()
            app_logger.info("Database connection closed.")

# Global instance (to be imported by services/models)
db = Database()