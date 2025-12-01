"""
App package initialization
"""
from app.config import get_settings, Settings
from app.utils.logger import get_logger

__version__ = "1.0.0"

__all__ = ["get_settings", "Settings", "get_logger"]
