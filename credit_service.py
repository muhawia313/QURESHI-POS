# services/credit_service.py - Credit/Udhaar management logic

from typing import List, Dict, Optional, Tuple
from models.credit_transaction import CreditTransaction
from models.customer import Customer
from core.logger import app_logger
from datetime import datetime, timedelta


class CreditService:
    """Service for handling credit/udhaar transactions."""
    
    def __init__(self):
        self.credit_model = CreditTransaction()
        self.customer_model = Customer()
    
    def get_customer_credit(self, customer_id: int) -> Dict:
        """Get credit summary for a customer."""
        try:
            customer = self.customer_model.get_by_id(customer_id)
            if not customer:
                return {}
            
            pending = self.credit_model.get_pending_for_customer(customer_id)
            pending_amount = sum(float(t.get('amount', 0)) for t in pending if t.get('transaction_type') == 'debit')
            
            return {
                'customer_id': customer_id,
                'customer_name': customer.get('name'),
                'credit_limit': customer.get('credit_limit', 0),
                'current_balance': customer.get('current_balance', 0),
                'available_credit': customer.get('credit_limit', 0) - customer.get('current_balance', 0),
                'pending_transactions': len(pending),
                'pending_amount': pending_amount
            }
        except Exception as e:
            app_logger.error(f"Error getting customer credit: {e}")
            return {}
    
    def add_credit_transaction(self, customer_id: int, amount: float, trans_type: str = 'debit',
                              description: str = '', due_date: Optional[str] = None, sale_id: Optional[int] = None) -> Tuple[bool, int, str]:
        """Add a credit transaction."""
        try:
            if not due_date:
                due_date = (datetime.now() + timedelta(days=30)).strftime('%Y-%m-%d')
            
            data = {
                'customer_id': customer_id,
                'amount': amount,
                'transaction_type': trans_type,
                'description': description,
                'due_date': due_date,
                'sale_id': sale_id,
                'is_settled': 0
            }
            
            trans_id = self.credit_model.add(data)
            if trans_id > 0:
                return True, trans_id, "Credit transaction added"
            else:
                return False, -1, "Failed to add credit transaction"
        except Exception as e:
            app_logger.error(f"Error adding credit transaction: {e}")
            return False, -1, str(e)
    
    def settle_credit(self, customer_id: int, amount: float) -> Tuple[bool, str]:
        """Settle customer credit."""
        try:
            # Get pending transactions
            pending = self.credit_model.get_pending_for_customer(customer_id)
            if not pending:
                return False, "No pending credit transactions"
            
            remaining_amount = amount
            settled_count = 0
            
            # Mark transactions as settled until amount is exhausted
            for trans in pending:
                if remaining_amount <= 0:
                    break
                
                if trans.get('transaction_type') == 'debit':
                    trans_amount = float(trans.get('amount', 0))
                    if remaining_amount >= trans_amount:
                        self.credit_model.settle_transaction(trans.get('id'))
                        remaining_amount -= trans_amount
                        settled_count += 1
            
            # Update customer balance
            self.customer_model.update_balance(customer_id, -amount)
            
            # Create credit transaction for payment
            self.credit_model.add({
                'customer_id': customer_id,
                'transaction_type': 'credit',
                'amount': amount,
                'description': f'Credit payment - Amount: {amount:.2f}',
                'is_settled': 1
            })
            
            message = f"Credit settled: {settled_count} transactions, Amount: {amount:.2f}"
            app_logger.info(message)
            return True, message
        except Exception as e:
            app_logger.error(f"Error settling credit: {e}")
            return False, str(e)
    
    def get_pending_credits(self) -> List[Dict]:
        """Get all pending credits across all customers."""
        try:
            return self.credit_model.get_all()
        except Exception as e:
            app_logger.error(f"Error getting pending credits: {e}")
            return []
    
    def get_overdue_credits(self, days: int = 30) -> List[Dict]:
        """Get credits overdue by specified days."""
        try:
            cutoff_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
            all_credits = self.credit_model.get_all()
            overdue = [
                c for c in all_credits
                if c.get('is_settled') == 0 and c.get('due_date') and c.get('due_date') < cutoff_date
            ]
            return overdue
        except Exception as e:
            app_logger.error(f"Error getting overdue credits: {e}")
            return []
    
    def get_credit_report(self) -> Dict:
        """Generate credit/udhaar report."""
        try:
            all_credits = self.credit_model.get_all()
            
            total_credit = sum(
                float(c.get('amount', 0))
                for c in all_credits if c.get('transaction_type') == 'debit' and c.get('is_settled') == 0
            )
            
            report = {
                'total_pending_credits': total_credit,
                'total_transactions': len(all_credits),
                'overdue_30_days': len(self.get_overdue_credits(30)),
                'overdue_60_days': len(self.get_overdue_credits(60))
            }
            return report
        except Exception as e:
            app_logger.error(f"Error generating credit report: {e}")
            return {}