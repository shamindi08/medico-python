"""
Database package initialization
"""
from app.database.log_db import LogDatabase, get_log_database

__all__ = ["LogDatabase", "get_log_database"]
