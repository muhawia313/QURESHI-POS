# controllers/credit_controller.py - Credit Management Controller
from PySide6.QtCore import QObject
from PySide6.QtWidgets import QMessageBox
from views.credit_view import CreditView
from core.logger import app_logger


class CreditController(QObject):
    """Credit management controller."""
    
    def __init__(self, view: CreditView):
        super().__init__()
        self.view = view
        self.bind_signals()
    
    def bind_signals(self):
        """Connect view signals to controller methods."""
        try:
            if hasattr(self.view, 'credit_added'):
                self.view.credit_added.connect(self.add_credit)
            if hasattr(self.view, 'payment_recorded'):
                self.view.payment_recorded.connect(self.record_payment)
            if hasattr(self.view, 'credit_updated'):
                self.view.credit_updated.connect(self.update_credit)
            if hasattr(self.view, 'credit_deleted'):
                self.view.credit_deleted.connect(self.delete_credit)
            if hasattr(self.view, 'search_credits'):
                self.view.search_credits.connect(self.search_credits)
            if hasattr(self.view, 'filter_changed'):
                self.view.filter_changed.connect(self.filter_credits)
        except Exception as e:
            app_logger.error(f"Error binding signals: {e}")
    
    def add_credit(self, data: dict):
        """Add credit transaction."""
        try:
            app_logger.info("Credit added")
        except Exception as e:
            app_logger.error(f"Add credit error: {e}")
    
    def record_payment(self, data: dict):
        """Record partial/full payment."""
        try:
            app_logger.info("Payment recorded")
        except Exception as e:
            app_logger.error(f"Record payment error: {e}")
    
    def update_credit(self, data: dict):
        """Update credit record."""
        try:
            app_logger.info("Credit updated")
        except Exception as e:
            app_logger.error(f"Update credit error: {e}")
    
    def delete_credit(self, credit_id: int):
        """Delete credit record."""
        try:
            app_logger.info(f"Credit {credit_id} deleted")
        except Exception as e:
            app_logger.error(f"Delete credit error: {e}")
    
    def search_credits(self, search_type: str, value: str):
        """Search credits."""
        try:
            if value.strip():
                app_logger.info(f"Searching credits by {search_type}")
        except Exception as e:
            app_logger.error(f"Search error: {e}")
    
    def filter_credits(self, status: str):
        """Filter credits by status."""
        try:
            app_logger.info(f"Filtering credits by status: {status}")
        except Exception as e:
            app_logger.error(f"Filter error: {e}")