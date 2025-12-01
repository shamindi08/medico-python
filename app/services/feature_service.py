"""
Feature engineering service for ML models
"""
import numpy as np
from typing import Dict, List, Any
from datetime import datetime
from app.utils.preprocessing import FeaturePreprocessor
from app.utils.logger import get_logger

logger = get_logger()


class FeatureService:
    """Service for extracting and engineering ML features"""
    
    def __init__(self):
        """Initialize feature service"""
        self.preprocessor = FeaturePreprocessor()
    
    def extract_appointment_features(self, appointment: Dict[str, Any], 
                                   current_time: datetime,
                                   doctor_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract features for a single appointment
        
        Args:
            appointment: Appointment data
            current_time: Current timestamp
            doctor_data: Doctor historical data
            
        Returns:
            Dictionary of extracted features
        """
        try:
            # Clean input
            clean_apt = self.preprocessor.clean_input_data(appointment)
            clean_apt['currentTime'] = current_time
            
            # Extract temporal features
            scheduled_time = clean_apt['scheduledTime']
            temporal = self.preprocessor.extract_temporal_features(scheduled_time)
            
            # Calculate wait time
            wait_time = self.preprocessor.calculate_wait_time(scheduled_time, current_time)
            
            # Get historical duration stats
            duration_stats = self.preprocessor.aggregate_historical_data(
                clean_apt.get('previousDurations', [])
            )
            
            # Calculate time since creation
            created_at = clean_apt.get('createdAt', current_time)
            time_since_creation = (current_time - created_at).total_seconds() / 3600  # hours
            
            # Patient type encoding
            patient_type_map = {'new': 2, 'follow-up': 1, 'emergency': 3}
            patient_type_score = patient_type_map.get(clean_apt.get('patientType', 'follow-up'), 1)
            
            # No-show probability
            previous_no_shows = clean_apt.get('previousNoShows', 0)
            no_show_probability = min(previous_no_shows * 0.15, 0.6)  # Cap at 60%
            
            # Confirmation weight
            confirmation_weight = 1.0 if clean_apt.get('confirmed', False) else 0.5
            
            # Doctor delay factor
            doctor_delays = doctor_data.get('historicalDelays', [])
            avg_doctor_delay = np.mean(doctor_delays) if doctor_delays else 0
            doctor_delay_factor = avg_doctor_delay / 10.0  # Normalize
            
            features = {
                # Binary features
                'is_confirmed': 1 if clean_apt.get('confirmed', False) else 0,
                'is_new_patient': 1 if patient_type_score == 2 else 0,
                'is_emergency': 1 if patient_type_score == 3 else 0,
                
                # Temporal features
                'hour': temporal['hour'],
                'day_of_week': temporal['day_of_week'],
                'is_morning': temporal['is_morning'],
                'is_afternoon': temporal['is_afternoon'],
                'is_evening': temporal['is_evening'],
                'is_weekend': temporal['is_weekend'],
                
                # Wait time features
                'wait_time_minutes': wait_time,
                'wait_time_hours': wait_time / 60.0,
                'time_since_creation_hours': time_since_creation,
                
                # Patient features
                'patient_age': clean_apt.get('patientAge', 40),
                'patient_type_score': patient_type_score,
                'previous_no_shows': previous_no_shows,
                'no_show_probability': no_show_probability,
                'confirmation_weight': confirmation_weight,
                
                # Duration features
                'mean_previous_duration': duration_stats['mean_duration'],
                'std_previous_duration': duration_stats['std_duration'],
                'min_previous_duration': duration_stats['min_duration'],
                'max_previous_duration': duration_stats['max_duration'],
                'has_duration_history': 1 if clean_apt.get('previousDurations') else 0,
                
                # Doctor features
                'avg_doctor_delay': avg_doctor_delay,
                'doctor_delay_factor': doctor_delay_factor,
                
                # Composite features
                'urgency_score': self._calculate_urgency_score(
                    patient_type_score, wait_time, clean_apt.get('confirmed', False)
                ),
                'reliability_score': 1.0 - no_show_probability
            }
            
            return features
            
        except Exception as e:
            logger.error(f"Error extracting appointment features: {str(e)}")
            raise
    
    def extract_batch_features(self, appointments: List[Dict[str, Any]], 
                              current_time: datetime,
                              doctor_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Extract features for multiple appointments
        
        Args:
            appointments: List of appointments
            current_time: Current timestamp
            doctor_data: Doctor historical data
            
        Returns:
            List of feature dictionaries
        """
        features_list = []
        
        for apt in appointments:
            try:
                features = self.extract_appointment_features(apt, current_time, doctor_data)
                features['appointmentId'] = apt['appointmentId']
                features_list.append(features)
            except Exception as e:
                logger.error(f"Error processing appointment {apt.get('appointmentId')}: {str(e)}")
                continue
        
        return features_list
    
    def create_feature_matrix(self, features_list: List[Dict[str, Any]]) -> np.ndarray:
        """
        Create feature matrix for ML model
        
        Args:
            features_list: List of feature dictionaries
            
        Returns:
            Numpy array of features
        """
        feature_keys = [
            'is_confirmed', 'is_new_patient', 'is_emergency',
            'hour', 'day_of_week', 'is_morning', 'is_afternoon', 'is_evening', 'is_weekend',
            'wait_time_minutes', 'wait_time_hours', 'time_since_creation_hours',
            'patient_age', 'patient_type_score', 'previous_no_shows',
            'no_show_probability', 'confirmation_weight',
            'mean_previous_duration', 'std_previous_duration',
            'has_duration_history', 'avg_doctor_delay', 'doctor_delay_factor',
            'urgency_score', 'reliability_score'
        ]
        
        matrix = []
        for features in features_list:
            row = [features.get(key, 0) for key in feature_keys]
            matrix.append(row)
        
        return np.array(matrix, dtype=np.float32)
    
    def extract_duration_features(self, request: Dict[str, Any]) -> np.ndarray:
        """
        Extract features for duration prediction
        
        Args:
            request: Duration prediction request data
            
        Returns:
            Feature vector
        """
        # Patient type encoding
        patient_type_map = {'new': 2, 'follow-up': 1, 'emergency': 3}
        patient_type_score = patient_type_map.get(request.get('patientType', 'follow-up'), 1)
        
        # Historical durations
        duration_stats = self.preprocessor.aggregate_historical_data(
            request.get('previousDurations', [])
        )
        
        # Time features
        time_of_day = request.get('timeOfDay', 10)
        day_of_week = request.get('dayOfWeek', 1)
        
        features = [
            patient_type_score,
            request.get('patientAge', 40),
            duration_stats['mean_duration'],
            duration_stats['std_duration'],
            time_of_day,
            day_of_week,
            1 if day_of_week >= 5 else 0,  # is_weekend
            1 if 6 <= time_of_day < 12 else 0,  # is_morning
            1 if request.get('previousDurations') else 0  # has_history
        ]
        
        return np.array(features, dtype=np.float32).reshape(1, -1)
    
    def extract_delay_features(self, request: Dict[str, Any]) -> np.ndarray:
        """
        Extract features for doctor delay prediction
        
        Args:
            request: Delay prediction request data
            
        Returns:
            Feature vector
        """
        current_time = request.get('currentTime', datetime.now())
        temporal = self.preprocessor.extract_temporal_features(current_time)
        
        # Historical delays
        historical_delays = request.get('historicalDelays', [])
        if historical_delays:
            avg_delay = np.mean(historical_delays)
            std_delay = np.std(historical_delays)
            max_delay = np.max(historical_delays)
            recent_delay = historical_delays[-1] if historical_delays else 0
        else:
            avg_delay = std_delay = max_delay = recent_delay = 0
        
        # Workload features
        patients_waiting = request.get('patientsWaiting', 0)
        scheduled_appointments = request.get('scheduledAppointments', 0)
        avg_duration = request.get('averageAppointmentDuration', 30)
        
        total_remaining_time = scheduled_appointments * avg_duration
        
        features = [
            temporal['hour'],
            temporal['day_of_week'],
            temporal['is_weekend'],
            patients_waiting,
            scheduled_appointments,
            avg_duration,
            total_remaining_time,
            avg_delay,
            std_delay,
            max_delay,
            recent_delay,
            1 if avg_delay > 10 else 0  # is_chronically_late
        ]
        
        return np.array(features, dtype=np.float32).reshape(1, -1)
    
    def _calculate_urgency_score(self, patient_type_score: int, 
                                wait_time: int, confirmed: bool) -> float:
        """
        Calculate urgency score for appointment
        
        Args:
            patient_type_score: Encoded patient type
            wait_time: Wait time in minutes
            confirmed: Whether appointment is confirmed
            
        Returns:
            Urgency score (0-1)
        """
        # Emergency gets highest urgency
        if patient_type_score == 3:
            return 1.0
        
        # Base urgency on patient type
        base_urgency = patient_type_score / 3.0
        
        # Increase urgency for longer wait times
        wait_penalty = min(wait_time / 120.0, 0.5)  # Cap at 0.5
        
        # Confirmed appointments get slight boost
        confirmation_boost = 0.1 if confirmed else 0
        
        urgency = base_urgency + wait_penalty + confirmation_boost
        return min(urgency, 1.0)
