"""
Configuration management for ML Backend
"""
import os
from typing import Optional
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings"""
    
    # Server Configuration
    PORT: int = 8001
    HOST: str = "0.0.0.0"
    
    # Express Backend
    EXPRESS_BACKEND_URL: str = "http://localhost:5000"
    
    # ML Model Paths
    MODEL_PATH: str = "./app/models/ml_model.pkl"
    DURATION_MODEL_PATH: str = "./app/models/duration_model.pkl"
    DELAY_MODEL_PATH: str = "./app/models/delay_model.pkl"
    
    # Feature Engineering Weights
    ALPHA_CONFIRMED: float = 0.3
    BETA_WAIT_TIME: float = 0.25
    GAMMA_DURATION_WEIGHT: float = 0.25
    DELTA_DELAY_FACTOR: float = 0.2
    
    # Logging
    LOGGING_LEVEL: str = "INFO"
    LOG_FILE_PATH: str = "./logs/ml_backend.log"
    
    # Database
    USE_DATABASE: bool = False
    MONGODB_URI: Optional[str] = None
    DATABASE_NAME: str = "ml_logs"
    
    # Model Training
    MIN_TRAINING_SAMPLES: int = 100
    RETRAIN_THRESHOLD_DAYS: int = 7
    
    # API
    API_SECRET_KEY: str = "your-secret-key-here"
    
    # CORS
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5000"
    
    # Performance
    MAX_WORKERS: int = 4
    REQUEST_TIMEOUT: int = 30
    
    class Config:
        env_file = ".env"
        case_sensitive = True
    
    @property
    def cors_origins_list(self) -> list:
        """Convert CORS_ORIGINS string to list"""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()
