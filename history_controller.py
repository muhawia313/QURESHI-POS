# controllers/history_controller.py - History/Transaction Log Controller
from PySide6.QtCore import QObject
from views.history_view import HistoryView
from core.logger import app_logger


class HistoryController(QObject):
    """History/Transaction log controller."""
    
    def __init__(self, view: HistoryView):
        super().__init__()
        self.view = view
        self.bind_signals()
        self.load_history()
    
    def bind_signals(self):
        """Connect view signals to controller methods."""
        try:
            if hasattr(self.view, 'search_requested'):
                self.view.search_requested.connect(self.search_history)
            if hasattr(self.view, 'filter_changed'):
                self.view.filter_changed.connect(self.filter_history)
            if hasattr(self.view, 'export_requested'):
                self.view.export_requested.connect(self.export_history)
        except Exception as e:
            app_logger.error(f"Error binding signals: {e}")
    
    def load_history(self):
        """Load transaction history."""
        try:
            app_logger.info("Loading history")
        except Exception as e:
            app_logger.error(f"Load history error: {e}")
    
    def search_history(self, search_term: str):
        """Search transaction history."""
        try:
            if search_term.strip():
                app_logger.info(f"Searching history for: {search_term}")
            else:
                self.load_history()
        except Exception as e:
            app_logger.error(f"Search history error: {e}")
    
    def filter_history(self, filter_type: str, value: str):
        """Filter history by type and value."""
        try:
            app_logger.info(f"Filtering history by {filter_type}")
        except Exception as e:
            app_logger.error(f"Filter history error: {e}")
    
    def export_history(self):
        """Export history to file."""
        try:
            app_logger.info("Exporting history")
        except Exception as e:
            app_logger.error(f"Export history error: {e}")