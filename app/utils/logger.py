"""
Logging utility for ML Backend
"""
import logging
import os
import json
from datetime import datetime
from typing import Any, Dict
from pathlib import Path


class MLLogger:
    """Custom logger for ML backend"""
    
    def __init__(self, name: str = "ml_backend", log_file: str = None, level: str = "INFO"):
        """
        Initialize logger
        
        Args:
            name: Logger name
            log_file: Path to log file
            level: Logging level
        """
        self.logger = logging.getLogger(name)
        self.logger.setLevel(getattr(logging, level.upper()))
        
        # Remove existing handlers
        self.logger.handlers = []
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.DEBUG)
        console_format = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(console_format)
        self.logger.addHandler(console_handler)
        
        # File handler
        if log_file:
            # Ensure log directory exists
            log_path = Path(log_file)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            
            file_handler = logging.FileHandler(log_file)
            file_handler.setLevel(logging.DEBUG)
            file_format = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
            file_handler.setFormatter(file_format)
            self.logger.addHandler(file_handler)
    
    def info(self, message: str, extra: Dict[str, Any] = None):
        """Log info message"""
        if extra:
            message = f"{message} | Extra: {json.dumps(extra)}"
        self.logger.info(message)
    
    def error(self, message: str, exc_info: bool = True, extra: Dict[str, Any] = None):
        """Log error message"""
        if extra:
            message = f"{message} | Extra: {json.dumps(extra)}"
        self.logger.error(message, exc_info=exc_info)
    
    def warning(self, message: str, extra: Dict[str, Any] = None):
        """Log warning message"""
        if extra:
            message = f"{message} | Extra: {json.dumps(extra)}"
        self.logger.warning(message)
    
    def debug(self, message: str, extra: Dict[str, Any] = None):
        """Log debug message"""
        if extra:
            message = f"{message} | Extra: {json.dumps(extra)}"
        self.logger.debug(message)
    
    def log_prediction(self, prediction_type: str, input_data: Dict[str, Any], 
                       output_data: Dict[str, Any], duration_ms: float):
        """
        Log ML prediction details
        
        Args:
            prediction_type: Type of prediction (queue, duration, delay)
            input_data: Input data for prediction
            output_data: Prediction output
            duration_ms: Prediction duration in milliseconds
        """
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "type": prediction_type,
            "input": input_data,
            "output": output_data,
            "duration_ms": duration_ms
        }
        
        self.info(f"Prediction made: {prediction_type}", extra=log_entry)
        
        # Also save to JSON file for potential retraining
        self._save_prediction_log(log_entry)
    
    def log_training(self, model_type: str, metrics: Dict[str, Any], 
                     samples_count: int, duration_seconds: float):
        """
        Log model training details
        
        Args:
            model_type: Type of model trained
            metrics: Training metrics
            samples_count: Number of training samples
            duration_seconds: Training duration in seconds
        """
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "model_type": model_type,
            "metrics": metrics,
            "samples": samples_count,
            "duration_seconds": duration_seconds
        }
        
        self.info(f"Model trained: {model_type}", extra=log_entry)
        self._save_training_log(log_entry)
    
    def _save_prediction_log(self, log_entry: Dict[str, Any]):
        """Save prediction log to JSON file"""
        try:
            log_file = Path("./logs/predictions.jsonl")
            log_file.parent.mkdir(parents=True, exist_ok=True)
            
            with open(log_file, "a") as f:
                f.write(json.dumps(log_entry) + "\n")
        except Exception as e:
            self.error(f"Failed to save prediction log: {str(e)}", exc_info=False)
    
    def _save_training_log(self, log_entry: Dict[str, Any]):
        """Save training log to JSON file"""
        try:
            log_file = Path("./logs/training.jsonl")
            log_file.parent.mkdir(parents=True, exist_ok=True)
            
            with open(log_file, "a") as f:
                f.write(json.dumps(log_entry) + "\n")
        except Exception as e:
            self.error(f"Failed to save training log: {str(e)}", exc_info=False)


# Global logger instance
_logger_instance = None


def get_logger(name: str = "ml_backend") -> MLLogger:
    """
    Get global logger instance
    
    Args:
        name: Logger name (optional, defaults to "ml_backend")
    
    Returns:
        MLLogger instance
    """
    global _logger_instance
    if _logger_instance is None:
        from app.config import get_settings
        settings = get_settings()
        _logger_instance = MLLogger(
            name=name,
            log_file=settings.LOG_FILE_PATH,
            level=settings.LOGGING_LEVEL
        )
    return _logger_instance
