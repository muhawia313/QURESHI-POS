# common/theme_manager.py - Advanced theme management with modern web-like styling
"""
Theme Manager for QureshiSoft POS Application.
Supports modern flat design, light/dark themes, dynamic switching,
and handles corrupted JSON files gracefully.
"""

import json
import os
from pathlib import Path
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QPalette, QColor


class ThemeManager(QObject):
    """
    Advanced theme manager that applies modern CSS-like stylesheets (QSS)
    to the entire Qt application. Singleton pattern.
    """

    theme_changed = Signal(dict)
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if hasattr(self, '_initialized'):
            return
        super().__init__()
        self._initialized = True
        self._app = None
        self._current_theme_dict = {}
        self._current_theme_name = "default_light"
        self.themes_dir = Path(__file__).parent.parent / "config" / "themes"

    def initialize(self, app: QApplication, theme_dict: dict = None):
        """Initialize with QApplication instance and optional theme dict."""
        self._app = app
        if theme_dict:
            self._current_theme_dict = theme_dict
        else:
            self.load_theme("default_light")
        self.apply_theme()  # This calls instance method, not static

    def load_theme(self, theme_name: str) -> bool:
        """Load theme from JSON file. If file is corrupt or missing, recreate default."""
        theme_path = self.themes_dir / f"{theme_name}.json"
        self._current_theme_name = theme_name

        if theme_path.exists():
            try:
                with open(theme_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    self._current_theme_dict = data
                    return True
                else:
                    raise ValueError("Theme file does not contain a JSON object")
            except (json.JSONDecodeError, ValueError) as e:
                print(f"Error loading theme {theme_name}: {e}. Regenerating default.")
                theme_path.unlink()

        # Create default theme
        self._current_theme_dict = self._get_builtin_theme(theme_name)
        self.save_current_theme()
        return True

    def save_current_theme(self):
        """Save current theme dictionary to JSON file."""
        if not self.themes_dir.exists():
            self.themes_dir.mkdir(parents=True)
        theme_path = self.themes_dir / f"{self._current_theme_name}.json"
        try:
            with open(theme_path, 'w', encoding='utf-8') as f:
                json.dump(self._current_theme_dict, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving theme: {e}")

    def _get_builtin_theme(self, theme_name: str) -> dict:
        """Return built-in theme dictionary."""
        if theme_name == "default_dark":
            return {
                "name": "Default Dark / ڈارک تھیم",
                "primary_color": "#1e1e2f",
                "secondary_color": "#4a6fa5",
                "accent_color": "#ff7f50",
                "background_color": "#2d2d44",
                "surface_color": "#3a3a5a",
                "text_color": "#ffffff",
                "text_secondary": "#cccccc",
                "number_color": "#ff9f4a",
                "border_color": "#5a5a7a",
                "font_family": "Segoe UI, Arial",
                "font_size": 10,
                "border_radius": "8px",
                "shadow": "0 2px 4px rgba(0,0,0,0.5)"
            }
        else:  # default_light
            return {
                "name": "Default Light / لائٹ تھیم",
                "primary_color": "#2c3e50",
                "secondary_color": "#3498db",
                "accent_color": "#e74c3c",
                "background_color": "#f4f6f9",
                "surface_color": "#ffffff",
                "text_color": "#2c3e50",
                "text_secondary": "#7f8c8d",
                "number_color": "#e74c3c",
                "border_color": "#bdc3c7",
                "font_family": "Segoe UI, Arial",
                "font_size": 10,
                "border_radius": "6px",
                "shadow": "0 2px 8px rgba(0,0,0,0.1)"
            }

    def apply_theme(self, theme_dict: dict = None):
        """Apply current theme to the QApplication (instance method)."""
        if self._app is None:
            print("ThemeManager not initialized. Call initialize() first.")
            return

        if theme_dict:
            self._current_theme_dict = theme_dict

        theme = self._current_theme_dict
        if not theme:
            theme = self._get_builtin_theme("default_light")

        primary = theme.get('primary_color', '#2c3e50')
        secondary = theme.get('secondary_color', '#3498db')
        accent = theme.get('accent_color', '#e74c3c')
        bg = theme.get('background_color', '#f4f6f9')
        surface = theme.get('surface_color', '#ffffff')
        text = theme.get('text_color', '#2c3e50')
        text_secondary = theme.get('text_secondary', '#7f8c8d')
        border_color = theme.get('border_color', '#bdc3c7')
        font_family = theme.get('font_family', 'Segoe UI, Arial')
        font_size = theme.get('font_size', 10)
        radius = theme.get('border_radius', '6px')

        stylesheet = f"""
            * {{
                font-family: "{font_family}";
                font-size: {font_size}px;
            }}
            QMainWindow, QDialog, QWidget {{
                background-color: {bg};
                color: {text};
            }}
            QMenuBar {{
                background-color: {primary};
                color: white;
                spacing: 8px;
                padding: 4px;
            }}
            QMenuBar::item {{
                padding: 6px 12px;
                border-radius: {radius};
            }}
            QMenuBar::item:selected {{
                background-color: {secondary};
            }}
            QMenu {{
                background-color: {surface};
                color: {text};
                border: 1px solid {border_color};
                border-radius: {radius};
                padding: 4px;
            }}
            QMenu::item {{
                padding: 6px 24px;
                border-radius: {radius};
            }}
            QMenu::item:selected {{
                background-color: {secondary};
                color: white;
            }}
            QToolBar {{
                background-color: {primary};
                spacing: 4px;
                padding: 4px;
                border: none;
            }}
            QToolButton {{
                background-color: transparent;
                color: white;
                border: none;
                padding: 6px 10px;
                border-radius: {radius};
                margin: 2px;
            }}
            QToolButton:hover {{
                background-color: {secondary};
            }}
            QToolButton:pressed {{
                background-color: {accent};
            }}
            QToolButton:checked {{
                background-color: {secondary};
                border: 1px solid white;
            }}
            QTabWidget::pane {{
                border: 1px solid {border_color};
                background-color: {surface};
                border-radius: {radius};
                margin-top: -1px;
            }}
            QTabBar::tab {{
                background-color: {primary};
                color: white;
                padding: 8px 16px;
                margin-right: 4px;
                border-top-left-radius: {radius};
                border-top-right-radius: {radius};
            }}
            QTabBar::tab:selected {{
                background-color: {secondary};
            }}
            QTabBar::tab:hover {{
                background-color: {accent};
            }}
            QPushButton {{
                background-color: {secondary};
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: {radius};
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {primary};
            }}
            QPushButton:pressed {{
                background-color: {accent};
            }}
            QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
                border: 1px solid {border_color};
                border-radius: {radius};
                padding: 6px;
                background-color: {surface};
                color: {text};
            }}
            QLineEdit:focus, QTextEdit:focus {{
                border: 2px solid {secondary};
            }}
            QTableWidget {{
                gridline-color: {border_color};
                background-color: {surface};
                alternate-background-color: {bg};
                selection-background-color: {secondary};
                selection-color: white;
                border: 1px solid {border_color};
                border-radius: {radius};
            }}
            QHeaderView::section {{
                background-color: {primary};
                color: white;
                padding: 6px;
                border: none;
            }}
            QScrollBar:vertical {{
                background-color: {bg};
                width: 12px;
                border-radius: 6px;
            }}
            QScrollBar::handle:vertical {{
                background-color: {secondary};
                border-radius: 6px;
                min-height: 20px;
            }}
            QGroupBox {{
                border: 1px solid {border_color};
                border-radius: {radius};
                margin-top: 12px;
                padding-top: 8px;
            }}
            QStatusBar {{
                background-color: {primary};
                color: white;
                padding: 4px;
            }}
            QToolTip {{
                background-color: {primary};
                color: white;
                border: none;
                border-radius: {radius};
                padding: 4px;
            }}
        """
        self._app.setStyleSheet(stylesheet)

        # Set palette
        palette = self._app.palette()
        palette.setColor(QPalette.Window, QColor(bg))
        palette.setColor(QPalette.WindowText, QColor(text))
        palette.setColor(QPalette.Base, QColor(surface))
        palette.setColor(QPalette.Text, QColor(text))
        palette.setColor(QPalette.Button, QColor(secondary))
        palette.setColor(QPalette.ButtonText, QColor("white"))
        palette.setColor(QPalette.Highlight, QColor(secondary))
        palette.setColor(QPalette.HighlightedText, QColor("white"))
        self._app.setPalette(palette)

        self.theme_changed.emit(self._current_theme_dict)

    # ------------------------------------------------------------------
    # Compatibility static method (if needed by old code)
    # ------------------------------------------------------------------
    @staticmethod
    def apply_theme_compat(app: QApplication, theme: dict):
        """Static method for backward compatibility with old code."""
        tm = ThemeManager()
        tm._app = app
        tm._current_theme_dict = theme if theme else tm._get_builtin_theme("default_light")
        tm.apply_theme()


# Auto-fix corrupt theme files on module load
def _ensure_valid_theme_files():
    themes_dir = Path(__file__).parent.parent / "config" / "themes"
    if not themes_dir.exists():
        themes_dir.mkdir(parents=True)
    light_path = themes_dir / "default_light.json"
    dark_path = themes_dir / "default_dark.json"

    for path in (light_path, dark_path):
        if path.exists():
            try:
                with open(path, 'r') as f:
                    data = json.load(f)
                if not isinstance(data, dict) or len(data) < 5:
                    path.unlink()
            except:
                try:
                    path.unlink()
                except:
                    pass

    tm = ThemeManager()
    if not light_path.exists():
        tm._current_theme_dict = tm._get_builtin_theme("default_light")
        tm._current_theme_name = "default_light"
        tm.save_current_theme()
    if not dark_path.exists():
        tm._current_theme_dict = tm._get_builtin_theme("default_dark")
        tm._current_theme_name = "default_dark"
        tm.save_current_theme()


_ensure_valid_theme_files()

# Export a global instance
theme_manager = ThemeManager()