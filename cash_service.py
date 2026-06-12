# services/cash_service.py - Cash management logic

from typing import Dict, List, Optional, Tuple
from models.cash_register import CashRegister
from core.logger import app_logger


class CashService:
    """Service for handling cash register operations."""
    
    def __init__(self):
        self.cash_model = CashRegister()
    
    def open_shift(self, user_id: int, opening_balance: float) -> Tuple[bool, int, str]:
        """Open a new cash shift."""
        try:
            open_register = self.cash_model.get_open_register(user_id)
            if open_register:
                return False, -1, "User already has an open cash register"
            
            register_id = self.cash_model.open_register(user_id, opening_balance)
            if register_id > 0:
                return True, register_id, f"Cash register opened with balance: Rs. {opening_balance:.2f}"
            else:
                return False, -1, "Failed to open cash register"
        except Exception as e:
            app_logger.error(f"Error opening shift: {e}")
            return False, -1, str(e)
    
    def close_shift(self, user_id: int, closing_balance: float) -> Tuple[bool, Dict, str]:
        """Close cash shift."""
        try:
            register = self.cash_model.get_open_register(user_id)
            if not register:
                return False, {}, "No open cash register found for user"
            
            register_id = register.get('id')
            opening_balance = register.get('opening_balance', 0)
            difference = closing_balance - opening_balance
            
            result = self.cash_model.close_register(register_id, closing_balance)
            if result:
                report = {
                    'register_id': register_id,
                    'opening_balance': opening_balance,
                    'closing_balance': closing_balance,
                    'difference': difference,
                    'status': 'over' if difference > 0 else 'short' if difference < 0 else 'accurate'
                }
                message = f"Shift closed. Difference: Rs. {abs(difference):.2f} ({report['status']})"
                return True, report, message
            else:
                return False, {}, "Failed to close cash register"
        except Exception as e:
            app_logger.error(f"Error closing shift: {e}")
            return False, {}, str(e)
    
    def get_user_open_register(self, user_id: int) -> Optional[Dict]:
        """Get user's currently open register."""
        try:
            return self.cash_model.get_open_register(user_id)
        except Exception as e:
            app_logger.error(f"Error getting open register: {e}")
            return None
    
    def get_register_history(self, user_id: int) -> List[Dict]:
        """Get cash register history for a user."""
        try:
            return self.cash_model.get_by_user(user_id)
        except Exception as e:
            app_logger.error(f"Error getting register history: {e}")
            return []
    
    def get_all_registers(self) -> List[Dict]:
        """Get all cash registers."""
        try:
            return self.cash_model.get_all()
        except Exception as e:
            app_logger.error(f"Error getting all registers: {e}")
            return []