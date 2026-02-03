"""
Logging configuration for the demo payment module.
"""

import logging
import sys
from typing import Optional

from src.config import get_config


def get_logger(name: str) -> logging.Logger:
    """
    Get a configured logger instance.
    
    Args:
        name: Logger name (typically __name__)
        
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    
    # Avoid adding multiple handlers if logger already configured
    if logger.handlers:
        return logger
    
    # Get log level from configuration
    try:
        config = get_config()
        log_level = getattr(logging, config.log_level.upper(), logging.INFO)
    except Exception:
        # Fallback to INFO if config fails
        log_level = logging.INFO
    
    logger.setLevel(log_level)
    
    # Create console handler
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(log_level)
    
    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    handler.setFormatter(formatter)
    
    # Add handler to logger
    logger.addHandler(handler)
    
    return logger