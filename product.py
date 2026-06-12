# models/product.py - Product/Stock model (Dynamic field support)

import sqlite3
from typing import List, Dict, Optional
from models.base_model import BaseModel
from core.logger import app_logger


class Product(BaseModel):
    """Product model for managing products and inventory."""

    def __init__(self, db_path: str = "data/pos_database.db"):
        super().__init__(db_path, "products")

    def _get_known_columns(self) -> set:
        """Fetch actual column names from the products table."""
        try:
            with self.get_connection() as conn:
                cursor = conn.execute("PRAGMA table_info(products)")
                return {row[1] for row in cursor.fetchall()}
        except Exception as e:
            app_logger.error(f"Error getting columns: {e}")
            return set()

    def add(self, data: Dict) -> int:
        """Dynamically insert product — only known columns."""
        try:
            cols = self._get_known_columns()
            filtered = {k: v for k, v in data.items() if k in cols and k != 'id'}
            if not filtered:
                app_logger.error("No valid columns to insert")
                return -1
            keys = list(filtered.keys())
            placeholders = ', '.join('?' for _ in keys)
            query = f"INSERT INTO products ({', '.join(keys)}) VALUES ({placeholders})"
            params = tuple(filtered[k] for k in keys)
            product_id = self.execute_insert(query, params)
            if product_id > 0:
                app_logger.info(f"Product added: {filtered.get('name', '')} (ID: {product_id})")
            return product_id
        except Exception as e:
            app_logger.error(f"Error adding product: {e}")
            return -1

    def update(self, product_id: int, data: Dict) -> bool:
        """Dynamically update product — only known columns."""
        try:
            cols = self._get_known_columns()
            filtered = {k: v for k, v in data.items() if k in cols and k != 'id'}
            if not filtered:
                return False
            set_clause = ', '.join(f"{k}=?" for k in filtered.keys())
            query = f"UPDATE products SET {set_clause}, updated_at=datetime('now','localtime') WHERE id=?"
            params = tuple(filtered[k] for k in filtered.keys()) + (product_id,)
            result = self.execute_update(query, params)
            if result:
                app_logger.info(f"Product updated: ID {product_id}")
            return result
        except Exception as e:
            app_logger.error(f"Error updating product: {e}")
            return False

    def delete(self, product_id: int) -> bool:
        """Delete product."""
        try:
            query = "DELETE FROM products WHERE id=?"
            result = self.execute_update(query, (product_id,))
            if result:
                app_logger.info(f"Product deleted: ID {product_id}")
            return result
        except Exception as e:
            app_logger.error(f"Error deleting product: {e}")
            return False

    def get_all(self, limit: Optional[int] = None) -> List[Dict]:
        """Get all products."""
        try:
            query = "SELECT * FROM products ORDER BY name"
            if limit:
                query += f" LIMIT {limit}"
            return self.execute_query(query)
        except Exception as e:
            app_logger.error(f"Error getting products: {e}")
            return []

    def get_by_id(self, product_id: int) -> Optional[Dict]:
        """Get product by ID."""
        try:
            query = "SELECT * FROM products WHERE id=?"
            results = self.execute_query(query, (product_id,))
            return results[0] if results else None
        except Exception as e:
            app_logger.error(f"Error getting product: {e}")
            return None

    def get_by_barcode(self, barcode: str) -> Optional[Dict]:
        """Get product by barcode."""
        try:
            query = "SELECT * FROM products WHERE barcode=?"
            results = self.execute_query(query, (barcode,))
            return results[0] if results else None
        except Exception as e:
            app_logger.error(f"Error getting product by barcode: {e}")
            return None

    def get_by_code(self, code: str) -> Optional[Dict]:
        """Get product by code."""
        try:
            query = "SELECT * FROM products WHERE code=?"
            results = self.execute_query(query, (code,))
            return results[0] if results else None
        except Exception as e:
            app_logger.error(f"Error getting product by code: {e}")
            return None

    def search(self, search_type: str, value: str) -> List[Dict]:
        """Search products by name, barcode, or code."""
        try:
            if search_type == "name":
                query = "SELECT * FROM products WHERE name LIKE ? ORDER BY name"
            elif search_type == "barcode":
                query = "SELECT * FROM products WHERE barcode LIKE ? ORDER BY barcode"
            else:  # code
                query = "SELECT * FROM products WHERE code LIKE ? ORDER BY code"
            return self.execute_query(query, (f"%{value}%",))
        except Exception as e:
            app_logger.error(f"Error searching products: {e}")
            return []

    def get_low_stock_products(self) -> List[Dict]:
        """Get all products with stock below threshold."""
        try:
            query = "SELECT * FROM products WHERE stock_quantity <= low_stock_alert ORDER BY stock_quantity"
            return self.execute_query(query)
        except Exception as e:
            app_logger.error(f"Error getting low stock products: {e}")
            return []

    def update_stock(self, product_id: int, quantity_change: int) -> bool:
        """Update stock quantity (positive or negative). Prevents negative stock."""
        try:
            current_stock = self.get_stock_quantity(product_id)
            new_stock = current_stock + quantity_change
            if new_stock < 0:
                app_logger.warning(f"Cannot update stock for product {product_id}: would become negative (current {current_stock}, change {quantity_change})")
                return False
            query = "UPDATE products SET stock_quantity = stock_quantity + ?, updated_at=datetime('now','localtime') WHERE id=?"
            result = self.execute_update(query, (quantity_change, product_id))
            if result:
                app_logger.info(f"Stock updated for product {product_id}: {quantity_change:+d} -> new stock {new_stock}")
            return result
        except Exception as e:
            app_logger.error(f"Error updating stock: {e}")
            return False

    def get_stock_quantity(self, product_id: int) -> int:
        """Get current stock quantity."""
        try:
            product = self.get_by_id(product_id)
            return product.get('stock_quantity', 0) if product else 0
        except Exception as e:
            app_logger.error(f"Error getting stock quantity: {e}")
            return 0

    def is_in_stock(self, product_id: int, required_qty: int) -> bool:
        """Check if product has enough stock."""
        return self.get_stock_quantity(product_id) >= required_qty
