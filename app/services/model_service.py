"""
ML Model Service for predictions and training
"""
import numpy as np
import pandas as pd
import pickle
import joblib
from pathlib import Path
from typing import Dict, List, Any, Tuple, Optional
from datetime import datetime
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import warnings
warnings.filterwarnings('ignore')

from app.config import get_settings
from app.utils.logger import get_logger
from app.utils.preprocessing import preprocess_training_data

settings = get_settings()
logger = get_logger()


class MLModelService:
    """Service for ML model training and prediction"""
    
    def __init__(self):
        """Initialize ML model service"""
        self.priority_model = None
        self.duration_model = None
        self.delay_model = None
        self.model_version = "1.0.0"
        
        # Load existing models if available
        self._load_models()
    
    def _load_models(self):
        """Load pre-trained models from disk"""
        try:
            # Load priority/queue model
            priority_path = Path(settings.MODEL_PATH)
            if priority_path.exists():
                self.priority_model = joblib.load(priority_path)
                logger.info(f"Loaded priority model from {priority_path}")
            else:
                logger.warning(f"Priority model not found at {priority_path}, will use default")
                self._initialize_default_models()
            
            # Load duration model
            duration_path = Path(settings.DURATION_MODEL_PATH)
            if duration_path.exists():
                self.duration_model = joblib.load(duration_path)
                logger.info(f"Loaded duration model from {duration_path}")
            
            # Load delay model
            delay_path = Path(settings.DELAY_MODEL_PATH)
            if delay_path.exists():
                self.delay_model = joblib.load(delay_path)
                logger.info(f"Loaded delay model from {delay_path}")
                
        except Exception as e:
            logger.error(f"Error loading models: {str(e)}")
            self._initialize_default_models()
    
    def _initialize_default_models(self):
        """Initialize default models with basic configuration"""
        logger.info("Initializing default models")
        
        # Priority model - predicts appointment priority score
        self.priority_model = RandomForestRegressor(
            n_estimators=100,
            max_depth=10,
            min_samples_split=5,
            random_state=42,
            n_jobs=-1
        )
        
        # Duration model - predicts consultation duration
        self.duration_model = GradientBoostingRegressor(
            n_estimators=100,
            max_depth=5,
            learning_rate=0.1,
            random_state=42
        )
        
        # Delay model - predicts doctor delay
        self.delay_model = RandomForestRegressor(
            n_estimators=80,
            max_depth=8,
            min_samples_split=5,
            random_state=42,
            n_jobs=-1
        )
        
        # Train with dummy data to make them usable
        self._train_with_dummy_data()
    
    def _train_with_dummy_data(self):
        """Train models with minimal dummy data for initialization"""
        try:
            # Create dummy training data
            n_samples = 50
            
            # Priority model dummy data (24 features)
            X_priority = np.random.rand(n_samples, 24)
            y_priority = np.random.rand(n_samples) * 100  # Priority scores 0-100
            self.priority_model.fit(X_priority, y_priority)
            
            # Duration model dummy data (9 features)
            X_duration = np.random.rand(n_samples, 9)
            y_duration = 20 + np.random.rand(n_samples) * 40  # Duration 20-60 mins
            self.duration_model.fit(X_duration, y_duration)
            
            # Delay model dummy data (12 features)
            X_delay = np.random.rand(n_samples, 12)
            y_delay = np.random.rand(n_samples) * 30 - 5  # Delay -5 to 25 mins
            self.delay_model.fit(X_delay, y_delay)
            
            logger.info("Models initialized with dummy data")
            
        except Exception as e:
            logger.error(f"Error training with dummy data: {str(e)}")
    
    def predict_priority_scores(self, feature_matrix: np.ndarray) -> np.ndarray:
        """
        Predict priority scores for appointments
        
        Args:
            feature_matrix: Feature matrix (n_samples, n_features)
            
        Returns:
            Array of priority scores
        """
        try:
            if self.priority_model is None:
                logger.warning("Priority model not available, using heuristic")
                return self._heuristic_priority_scores(feature_matrix)
            
            scores = self.priority_model.predict(feature_matrix)
            
            # Normalize scores to 0-100 range
            scores = np.clip(scores, 0, 100)
            
            return scores
            
        except Exception as e:
            logger.error(f"Error predicting priority scores: {str(e)}")
            return self._heuristic_priority_scores(feature_matrix)
    
    def _heuristic_priority_scores(self, feature_matrix: np.ndarray) -> np.ndarray:
        """
        Calculate heuristic priority scores when ML model unavailable
        
        Args:
            feature_matrix: Feature matrix
            
        Returns:
            Array of priority scores
        """
        scores = []
        
        for features in feature_matrix:
            # Extract key features (based on feature order)
            is_confirmed = features[0]
            is_emergency = features[2]
            wait_time = features[9]
            urgency = features[22]
            reliability = features[23]
            
            # Calculate heuristic score
            score = (
                settings.ALPHA_CONFIRMED * is_confirmed * 100 +
                settings.BETA_WAIT_TIME * (1 / (1 + wait_time / 60)) * 100 +
                settings.GAMMA_DURATION_WEIGHT * urgency * 100 +
                settings.DELTA_DELAY_FACTOR * reliability * 100
            )
            
            # Emergency override
            if is_emergency > 0:
                score += 50
            
            scores.append(score)
        
        return np.array(scores)
    
    def predict_duration(self, features: np.ndarray) -> Tuple[float, float, float, float]:
        """
        Predict appointment duration
        
        Args:
            features: Feature vector
            
        Returns:
            Tuple of (predicted_duration, confidence, min_duration, max_duration)
        """
        try:
            if self.duration_model is None:
                logger.warning("Duration model not available, using default")
                return (30.0, 0.5, 20.0, 45.0)
            
            duration = self.duration_model.predict(features)[0]
            
            # Calculate confidence based on feature history
            has_history = features[0, 8] if features.shape[1] > 8 else 0
            confidence = 0.8 if has_history > 0 else 0.5
            
            # Calculate min/max range
            std_dev = 8.0
            min_duration = max(15, duration - std_dev)
            max_duration = duration + std_dev
            
            return (float(duration), confidence, float(min_duration), float(max_duration))
            
        except Exception as e:
            logger.error(f"Error predicting duration: {str(e)}")
            return (30.0, 0.5, 20.0, 45.0)
    
    def predict_doctor_delay(self, features: np.ndarray) -> Tuple[float, float]:
        """
        Predict doctor delay
        
        Args:
            features: Feature vector
            
        Returns:
            Tuple of (predicted_delay, confidence)
        """
        try:
            if self.delay_model is None:
                logger.warning("Delay model not available, using default")
                return (5.0, 0.6)
            
            delay = self.delay_model.predict(features)[0]
            
            # Confidence based on historical data availability
            confidence = 0.7
            
            return (float(delay), confidence)
            
        except Exception as e:
            logger.error(f"Error predicting delay: {str(e)}")
            return (5.0, 0.6)
    
    def train_models(self, training_data: List[Dict[str, Any]], 
                    model_type: str = "all") -> Dict[str, Any]:
        """
        Train ML models with historical data
        
        Args:
            training_data: List of training data points
            model_type: Which model to train ('priority', 'duration', 'delay', 'all')
            
        Returns:
            Training metrics and results
        """
        start_time = datetime.now()
        results = {
            "success": False,
            "metrics": {},
            "models_trained": []
        }
        
        try:
            # Check minimum samples
            if len(training_data) < settings.MIN_TRAINING_SAMPLES:
                logger.warning(f"Insufficient training data: {len(training_data)} < {settings.MIN_TRAINING_SAMPLES}")
                return {
                    "success": False,
                    "message": f"Need at least {settings.MIN_TRAINING_SAMPLES} samples",
                    "metrics": {}
                }
            
            # Preprocess data
            df = preprocess_training_data(training_data)
            logger.info(f"Preprocessed {len(df)} training samples")
            
            # Train based on model_type
            if model_type in ["priority", "all"]:
                priority_metrics = self._train_priority_model(df)
                results["metrics"]["priority"] = priority_metrics
                results["models_trained"].append("priority")
            
            if model_type in ["duration", "all"]:
                duration_metrics = self._train_duration_model(df)
                results["metrics"]["duration"] = duration_metrics
                results["models_trained"].append("duration")
            
            if model_type in ["delay", "all"]:
                delay_metrics = self._train_delay_model(df)
                results["metrics"]["delay"] = delay_metrics
                results["models_trained"].append("delay")
            
            # Save models
            self._save_models()
            
            duration = (datetime.now() - start_time).total_seconds()
            logger.log_training(model_type, results["metrics"], len(training_data), duration)
            
            results["success"] = True
            results["message"] = f"Successfully trained {len(results['models_trained'])} model(s)"
            
            return results
            
        except Exception as e:
            logger.error(f"Error training models: {str(e)}")
            results["message"] = f"Training failed: {str(e)}"
            return results
    
    def _train_priority_model(self, df: pd.DataFrame) -> Dict[str, float]:
        """Train priority prediction model"""
        # Select features for priority model
        feature_cols = [
            'wasConfirmed', 'patientType_encoded', 'hour', 'day_of_week',
            'is_weekend', 'waitTime', 'patientAge', 'doctorDelay'
        ]
        
        # Ensure all columns exist
        for col in feature_cols:
            if col not in df.columns:
                df[col] = 0
        
        X = df[feature_cols].values
        
        # Create target: priority based on actual outcomes
        # Higher priority for: confirmed, completed, shorter delays
        y = (
            df['wasConfirmed'].astype(int) * 30 +
            (1 - df['wasNoShow'].astype(int)) * 40 +
            np.clip(30 - df['doctorDelay'], 0, 30)
        )
        
        # Train-test split
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        # Train model
        self.priority_model = RandomForestRegressor(
            n_estimators=100,
            max_depth=10,
            min_samples_split=5,
            random_state=42,
            n_jobs=-1
        )
        self.priority_model.fit(X_train, y_train)
        
        # Evaluate
        y_pred = self.priority_model.predict(X_test)
        metrics = {
            "mae": float(mean_absolute_error(y_test, y_pred)),
            "rmse": float(np.sqrt(mean_squared_error(y_test, y_pred))),
            "r2": float(r2_score(y_test, y_pred))
        }
        
        logger.info(f"Priority model trained - MAE: {metrics['mae']:.2f}, R²: {metrics['r2']:.3f}")
        return metrics
    
    def _train_duration_model(self, df: pd.DataFrame) -> Dict[str, float]:
        """Train duration prediction model"""
        feature_cols = [
            'patientType_encoded', 'patientAge', 'hour', 'day_of_week', 'is_weekend'
        ]
        
        # Ensure columns exist
        for col in feature_cols:
            if col not in df.columns:
                df[col] = 0
        
        # Filter valid durations
        df_valid = df[df['actualDuration'].notna() & (df['actualDuration'] > 0)]
        
        if len(df_valid) < 20:
            logger.warning("Insufficient duration data")
            return {"mae": 0, "rmse": 0, "r2": 0}
        
        X = df_valid[feature_cols].values
        y = df_valid['actualDuration'].values
        
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        self.duration_model = GradientBoostingRegressor(
            n_estimators=100,
            max_depth=5,
            learning_rate=0.1,
            random_state=42
        )
        self.duration_model.fit(X_train, y_train)
        
        y_pred = self.duration_model.predict(X_test)
        metrics = {
            "mae": float(mean_absolute_error(y_test, y_pred)),
            "rmse": float(np.sqrt(mean_squared_error(y_test, y_pred))),
            "r2": float(r2_score(y_test, y_pred))
        }
        
        logger.info(f"Duration model trained - MAE: {metrics['mae']:.2f}, R²: {metrics['r2']:.3f}")
        return metrics
    
    def _train_delay_model(self, df: pd.DataFrame) -> Dict[str, float]:
        """Train doctor delay prediction model"""
        feature_cols = [
            'hour', 'day_of_week', 'is_weekend', 'patientType_encoded'
        ]
        
        for col in feature_cols:
            if col not in df.columns:
                df[col] = 0
        
        # Group by doctor and time to get delay patterns
        if 'doctorDelay' not in df.columns:
            df['doctorDelay'] = 0
        
        X = df[feature_cols].values
        y = df['doctorDelay'].values
        
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        self.delay_model = RandomForestRegressor(
            n_estimators=80,
            max_depth=8,
            min_samples_split=5,
            random_state=42,
            n_jobs=-1
        )
        self.delay_model.fit(X_train, y_train)
        
        y_pred = self.delay_model.predict(X_test)
        metrics = {
            "mae": float(mean_absolute_error(y_test, y_pred)),
            "rmse": float(np.sqrt(mean_squared_error(y_test, y_pred))),
            "r2": float(r2_score(y_test, y_pred))
        }
        
        logger.info(f"Delay model trained - MAE: {metrics['mae']:.2f}, R²: {metrics['r2']:.3f}")
        return metrics
    
    def _save_models(self):
        """Save trained models to disk"""
        try:
            # Ensure model directory exists
            Path(settings.MODEL_PATH).parent.mkdir(parents=True, exist_ok=True)
            
            if self.priority_model is not None:
                joblib.dump(self.priority_model, settings.MODEL_PATH)
                logger.info(f"Saved priority model to {settings.MODEL_PATH}")
            
            if self.duration_model is not None:
                joblib.dump(self.duration_model, settings.DURATION_MODEL_PATH)
                logger.info(f"Saved duration model to {settings.DURATION_MODEL_PATH}")
            
            if self.delay_model is not None:
                joblib.dump(self.delay_model, settings.DELAY_MODEL_PATH)
                logger.info(f"Saved delay model to {settings.DELAY_MODEL_PATH}")
                
        except Exception as e:
            logger.error(f"Error saving models: {str(e)}")
