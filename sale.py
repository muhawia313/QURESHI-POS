# models/sale.py - Sale/Invoice model

import uuid
from typing import List, Dict, Optional
from models.base_model import BaseModel
from core.logger import app_logger


class Sale(BaseModel):
    """Sale model for managing invoices and transactions."""
    
    def __init__(self, db_path: str = "data/pos_database.db"):
        super().__init__(db_path, "sales")
    
    def generate_invoice_number(self) -> str:
        """Generate unique invoice number."""
        # Format: INV-YYYYMMDD-XXXXX
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d")
        unique_part = str(uuid.uuid4().int)[:5]
        return f"INV-{timestamp}-{unique_part}"
    
    def add(self, data: Dict) -> int:
        """Add new sale/invoice."""
        try:
            invoice_number = data.get('invoice_number') or self.generate_invoice_number()
            query = '''
                INSERT INTO sales 
                (invoice_number, customer_id, subtotal, discount_percent, discount_amount,
                 tax_percent, tax_amount, total, payment_method, amount_paid, balance_due,
                 is_credit_sale, sale_type, notes, user_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            '''
            params = (
                invoice_number,
                data.get('customer_id'),
                float(data.get('subtotal', 0)),
                float(data.get('discount_percent', 0)),
                float(data.get('discount_amount', 0)),
                float(data.get('tax_percent', 0)),
                float(data.get('tax_amount', 0)),
                float(data.get('total', 0)),
                data.get('payment_method', 'cash'),
                float(data.get('amount_paid', 0)),
                float(data.get('balance_due', 0)),
                int(data.get('is_credit_sale', 0)),
                data.get('sale_type', 'counter'),
                data.get('notes', ''),
                data.get('user_id')
            )
            sale_id = self.execute_insert(query, params)
            if sale_id > 0:
                app_logger.info(f"Sale created: {invoice_number} (ID: {sale_id})")
            return sale_id
        except Exception as e:
            app_logger.error(f"Error adding sale: {e}")
            return -1
    
    def update(self, sale_id: int, data: Dict) -> bool:
        """Update existing sale."""
        try:
            query = '''
                UPDATE sales SET
                    customer_id=?, subtotal=?, discount_percent=?, discount_amount=?,
                    tax_percent=?, tax_amount=?, total=?, payment_method=?,
                    amount_paid=?, balance_due=?, is_credit_sale=?, notes=?
                WHERE id=?
            '''
            params = (
                data.get('customer_id'),
                float(data.get('subtotal', 0)),
                float(data.get('discount_percent', 0)),
                float(data.get('discount_amount', 0)),
                float(data.get('tax_percent', 0)),
                float(data.get('tax_amount', 0)),
                float(data.get('total', 0)),
                data.get('payment_method', 'cash'),
                float(data.get('amount_paid', 0)),
                float(data.get('balance_due', 0)),
                int(data.get('is_credit_sale', 0)),
                data.get('notes', ''),
                sale_id
            )
            result = self.execute_update(query, params)
            if result:
                app_logger.info(f"Sale updated: ID {sale_id}")
            return result
        except Exception as e:
            app_logger.error(f"Error updating sale: {e}")
            return False
    
    def delete(self, sale_id: int) -> bool:
        """Delete sale."""
        try:
            query = "DELETE FROM sales WHERE id=?"
            result = self.execute_update(query, (sale_id,))
            if result:
                app_logger.info(f"Sale deleted: ID {sale_id}")
            return result
        except Exception as e:
            app_logger.error(f"Error deleting sale: {e}")
            return False
    
    def get_all(self, limit: Optional[int] = None) -> List[Dict]:
        """Get all sales."""
        try:
            query = "SELECT * FROM sales ORDER BY sale_date DESC"
            if limit:
                query += f" LIMIT {limit}"
            return self.execute_query(query)
        except Exception as e:
            app_logger.error(f"Error getting sales: {e}")
            return []
    
    def get_by_id(self, sale_id: int) -> Optional[Dict]:
        """Get sale by ID."""
        try:
            query = "SELECT * FROM sales WHERE id=?"
            results = self.execute_query(query, (sale_id,))
            return results[0] if results else None
        except Exception as e:
            app_logger.error(f"Error getting sale: {e}")
            return None
    
    def get_by_invoice_number(self, invoice_number: str) -> Optional[Dict]:
        """Get sale by invoice number."""
        try:
            query = "SELECT * FROM sales WHERE invoice_number=?"
            results = self.execute_query(query, (invoice_number,))
            return results[0] if results else None
        except Exception as e:
            app_logger.error(f"Error getting sale by invoice: {e}")
            return None
    
    def get_by_customer(self, customer_id: int) -> List[Dict]:
        """Get all sales for a customer."""
        try:
            query = "SELECT * FROM sales WHERE customer_id=? ORDER BY sale_date DESC"
            return self.execute_query(query, (customer_id,))
        except Exception as e:
            app_logger.error(f"Error getting customer sales: {e}")
            return []
    
    def search_by_date_range(self, from_date: str, to_date: str) -> List[Dict]:
        """Get sales within date range."""
        try:
            query = "SELECT * FROM sales WHERE sale_date BETWEEN ? AND ? ORDER BY sale_date DESC"
            return self.execute_query(query, (from_date, to_date))
        except Exception as e:
            app_logger.error(f"Error getting sales by date: {e}")
            return []