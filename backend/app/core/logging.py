"""
Structured logging configuration for Riyaz Tracker.

Provides consistent logging across the application with file and console output.
Supports different log levels and structured formatting for production use.
"""

import logging
import logging.handlers
import sys
from pathlib import Path
from typing import Optional

from .config import settings


class StructuredFormatter(logging.Formatter):
    """Custom formatter for structured logging with consistent format."""
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record with structured information."""
        # Add extra context if available
        if hasattr(record, 'session_id'):
            record.msg = f"[Session: {record.session_id}] {record.msg}"
        
        if hasattr(record, 'user_id'):
            record.msg = f"[User: {record.user_id}] {record.msg}"
        
        return super().format(record)


def setup_logging(
    log_level: Optional[str] = None,
    log_file: Optional[Path] = None
) -> logging.Logger:
    """
    Configure application logging with file and console handlers.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Path to log file (defaults to data/logs/riyaz_tracker.log)
    
    Returns:
        Configured logger instance
    """
    # Use settings if not provided
    if log_level is None:
        log_level = settings.log_level
    
    if log_file is None:
        log_dir = settings.data_root / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = log_dir / "riyaz_tracker.log"
    
    # Create logger
    logger = logging.getLogger("riyaz_tracker")
    logger.setLevel(getattr(logging, log_level))
    
    # Clear existing handlers
    logger.handlers.clear()
    
    # Create formatters
    detailed_formatter = StructuredFormatter(
        fmt="%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    
    simple_formatter = StructuredFormatter(
        fmt="%(asctime)s - %(levelname)s - %(message)s",
        datefmt="%H:%M:%S"
    )
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, log_level))
    console_handler.setFormatter(simple_formatter)
    logger.addHandler(console_handler)
    
    # File handler with rotation
    file_handler = logging.handlers.RotatingFileHandler(
        log_file,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5,
        encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)  # Always log everything to file
    file_handler.setFormatter(detailed_formatter)
    logger.addHandler(file_handler)
    
    # Prevent propagation to root logger
    logger.propagate = False
    
    return logger


def get_logger(name: str) -> logging.Logger:
    """Get a logger instance for a specific module."""
    return logging.getLogger(f"riyaz_tracker.{name}")


# Initialize application logger
app_logger = setup_logging()