import logging
import os
from logging.handlers import RotatingFileHandler
from app.config import Config

def setup_logging(app=None):
    """
    Configure logging for the application.
    - Logs to console (for development)
    - Logs to a rotating file (for persistence)
    """
    # Determine log level from config
    log_level = getattr(logging, Config.LOG_LEVEL.upper(), logging.INFO)
    
    # Create logs folder if it doesn't exist
    log_dir = os.path.dirname(Config.LOG_FILE)
    if not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)
    
    # Root logger configuration
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    
    # Remove any existing handlers (avoid duplicates if called multiple times)
    if root_logger.hasHandlers():
        root_logger.handlers.clear()
    
    # --- Console Handler (prints to terminal) ---
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_format = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    console_handler.setFormatter(console_format)
    root_logger.addHandler(console_handler)
    
    # --- File Handler (rotating) ---
    try:
        file_handler = RotatingFileHandler(
            Config.LOG_FILE,
            maxBytes=5 * 1024 * 1024,  # 5 MB per file
            backupCount=5              # Keep 5 backup files
        )
        file_handler.setLevel(log_level)
        file_format = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s'
        )
        file_handler.setFormatter(file_format)
        root_logger.addHandler(file_handler)
        logging.info(f"Logging to file: {Config.LOG_FILE}")
    except Exception as e:
        # If file handler fails (e.g., permissions), log to console only
        logging.warning(f"Could not set up file logging: {e}")
    
    # Log startup message
    logging.info("=" * 50)
    logging.info("IDS Web App starting...")
    logging.info(f"Log level: {log_level}")
    logging.info(f"Data directory: {Config.DATA_DIR}")
    logging.info("=" * 50)