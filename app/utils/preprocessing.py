"""
Preprocessing utilities for ML features
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from sklearn.preprocessing import StandardScaler, LabelEncoder
import warnings
warnings.filterwarnings('ignore')


class FeaturePreprocessor:
    """Preprocessor for ML features"""
    
    def __init__(self):
        """Initialize preprocessor"""
        self.scalers = {}
        self.encoders = {}
        self.feature_names = []
    
    def clean_input_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Clean and validate input data
        
        Args:
            data: Raw input data
            
        Returns:
            Cleaned data dictionary
        """
        cleaned = data.copy()
        
        # Handle missing values
        if 'patientAge' in cleaned and cleaned['patientAge'] is None:
            cleaned['patientAge'] = 40  # Default age
        
        if 'predictedDuration' in cleaned and cleaned['predictedDuration'] is None:
            cleaned['predictedDuration'] = 30  # Default duration
        
        if 'previousDurations' not in cleaned or not cleaned['previousDurations']:
            cleaned['previousDurations'] = []
        
        if 'previousNoShows' not in cleaned or cleaned['previousNoShows'] is None:
            cleaned['previousNoShows'] = 0
        
        # Ensure boolean types
        if 'confirmed' in cleaned:
            cleaned['confirmed'] = bool(cleaned['confirmed'])
        
        # Handle datetime strings
        for field in ['scheduledTime', 'createdAt', 'lastStatusUpdate', 'currentTime']:
            if field in cleaned and isinstance(cleaned[field], str):
                try:
                    cleaned[field] = datetime.fromisoformat(cleaned[field].replace('Z', '+00:00'))
                except Exception:
                    cleaned[field] = datetime.now()
        
        return cleaned
    
    def encode_categorical(self, value: str, category: str) -> int:
        """
        Encode categorical variable
        
        Args:
            value: Categorical value
            category: Category name (for caching encoder)
            
        Returns:
            Encoded integer value
        """
        if category not in self.encoders:
            self.encoders[category] = LabelEncoder()
        
        encoder = self.encoders[category]
        
        try:
            # Try to transform
            return encoder.transform([value])[0]
        except Exception:
            # Fit and transform if not fitted yet
            encoder.fit([value, 'unknown'])
            return encoder.transform([value])[0]
    
    def extract_temporal_features(self, dt: datetime) -> Dict[str, int]:
        """
        Extract temporal features from datetime
        
        Args:
            dt: Datetime object
            
        Returns:
            Dictionary of temporal features
        """
        return {
            'hour': dt.hour,
            'day_of_week': dt.weekday(),
            'is_morning': 1 if 6 <= dt.hour < 12 else 0,
            'is_afternoon': 1 if 12 <= dt.hour < 18 else 0,
            'is_evening': 1 if 18 <= dt.hour < 22 else 0,
            'is_weekend': 1 if dt.weekday() >= 5 else 0,
            'day': dt.day,
            'month': dt.month
        }
    
    def calculate_wait_time(self, scheduled_time: datetime, current_time: datetime) -> int:
        """
        Calculate wait time in minutes
        
        Args:
            scheduled_time: Scheduled appointment time
            current_time: Current time
            
        Returns:
            Wait time in minutes
        """
        diff = (scheduled_time - current_time).total_seconds() / 60
        return max(0, int(diff))
    
    def normalize_features(self, features: np.ndarray, scaler_name: str = 'default') -> np.ndarray:
        """
        Normalize numerical features
        
        Args:
            features: Feature array
            scaler_name: Name for caching scaler
            
        Returns:
            Normalized features
        """
        if scaler_name not in self.scalers:
            self.scalers[scaler_name] = StandardScaler()
            self.scalers[scaler_name].fit(features)
        
        return self.scalers[scaler_name].transform(features)
    
    def aggregate_historical_data(self, durations: List[int]) -> Dict[str, float]:
        """
        Aggregate historical duration data
        
        Args:
            durations: List of historical durations
            
        Returns:
            Statistical features
        """
        if not durations or len(durations) == 0:
            return {
                'mean_duration': 30.0,
                'std_duration': 5.0,
                'min_duration': 25.0,
                'max_duration': 35.0,
                'median_duration': 30.0
            }
        
        return {
            'mean_duration': float(np.mean(durations)),
            'std_duration': float(np.std(durations)) if len(durations) > 1 else 5.0,
            'min_duration': float(np.min(durations)),
            'max_duration': float(np.max(durations)),
            'median_duration': float(np.median(durations))
        }
    
    def handle_outliers(self, data: np.ndarray, method: str = 'clip', 
                       lower_percentile: float = 1, upper_percentile: float = 99) -> np.ndarray:
        """
        Handle outliers in data
        
        Args:
            data: Input data array
            method: Method to handle outliers ('clip' or 'remove')
            lower_percentile: Lower percentile for clipping
            upper_percentile: Upper percentile for clipping
            
        Returns:
            Data with outliers handled
        """
        if method == 'clip':
            lower = np.percentile(data, lower_percentile)
            upper = np.percentile(data, upper_percentile)
            return np.clip(data, lower, upper)
        else:
            # Return mask for non-outliers
            lower = np.percentile(data, lower_percentile)
            upper = np.percentile(data, upper_percentile)
            return data[(data >= lower) & (data <= upper)]
    
    def create_feature_vector(self, appointment_data: Dict[str, Any], 
                            doctor_data: Dict[str, Any]) -> np.ndarray:
        """
        Create feature vector for ML model
        
        Args:
            appointment_data: Cleaned appointment data
            doctor_data: Doctor historical data
            
        Returns:
            Feature vector as numpy array
        """
        features = []
        
        # Binary features
        features.append(1 if appointment_data.get('confirmed', False) else 0)
        
        # Temporal features
        scheduled_time = appointment_data['scheduledTime']
        current_time = appointment_data.get('currentTime', datetime.now())
        temporal = self.extract_temporal_features(scheduled_time)
        
        features.extend([
            temporal['hour'],
            temporal['day_of_week'],
            temporal['is_morning'],
            temporal['is_afternoon'],
            temporal['is_evening'],
            temporal['is_weekend']
        ])
        
        # Wait time
        wait_time = self.calculate_wait_time(scheduled_time, current_time)
        features.append(wait_time)
        
        # Patient type
        patient_type_map = {'new': 2, 'follow-up': 1, 'emergency': 3}
        features.append(patient_type_map.get(appointment_data.get('patientType', 'follow-up'), 1))
        
        # Patient features
        features.append(appointment_data.get('patientAge', 40))
        features.append(appointment_data.get('previousNoShows', 0))
        
        # Duration features
        historical_durations = self.aggregate_historical_data(
            appointment_data.get('previousDurations', [])
        )
        features.extend([
            historical_durations['mean_duration'],
            historical_durations['std_duration']
        ])
        
        # Doctor features
        doctor_delays = doctor_data.get('historicalDelays', [])
        if doctor_delays:
            features.append(np.mean(doctor_delays))
            features.append(np.std(doctor_delays) if len(doctor_delays) > 1 else 5.0)
        else:
            features.append(0.0)
            features.append(5.0)
        
        return np.array(features, dtype=np.float32)


def preprocess_training_data(training_data: List[Dict[str, Any]]) -> pd.DataFrame:
    """
    Preprocess training data into DataFrame
    
    Args:
        training_data: List of training data points
        
    Returns:
        Processed DataFrame
    """
    df = pd.DataFrame(training_data)
    
    # Convert datetime strings
    datetime_cols = ['scheduledTime', 'actualStartTime', 'actualEndTime']
    for col in datetime_cols:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors='coerce')
    
    # Calculate actual duration if not provided
    if 'actualDuration' not in df.columns and 'actualStartTime' in df.columns and 'actualEndTime' in df.columns:
        df['actualDuration'] = (df['actualEndTime'] - df['actualStartTime']).dt.total_seconds() / 60
    
    # Extract temporal features
    if 'scheduledTime' in df.columns:
        df['hour'] = df['scheduledTime'].dt.hour
        df['day_of_week'] = df['scheduledTime'].dt.dayofweek
        df['is_weekend'] = (df['day_of_week'] >= 5).astype(int)
    
    # Encode categorical
    if 'patientType' in df.columns:
        type_map = {'new': 2, 'follow-up': 1, 'emergency': 3}
        df['patientType_encoded'] = df['patientType'].map(type_map).fillna(1)
    
    # Fill missing values
    df.fillna({
        'patientAge': 40,
        'wasConfirmed': False,
        'wasNoShow': False,
        'doctorDelay': 0,
        'actualDuration': 30
    }, inplace=True)
    
    return df
