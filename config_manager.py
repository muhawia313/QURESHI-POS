# config_manager.py - JSON config loader/saver# core/config_manager.py - Load and manage JSON configuration files

import json
import os
from typing import Any, Dict

class ConfigManager:
    """
    Manages application configuration by loading and saving JSON files.
    Supports shop_info, settings, and themes.
    """

    def __init__(self, config_dir: str = "config"):
        """
        :param config_dir: Path to the configuration folder.
        """
        self.config_dir = config_dir
        self._shop_info: Dict[str, Any] = {}
        self._settings: Dict[str, Any] = {}
        self._current_theme: Dict[str, Any] = {}
        self._themes: Dict[str, Dict[str, Any]] = {}

        # Ensure config directory exists
        os.makedirs(self.config_dir, exist_ok=True)
        os.makedirs(os.path.join(self.config_dir, "themes"), exist_ok=True)

        # Load all configurations
        self.reload_all()

    # -----------------------------------------------------------------
    # Shop Info
    # -----------------------------------------------------------------
    @property
    def shop_info(self) -> Dict[str, Any]:
        return self._shop_info

    def shop_name(self) -> str:
        return self._shop_info.get("shop_name", "")

    def software_name(self) -> str:
        return self._shop_info.get("software_name", "QureshiSoft POS")

    # -----------------------------------------------------------------
    # Settings
    # -----------------------------------------------------------------
    @property
    def settings(self) -> Dict[str, Any]:
        return self._settings

    def get_setting(self, key: str, default: Any = None) -> Any:
        return self._settings.get(key, default)

    # -----------------------------------------------------------------
    # Themes
    # -----------------------------------------------------------------
    @property
    def current_theme(self) -> Dict[str, Any]:
        return self._current_theme

    def load_theme(self, theme_name: str):
        """Switch to a different theme by name (without .json)."""
        if theme_name in self._themes:
            self._current_theme = self._themes[theme_name]
        else:
            # Fallback to first available theme
            if self._themes:
                self._current_theme = next(iter(self._themes.values()))
            else:
                self._current_theme = {
                    "mode": "light",
                    "primary_color": "#2c3e50",
                    "secondary_color": "#3498db",
                    "background_color": "#ecf0f1",
                    "text_color": "#2c3e50",
                    "number_color": "#e74c3c",
                    "font_family": "Arial",
                    "font_size": 10
                }

    # -----------------------------------------------------------------
    # Save / Reload
    # -----------------------------------------------------------------
    def save_shop_info(self):
        self._save_json("shop_info.json", self._shop_info)

    def save_settings(self):
        self._save_json("settings.json", self._settings)

    def reload_all(self):
        self._load_shop_info()
        self._load_settings()
        self._load_themes()
        # Set initial theme (if exists, else default built-in)
        default_theme = self._settings.get("theme", "default_light")
        self.load_theme(default_theme)

    # -----------------------------------------------------------------
    # Internal helpers
    # -----------------------------------------------------------------
    def _load_json(self, filename: str) -> Dict[str, Any]:
        path = os.path.join(self.config_dir, filename)
        if not os.path.exists(path):
            # Create empty file if missing
            self._save_json(filename, {})
            return {}
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return {}

    def _save_json(self, filename: str, data: Dict[str, Any]):
        path = os.path.join(self.config_dir, filename)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)

    def _load_shop_info(self):
        self._shop_info = self._load_json("shop_info.json")
        # Ensure mandatory keys exist
        self._shop_info.setdefault("software_name", "QureshiSoft POS")

    def _load_settings(self):
        self._settings = self._load_json("settings.json")
        # Ensure mandatory keys
        self._settings.setdefault("language", "en")
        self._settings.setdefault("currency", "Rs.")

    def _load_themes(self):
        theme_dir = os.path.join(self.config_dir, "themes")
        self._themes.clear()
        if os.path.isdir(theme_dir):
            for file in os.listdir(theme_dir):
                if file.endswith(".json"):
                    theme_name = file[:-5]  # remove .json
                    path = os.path.join(theme_dir, file)
                    try:
                        with open(path, 'r', encoding='utf-8') as f:
                            self._themes[theme_name] = json.load(f)
                    except (json.JSONDecodeError, FileNotFoundError):
                        pass

# Global instance (optional, can be created in main.py)
config = ConfigManager()