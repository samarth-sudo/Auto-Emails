"""Logging utilities for Gmail Agent."""

import logging
import sys
from typing import Optional


def make_logger(log_file: Optional[str] = None) -> logging.Logger:
    """Create a logger that outputs to console and optionally to a file.
    
    Args:
        log_file: Optional path to log file. If provided, logs will be written to both console and file.
    
    Returns:
        Configured logger instance.
    """
    logger = logging.getLogger('gmail_agent')
    logger.setLevel(logging.INFO)
    
    # Clear any existing handlers
    logger.handlers.clear()
    
    # Create formatter
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File handler (if specified)
    if log_file:
        file_handler = logging.FileHandler(log_file, mode='a')
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


def log_success(logger: logging.Logger, message: str) -> None:
    """Log a success message with [OK] prefix."""
    logger.info(f"[OK] {message}")


def log_error(logger: logging.Logger, message: str) -> None:
    """Log an error message with [ERR] prefix."""
    logger.error(f"[ERR] {message}")


def log_warning(logger: logging.Logger, message: str) -> None:
    """Log a warning message with [WARN] prefix."""
    logger.warning(f"[WARN] {message}")


def log_scheduled(logger: logging.Logger, message: str) -> None:
    """Log a scheduled message with [SCHEDULED] prefix."""
    logger.info(f"[SCHEDULED] {message}")


def log_dry_run(logger: logging.Logger, message: str) -> None:
    """Log a dry-run message with [DRY-RUN] prefix."""
    logger.info(f"[DRY-RUN] {message}")
