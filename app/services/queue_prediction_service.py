"""
Queue Prediction Service for Real-Time and Future Date Predictions
"""
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
import logging
from collections import defaultdict

from app.schemas.queue_schemas import (
    PredictTimeRequest,
    PredictTimeResponse,
    PredictFutureDateRequest,
    PredictFutureDateResponse,
    QueueStateUpdate,
    HistoricalQueueData
)
from app.utils.logger import get_logger

logger = get_logger(__name__)


class QueuePredictionService:
    """Service for predicting queue times and managing real-time updates"""
    
    DEFAULT_CONSULTATION_DURATION = 5  # minutes
    
    def __init__(self):
        self.doctor_stats = defaultdict(lambda: {
            'avg_duration': self.DEFAULT_CONSULTATION_DURATION,
            'avg_delay': 0,
            'consultation_count': 0,
            'day_patterns': defaultdict(list)
        })
        self.historical_data: List[HistoricalQueueData] = []
    
    
    def predict_real_time_queue(
        self, 
        request: PredictTimeRequest
    ) -> PredictTimeResponse:
        """
        Predict consultation time for a patient in real-time queue.
        
        This considers:
        - Current queue state (which patient is being seen)
        - Doctor delays
        - Historical patterns
        - Real-time adjustments from staff
        """
        doctor_id = request.doctorId
        patient_position = request.patientNumberInQueue
        appointment_date = request.appointmentDate
        current_state = request.currentQueueState
        
        logger.info(f"Predicting queue time for doctor {doctor_id}, position {patient_position}")
        
        # Get doctor statistics
        doctor_avg_duration = self._get_doctor_avg_duration(doctor_id)
        doctor_avg_delay = self._get_doctor_avg_delay(doctor_id)
        
        # Calculate base start time
        if current_state:
            # Real-time calculation based on current patient
            current_patient = current_state.currentPatientNumber
            current_time = current_state.currentTime
            delay = current_state.delayMinutes or doctor_avg_delay
            
            # Patients ahead in queue
            patients_ahead = patient_position - current_patient
            
            if patients_ahead <= 0:
                # Patient should have been seen or is being seen
                predicted_start = current_time
                wait_minutes = 0
            else:
                # Calculate remaining time for current patient + time for patients ahead
                # Assume current patient has completed half their consultation on average
                remaining_current = doctor_avg_duration / 2
                time_for_others = patients_ahead * doctor_avg_duration
                
                # Add delay factor (distributed across remaining patients)
                total_wait = remaining_current + time_for_others + delay
                predicted_start = current_time + timedelta(minutes=total_wait)
                wait_minutes = int(total_wait)
        else:
            # No current state - use scheduled time estimation
            patients_ahead = patient_position - 1
            # Assume consultation starts at appointment_date for first patient
            total_time = patients_ahead * doctor_avg_duration + doctor_avg_delay
            predicted_start = appointment_date + timedelta(minutes=total_time)
            wait_minutes = int(total_time)
        
        # Confidence calculation
        consultation_count = self.doctor_stats[doctor_id]['consultation_count']
        confidence = min(0.95, 0.5 + (consultation_count / 200))  # Increases with more data
        
        # Adjust confidence based on whether we have current state
        if current_state and current_state.forceUpdate:
            confidence = min(0.99, confidence + 0.1)
        
        return PredictTimeResponse(
            predictedStartTime=predicted_start,
            predictedWaitMinutes=wait_minutes,
            estimatedDuration=int(doctor_avg_duration),
            confidence=confidence,
            lastUpdated=datetime.now(),
            queuePosition=patient_position,
            patientsAhead=max(0, patient_position - (current_state.currentPatientNumber if current_state else 1))
        )
    
    
    def predict_future_date(
        self,
        request: PredictFutureDateRequest
    ) -> PredictFutureDateResponse:
        """
        Predict consultation time for a future appointment.
        
        Uses:
        - Doctor's historical average duration
        - Day-of-week patterns
        - Time-of-day patterns
        - Seasonal trends (if available)
        """
        doctor_id = request.doctorId
        appointment_date = request.appointmentDate
        position = request.appointmentNumber
        historical = request.historicalData or []
        
        logger.info(f"Predicting future date for doctor {doctor_id}, date {appointment_date}, position {position}")
        
        # Update historical data if provided
        if historical:
            self._update_historical_data(doctor_id, historical)
        
        # Get doctor statistics
        doctor_avg_duration = self._get_doctor_avg_duration(doctor_id)
        doctor_avg_delay = self._get_doctor_avg_delay(doctor_id)
        
        # Get day-of-week pattern
        day_of_week = appointment_date.weekday()  # 0=Monday, 6=Sunday
        hour = appointment_date.hour
        
        # Check for day-specific patterns
        day_pattern_duration = self._get_day_pattern_duration(doctor_id, day_of_week, hour)
        if day_pattern_duration:
            estimated_duration = day_pattern_duration
            confidence = 0.8
        else:
            estimated_duration = doctor_avg_duration
            confidence = 0.6
        
        # Calculate predicted times
        # First patient starts at scheduled time (with typical doctor delay)
        base_start = appointment_date + timedelta(minutes=doctor_avg_delay)
        
        # Each subsequent patient waits for all previous consultations
        patients_before = position - 1
        wait_time = patients_before * estimated_duration
        
        predicted_start = base_start + timedelta(minutes=wait_time)
        predicted_end = predicted_start + timedelta(minutes=estimated_duration)
        
        # Determine pattern name
        time_of_day = "MORNING" if hour < 12 else "AFTERNOON" if hour < 17 else "EVENING"
        day_name = ["MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY"][day_of_week]
        pattern_name = f"{day_name}_{time_of_day}"
        
        # Get historical sample count
        historical_count = len(historical) if historical else self.doctor_stats[doctor_id]['consultation_count']
        
        return PredictFutureDateResponse(
            predictedConsultationTime=predicted_start,
            predictedStartTime=predicted_start,
            predictedEndTime=predicted_end,
            estimatedWaitMinutes=int(wait_time),
            estimatedDuration=int(estimated_duration),
            confidence=confidence,
            basedOnHistoricalSamples=historical_count,
            doctorAverageDuration=round(doctor_avg_duration, 2),
            dayOfWeekPattern=pattern_name
        )
    
    
    def update_with_actual_data(self, data: HistoricalQueueData):
        """
        Update predictions with actual consultation data.
        This is called when appointments are completed.
        """
        doctor_id = data.doctorId
        stats = self.doctor_stats[doctor_id]
        
        # Update running averages
        current_count = stats['consultation_count']
        current_avg = stats['avg_duration']
        
        # Weighted average (gives more weight to recent data)
        weight = min(current_count, 100)  # Cap influence of old data
        new_avg = (current_avg * weight + data.actualDuration) / (weight + 1)
        
        stats['avg_duration'] = new_avg
        stats['consultation_count'] = current_count + 1
        
        # Update delay information
        if data.wasDelayed:
            scheduled_start = data.scheduledTime
            actual_start = data.actualStartTime
            delay_minutes = (actual_start - scheduled_start).total_seconds() / 60
            
            current_delay = stats['avg_delay']
            stats['avg_delay'] = (current_delay * weight + delay_minutes) / (weight + 1)
        
        # Store day pattern
        day_of_week = data.dayOfWeek
        hour = data.actualStartTime.hour
        key = f"{day_of_week}_{hour}"
        stats['day_patterns'][key].append(data.actualDuration)
        
        # Keep only recent patterns (last 50 per pattern)
        if len(stats['day_patterns'][key]) > 50:
            stats['day_patterns'][key] = stats['day_patterns'][key][-50:]
        
        # Store in historical data
        self.historical_data.append(data)
        
        logger.info(f"Updated doctor {doctor_id} stats: avg_duration={new_avg:.2f}, count={stats['consultation_count']}")
    
    
    def recalculate_queue(
        self,
        doctor_id: str,
        date: datetime,
        current_state: QueueStateUpdate,
        remaining_appointments: List[dict]
    ) -> List[PredictTimeResponse]:
        """
        Recalculate entire queue when staff makes updates.
        Returns predictions for all remaining appointments.
        """
        logger.info(f"Recalculating queue for doctor {doctor_id} on {date}")
        
        predictions = []
        current_time = current_state.currentTime
        current_patient = current_state.currentPatientNumber
        
        # Sort remaining appointments by position
        remaining_appointments = sorted(remaining_appointments, key=lambda x: x.get('position', 999))
        
        for idx, appointment in enumerate(remaining_appointments):
            position = appointment.get('position', current_patient + idx + 1)
            
            # Create prediction request
            request = PredictTimeRequest(
                doctorId=doctor_id,
                appointmentDate=date,
                patientNumberInQueue=position,
                currentQueueState=current_state
            )
            
            prediction = self.predict_real_time_queue(request)
            predictions.append(prediction)
        
        return predictions
    
    
    def _get_doctor_avg_duration(self, doctor_id: str) -> float:
        """Get doctor's average consultation duration"""
        return self.doctor_stats[doctor_id]['avg_duration']
    
    
    def _get_doctor_avg_delay(self, doctor_id: str) -> float:
        """Get doctor's average delay in minutes"""
        return self.doctor_stats[doctor_id]['avg_delay']
    
    
    def _get_day_pattern_duration(
        self, 
        doctor_id: str, 
        day_of_week: int, 
        hour: int
    ) -> Optional[float]:
        """Get average duration for specific day/time pattern"""
        stats = self.doctor_stats[doctor_id]
        key = f"{day_of_week}_{hour}"
        
        if key in stats['day_patterns'] and len(stats['day_patterns'][key]) >= 3:
            # Need at least 3 samples for pattern to be reliable
            return np.mean(stats['day_patterns'][key])
        
        return None
    
    
    def _update_historical_data(self, doctor_id: str, historical: List[HistoricalQueueData]):
        """Update doctor statistics from historical data"""
        if not historical:
            return
        
        logger.info(f"Updating historical data for doctor {doctor_id}, {len(historical)} records")
        
        for record in historical:
            self.update_with_actual_data(record)
    
    
    def get_doctor_statistics(self, doctor_id: str) -> dict:
        """Get current statistics for a doctor"""
        stats = self.doctor_stats[doctor_id]
        return {
            'doctorId': doctor_id,
            'averageDuration': round(stats['avg_duration'], 2),
            'averageDelay': round(stats['avg_delay'], 2),
            'consultationCount': stats['consultation_count'],
            'dayPatterns': {
                k: round(np.mean(v), 2) if v else None 
                for k, v in stats['day_patterns'].items()
            }
        }


# Global service instance
queue_prediction_service = QueuePredictionService()
