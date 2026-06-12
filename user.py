# models/user.py - User model with Admin Password + Permissions support

import hashlib
import sqlite3
from typing import List, Dict, Optional
from core.logger import app_logger

DB_PATH = "data/pos_database.db"

MODULES = [
    "POS", "Stock", "Services", "Credit", "History",
    "Dashboard", "Customers", "Suppliers", "Expenses",
    "Cash", "Employees", "Users"
]


def _hash(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _migrate():
    """Run once at startup: add missing columns/tables to existing DB."""
    try:
        with _conn() as conn:
            # Add last_login column if missing
            cols = [r[1] for r in conn.execute("PRAGMA table_info(users)").fetchall()]
            if "last_login" not in cols:
                conn.execute("ALTER TABLE users ADD COLUMN last_login TEXT")
                conn.commit()

            # Create admin_settings table if missing
            conn.execute('''
                CREATE TABLE IF NOT EXISTS admin_settings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    key TEXT UNIQUE NOT NULL,
                    value TEXT,
                    updated_at TEXT DEFAULT (datetime('now','localtime'))
                )
            ''')

            # Create user_permissions table if missing
            conn.execute('''
                CREATE TABLE IF NOT EXISTS user_permissions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    module TEXT NOT NULL,
                    can_view INTEGER DEFAULT 0,
                    can_add INTEGER DEFAULT 0,
                    can_edit INTEGER DEFAULT 0,
                    can_delete INTEGER DEFAULT 0,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    UNIQUE(user_id, module)
                )
            ''')
            conn.commit()
    except Exception as e:
        pass  # Migration errors should not crash the app


# Run migration on import
_migrate()


def fix_admin_user():
    """Ensure default admin user exists and is active."""
    try:
        with _conn() as conn:
            row = conn.execute("SELECT id, is_active FROM users WHERE username='admin'").fetchone()
            if row:
                if not row['is_active']:
                    conn.execute("UPDATE users SET is_active=1 WHERE username='admin'")
                    conn.commit()
                    app_logger.info("Admin user re-activated.")
            else:
                # Create default admin if missing
                conn.execute(
                    "INSERT INTO users (username, password_hash, full_name, role, is_active) VALUES (?,?,?,?,1)",
                    ('admin', _hash('Admin1234'), 'Administrator', 'Admin')
                )
                conn.commit()
                app_logger.info("Default admin user created.")
    except Exception as e:
        app_logger.error(f"fix_admin_user error: {e}")


fix_admin_user()


# ── Admin Password ─────────────────────────────────────────────────────

def admin_password_exists() -> bool:
    try:
        with _conn() as conn:
            row = conn.execute(
                "SELECT value FROM admin_settings WHERE key='admin_password'"
            ).fetchone()
            return row is not None and row["value"] not in (None, "")
    except Exception as e:
        app_logger.error(f"admin_password_exists error: {e}")
        return False


def set_admin_password(new_password: str) -> bool:
    try:
        with _conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO admin_settings (key, value, updated_at) "
                "VALUES ('admin_password', ?, datetime('now','localtime'))",
                (_hash(new_password),)
            )
            conn.commit()
        app_logger.info("Admin password set.")
        return True
    except Exception as e:
        app_logger.error(f"set_admin_password error: {e}")
        return False


def verify_admin_password(password: str) -> bool:
    try:
        with _conn() as conn:
            row = conn.execute(
                "SELECT value FROM admin_settings WHERE key='admin_password'"
            ).fetchone()
            if row:
                return row["value"] == _hash(password)
        return False
    except Exception as e:
        app_logger.error(f"verify_admin_password error: {e}")
        return False


def change_admin_password(old_password: str, new_password: str) -> bool:
    if not verify_admin_password(old_password):
        return False
    return set_admin_password(new_password)


def remove_admin_password(old_password: str) -> bool:
    if not verify_admin_password(old_password):
        return False
    try:
        with _conn() as conn:
            conn.execute("DELETE FROM admin_settings WHERE key='admin_password'")
            conn.commit()
        app_logger.info("Admin password removed.")
        return True
    except Exception as e:
        app_logger.error(f"remove_admin_password error: {e}")
        return False


# ── Users CRUD ─────────────────────────────────────────────────────────

def get_all_users() -> List[Dict]:
    try:
        with _conn() as conn:
            rows = conn.execute(
                "SELECT id, username, full_name, role, is_active, last_login "
                "FROM users ORDER BY full_name"
            ).fetchall()
            return [dict(r) for r in rows]
    except Exception as e:
        app_logger.error(f"get_all_users error: {e}")
        return []


def get_user_by_id(user_id: int) -> Optional[Dict]:
    try:
        with _conn() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE id=?", (user_id,)
            ).fetchone()
            return dict(row) if row else None
    except Exception as e:
        app_logger.error(f"get_user_by_id error: {e}")
        return None


def add_user(data: Dict) -> int:
    """Returns new user ID, -2 for duplicate username, -1 for other error."""
    try:
        password_hash = _hash(data.get("password", "password"))
        with _conn() as conn:
            cursor = conn.execute(
                "INSERT INTO users (username, password_hash, full_name, role, is_active) "
                "VALUES (?, ?, ?, ?, ?)",
                (
                    data.get("username", ""),
                    password_hash,
                    data.get("name", ""),
                    data.get("role", "Cashier"),
                    1 if data.get("status", "Active").startswith("Active") else 0,
                )
            )
            conn.commit()
            uid = cursor.lastrowid
        _init_permissions(uid)
        app_logger.info(f"User added: {data.get('username')} (ID:{uid})")
        return uid
    except sqlite3.IntegrityError:
        app_logger.warning(f"Username already exists: {data.get('username')}")
        return -2
    except Exception as e:
        app_logger.error(f"add_user error: {e}")
        return -1


def update_user(user_id: int, data: Dict) -> bool:
    try:
        with _conn() as conn:
            conn.execute(
                "UPDATE users SET username=?, full_name=?, role=?, is_active=? WHERE id=?",
                (
                    data.get("username", ""),
                    data.get("name", ""),
                    data.get("role", "Cashier"),
                    1 if data.get("status", "Active").startswith("Active") else 0,
                    user_id,
                )
            )
            if data.get("password", "").strip():
                conn.execute(
                    "UPDATE users SET password_hash=? WHERE id=?",
                    (_hash(data["password"]), user_id)
                )
            conn.commit()
        app_logger.info(f"User updated: ID {user_id}")
        return True
    except Exception as e:
        app_logger.error(f"update_user error: {e}")
        return False


def delete_user(user_id: int) -> bool:
    try:
        with _conn() as conn:
            conn.execute("DELETE FROM users WHERE id=?", (user_id,))
            conn.commit()
        app_logger.info(f"User deleted: ID {user_id}")
        return True
    except Exception as e:
        app_logger.error(f"delete_user error: {e}")
        return False


def search_users(search_type: str, value: str) -> List[Dict]:
    try:
        col_map = {
            "Name / نام": "full_name",
            "Username / یوزر نیم": "username",
            "Role / کردار": "role",
        }
        col = col_map.get(search_type, "full_name")
        with _conn() as conn:
            rows = conn.execute(
                f"SELECT id, username, full_name, role, is_active, last_login "
                f"FROM users WHERE {col} LIKE ? ORDER BY full_name",
                (f"%{value}%",)
            ).fetchall()
            return [dict(r) for r in rows]
    except Exception as e:
        app_logger.error(f"search_users error: {e}")
        return []


def authenticate(username: str, password: str) -> Optional[Dict]:
    try:
        with _conn() as conn:
            # Check without is_active filter first to give better error
            row = conn.execute(
                "SELECT * FROM users WHERE username=?", (username,)
            ).fetchone()
            if row:
                user = dict(row)
                if user.get("password_hash") == _hash(password):
                    if not user.get("is_active", 1):
                        app_logger.warning(f"Inactive user tried to login: {username}")
                        return None
                    conn.execute(
                        "UPDATE users SET last_login=datetime('now','localtime') WHERE id=?",
                        (user["id"],)
                    )
                    conn.commit()
                    app_logger.info(f"User authenticated: {username}")
                    return user
            app_logger.warning(f"Authentication failed for: {username}")
        return None
    except Exception as e:
        app_logger.error(f"authenticate error: {e}")
        return None


# ── Permissions ────────────────────────────────────────────────────────

def _init_permissions(user_id: int):
    """Create default (all False) permission rows for a new user."""
    try:
        with _conn() as conn:
            for module in MODULES:
                conn.execute(
                    "INSERT OR IGNORE INTO user_permissions "
                    "(user_id, module, can_view, can_add, can_edit, can_delete) "
                    "VALUES (?, ?, 0, 0, 0, 0)",
                    (user_id, module)
                )
            conn.commit()
    except Exception as e:
        app_logger.error(f"_init_permissions error: {e}")


def get_permissions(user_id: int) -> Dict:
    """Return {module: {view, add, edit, delete}} for a user."""
    try:
        with _conn() as conn:
            rows = conn.execute(
                "SELECT module, can_view, can_add, can_edit, can_delete "
                "FROM user_permissions WHERE user_id=?",
                (user_id,)
            ).fetchall()
            result = {}
            for r in rows:
                result[r["module"]] = {
                    "view": bool(r["can_view"]),
                    "add": bool(r["can_add"]),
                    "edit": bool(r["can_edit"]),
                    "delete": bool(r["can_delete"]),
                }
            for m in MODULES:
                if m not in result:
                    result[m] = {"view": False, "add": False, "edit": False, "delete": False}
            return result
    except Exception as e:
        app_logger.error(f"get_permissions error: {e}")
        return {}


def save_permissions(user_id: int, perms: Dict) -> bool:
    try:
        with _conn() as conn:
            for module, p in perms.items():
                conn.execute(
                    "INSERT OR REPLACE INTO user_permissions "
                    "(user_id, module, can_view, can_add, can_edit, can_delete) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (
                        user_id, module,
                        int(p.get("view", False)),
                        int(p.get("add", False)),
                        int(p.get("edit", False)),
                        int(p.get("delete", False)),
                    )
                )
            conn.commit()
        app_logger.info(f"Permissions saved for user ID {user_id}")
        return True
    except Exception as e:
        app_logger.error(f"save_permissions error: {e}")
        return False
