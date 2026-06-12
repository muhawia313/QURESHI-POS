# models/sale_item.py - Sale Item (line items) model

from typing import List, Dict, Optional
from models.base_model import BaseModel
from core.logger import app_logger


class SaleItem(BaseModel):
    """SaleItem model for managing line items in sales."""
    
    def __init__(self, db_path: str = "data/pos_database.db"):
        super().__init__(db_path, "sale_items")
    
    def add(self, data: Dict) -> int:
        """Add new sale item."""
        try:
            query = '''
                INSERT INTO sale_items 
                (sale_id, product_id, service_id, item_name, quantity, unit_price,
                 discount_percent, discount_amount, line_total)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            '''
            params = (
                data.get('sale_id'),
                data.get('product_id'),
                data.get('service_id'),
                data.get('item_name', ''),
                float(data.get('quantity', 1)),
                float(data.get('unit_price', 0)),
                float(data.get('discount_percent', 0)),
                float(data.get('discount_amount', 0)),
                float(data.get('line_total', 0))
            )
            item_id = self.execute_insert(query, params)
            if item_id > 0:
                app_logger.info(f"Sale item added: {data.get('item_name')} (ID: {item_id})")
            return item_id
        except Exception as e:
            app_logger.error(f"Error adding sale item: {e}")
            return -1
    
    def update(self, item_id: int, data: Dict) -> bool:
        """Update existing sale item."""
        try:
            query = '''
                UPDATE sale_items SET
                    product_id=?, service_id=?, item_name=?, quantity=?, unit_price=?,
                    discount_percent=?, discount_amount=?, line_total=?
                WHERE id=?
            '''
            params = (
                data.get('product_id'),
                data.get('service_id'),
                data.get('item_name', ''),
                float(data.get('quantity', 1)),
                float(data.get('unit_price', 0)),
                float(data.get('discount_percent', 0)),
                float(data.get('discount_amount', 0)),
                float(data.get('line_total', 0)),
                item_id
            )
            result = self.execute_update(query, params)
            if result:
                app_logger.info(f"Sale item updated: ID {item_id}")
            return result
        except Exception as e:
            app_logger.error(f"Error updating sale item: {e}")
            return False
    
    def delete(self, item_id: int) -> bool:
        """Delete sale item."""
        try:
            query = "DELETE FROM sale_items WHERE id=?"
            result = self.execute_update(query, (item_id,))
            if result:
                app_logger.info(f"Sale item deleted: ID {item_id}")
            return result
        except Exception as e:
            app_logger.error(f"Error deleting sale item: {e}")
            return False
    
    def get_all(self) -> List[Dict]:
        """Get all sale items."""
        try:
            query = "SELECT * FROM sale_items ORDER BY sale_id"
            return self.execute_query(query)
        except Exception as e:
            app_logger.error(f"Error getting sale items: {e}")
            return []
    
    def get_by_id(self, item_id: int) -> Optional[Dict]:
        """Get sale item by ID."""
        try:
            query = "SELECT * FROM sale_items WHERE id=?"
            results = self.execute_query(query, (item_id,))
            return results[0] if results else None
        except Exception as e:
            app_logger.error(f"Error getting sale item: {e}")
            return None
    
    def get_by_sale(self, sale_id: int) -> List[Dict]:
        """Get all items for a sale."""
        try:
            query = "SELECT * FROM sale_items WHERE sale_id=? ORDER BY id"
            return self.execute_query(query, (sale_id,))
        except Exception as e:
            app_logger.error(f"Error getting sale items: {e}")
            return []
    
    def delete_by_sale(self, sale_id: int) -> bool:
        """Delete all items for a sale."""
        try:
            query = "DELETE FROM sale_items WHERE sale_id=?"
            result = self.execute_update(query, (sale_id,))
            if result:
                app_logger.info(f"Sale items deleted for sale ID {sale_id}")
            return result
        except Exception as e:
            app_logger.error(f"Error deleting sale items: {e}")
            return False