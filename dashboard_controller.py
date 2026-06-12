# controllers/dashboard_controller.py - Dashboard Controller
from PySide6.QtCore import QObject
from views.dashboard_view import DashboardView
from core.logger import app_logger


class DashboardController(QObject):
    """Dashboard controller for displaying analytics and summaries."""
    
    def __init__(self, view: DashboardView):
        super().__init__()
        self.view = view
        self.bind_signals()
        self.load_dashboard_data()
    
    def bind_signals(self):
        """Connect view signals to controller methods."""
        try:
            if hasattr(self.view, 'refresh_requested'):
                self.view.refresh_requested.connect(self.load_dashboard_data)
        except Exception as e:
            app_logger.error(f"Error binding signals: {e}")
    
    def load_dashboard_data(self):
        """Load and display dashboard data."""
        try:
            app_logger.info("Loading dashboard data")
        except Exception as e:
            app_logger.error(f"Load dashboard error: {e}")