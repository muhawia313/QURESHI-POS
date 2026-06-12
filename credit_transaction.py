# models/credit_transaction.py - Credit Transaction model

from typing import List, Dict, Optional
from models.base_model import BaseModel
from core.logger import app_logger


class CreditTransaction(BaseModel):
    """CreditTransaction model for managing credit/udhaar transactions."""
    
    def __init__(self, db_path: str = "data/pos_database.db"):
        super().__init__(db_path, "credit_transactions")
    
    def add(self, data: Dict) -> int:
        """Add new credit transaction."""
        try:
            query = '''
                INSERT INTO credit_transactions 
                (customer_id, sale_id, transaction_type, amount, description, due_date, is_settled)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            '''
            params = (
                data.get('customer_id'),
                data.get('sale_id'),
                data.get('transaction_type', 'debit'),  # debit or credit
                float(data.get('amount', 0)),
                data.get('description', ''),
                data.get('due_date'),
                int(data.get('is_settled', 0))
            )
            trans_id = self.execute_insert(query, params)
            if trans_id > 0:
                app_logger.info(f"Credit transaction added: ID {trans_id}")
            return trans_id
        except Exception as e:
            app_logger.error(f"Error adding credit transaction: {e}")
            return -1
    
    def update(self, trans_id: int, data: Dict) -> bool:
        """Update existing credit transaction."""
        try:
            query = '''
                UPDATE credit_transactions SET
                    transaction_type=?, amount=?, description=?, due_date=?, is_settled=?
                WHERE id=?
            '''
            params = (
                data.get('transaction_type', 'debit'),
                float(data.get('amount', 0)),
                data.get('description', ''),
                data.get('due_date'),
                int(data.get('is_settled', 0)),
                trans_id
            )
            result = self.execute_update(query, params)
            if result:
                app_logger.info(f"Credit transaction updated: ID {trans_id}")
            return result
        except Exception as e:
            app_logger.error(f"Error updating credit transaction: {e}")
            return False
    
    def delete(self, trans_id: int) -> bool:
        """Delete credit transaction."""
        try:
            query = "DELETE FROM credit_transactions WHERE id=?"
            result = self.execute_update(query, (trans_id,))
            if result:
                app_logger.info(f"Credit transaction deleted: ID {trans_id}")
            return result
        except Exception as e:
            app_logger.error(f"Error deleting credit transaction: {e}")
            return False
    
    def get_all(self) -> List[Dict]:
        """Get all credit transactions."""
        try:
            query = "SELECT * FROM credit_transactions ORDER BY transaction_date DESC"
            return self.execute_query(query)
        except Exception as e:
            app_logger.error(f"Error getting credit transactions: {e}")
            return []
    
    def get_by_id(self, trans_id: int) -> Optional[Dict]:
        """Get credit transaction by ID."""
        try:
            query = "SELECT * FROM credit_transactions WHERE id=?"
            results = self.execute_query(query, (trans_id,))
            return results[0] if results else None
        except Exception as e:
            app_logger.error(f"Error getting credit transaction: {e}")
            return None
    
    def get_by_customer(self, customer_id: int) -> List[Dict]:
        """Get all credit transactions for a customer."""
        try:
            query = "SELECT * FROM credit_transactions WHERE customer_id=? ORDER BY transaction_date DESC"
            return self.execute_query(query, (customer_id,))
        except Exception as e:
            app_logger.error(f"Error getting customer credit transactions: {e}")
            return []
    
    def get_pending_for_customer(self, customer_id: int) -> List[Dict]:
        """Get unsettled credit transactions for a customer."""
        try:
            query = "SELECT * FROM credit_transactions WHERE customer_id=? AND is_settled=0 ORDER BY transaction_date DESC"
            return self.execute_query(query, (customer_id,))
        except Exception as e:
            app_logger.error(f"Error getting pending credit: {e}")
            return []
    
    def settle_transaction(self, trans_id: int) -> bool:
        """Mark credit transaction as settled."""
        try:
            query = "UPDATE credit_transactions SET is_settled=1 WHERE id=?"
            result = self.execute_update(query, (trans_id,))
            if result:
                app_logger.info(f"Credit transaction settled: ID {trans_id}")
            return result
        except Exception as e:
            app_logger.error(f"Error settling credit transaction: {e}")
            return False