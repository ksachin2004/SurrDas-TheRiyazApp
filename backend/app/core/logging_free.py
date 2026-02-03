"""
Schema-free logging configuration.

Provides logging functionality without importing Pydantic-dependent modules.
"""

import logging
import os
from typing import Dict


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance with basic configuration.
    
    Args:
        name: Logger name
        
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    
    if not logger.handlers:
        # Create handler
        handler = logging.StreamHandler()
        
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        
        # Add handler to logger
        logger.addHandler(handler)
        
        # Set level
        log_level = os.getenv("LOG_LEVEL", "INFO").upper()
        logger.setLevel(getattr(logging, log_level, logging.INFO))
    
    return logger


class SettingsFree:
    """Schema-free settings class."""
    
    def __init__(self):
        self.app_name = os.getenv("APP_NAME", "Riyaz Tracker")
        self.app_version = os.getenv("APP_VERSION", "1.0.0")
        self.debug = os.getenv("DEBUG", "true").lower() == "true"
        self.log_level = os.getenv("LOG_LEVEL", "INFO")


# Global settings instance
settings = SettingsFree()