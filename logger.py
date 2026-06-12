# logger.py - centralized logging setup# core/logger.py - Centralized logging configuration

import logging
import os
from datetime import datetime

def setup_logger(name: str = "QureshiSoftPOS", log_dir: str = "logs") -> logging.Logger:
    """
    Configure and return a logger that writes to both file and console.
    Log files are created daily (app_YYYY-MM-DD.log) inside the 'logs' folder.
    """
    # Ensure log directory exists
    os.makedirs(log_dir, exist_ok=True)

    # Create a custom logger
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    # Avoid adding duplicate handlers
    if not logger.handlers:
        # File handler - daily log file
        log_file = os.path.join(log_dir, f"app_{datetime.now().strftime('%Y-%m-%d')}.log")
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_format = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(file_format)

        # Console handler - warnings and above only
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.WARNING)
        console_format = logging.Formatter('%(levelname)s - %(message)s')
        console_handler.setFormatter(console_format)

        logger.addHandler(file_handler)
        logger.addHandler(console_handler)

    return logger

# Default application logger (import this everywhere)
app_logger = setup_logger()