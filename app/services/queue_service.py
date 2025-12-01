"""
Queue Optimization Service
"""
import numpy as np
from typing import List, Dict, Any, Tuple
from datetime import datetime, timedelta

from app.services.feature_service import FeatureService
from app.services.model_service import MLModelService
from app.schemas import (
    QueuePredictionRequest, QueueResponse, OptimizedAppointment,
    AppointmentData
)
from app.config import get_settings
from app.utils.logger import get_logger

settings = get_settings()
logger = get_logger()


class QueueService:
    """Service for queue optimization and prediction"""
    
    def __init__(self):
        """Initialize queue service"""
        self.feature_service = FeatureService()
        self.model_service = MLModelService()
    
    def optimize_queue(self, request: QueuePredictionRequest) -> QueueResponse:
        """
        Optimize appointment queue for a doctor
        
        Args:
            request: Queue prediction request
            
        Returns:
            Optimized queue response
        """
        start_time = datetime.now()
        
        try:
            logger.info(f"Optimizing queue for doctor {request.doctorId} with {len(request.appointments)} appointments")
            
            # Prepare doctor data
            doctor_data = {
                "historicalDelays": request.doctorHistoricalDelays or []
            }
            
            # Extract features for all appointments
            current_time = request.currentTime or datetime.now()
            features_list = self.feature_service.extract_batch_features(
                [apt.model_dump() for apt in request.appointments],
                current_time,
                doctor_data
            )
            
            if not features_list:
                logger.warning("No valid features extracted")
                return self._create_empty_response(request.doctorId)
            
            # Create feature matrix
            feature_matrix = self.feature_service.create_feature_matrix(features_list)
            
            # Predict priority scores
            priority_scores = self.model_service.predict_priority_scores(feature_matrix)
            
            # Predict doctor delay
            doctor_delay = self._predict_doctor_delay(request, len(features_list))
            
            # Create optimized appointments with scores
            optimized_appointments = []
            for i, (features, apt, score) in enumerate(zip(features_list, request.appointments, priority_scores)):
                # Predict duration for this appointment
                duration = self._predict_appointment_duration(apt, features)
                
                optimized_appointments.append({
                    "appointmentId": apt.appointmentId,
                    "priorityScore": float(score),
                    "predictedDuration": duration,
                    "originalScheduledTime": apt.scheduledTime,
                    "features": features
                })
            
            # Sort by priority score (descending)
            optimized_appointments.sort(key=lambda x: x["priorityScore"], reverse=True)
            
            # Calculate predicted start/end times
            updated_queue = self._calculate_timings(
                optimized_appointments,
                current_time,
                doctor_delay
            )
            
            # Calculate total queue duration
            total_duration = sum(apt["predictedDuration"] for apt in optimized_appointments)
            
            # Create response
            response = QueueResponse(
                doctorId=request.doctorId,
                updatedQueue=updated_queue,
                doctorDelayEstimate=int(doctor_delay),
                totalQueueDuration=int(total_duration),
                generatedAt=datetime.now(),
                modelVersion=self.model_service.model_version
            )
            
            # Log prediction
            duration_ms = (datetime.now() - start_time).total_seconds() * 1000
            logger.log_prediction(
                "queue_optimization",
                {"doctorId": request.doctorId, "appointmentCount": len(request.appointments)},
                {"queueLength": len(updated_queue), "totalDuration": total_duration},
                duration_ms
            )
            
            return response
            
        except Exception as e:
            logger.error(f"Error optimizing queue: {str(e)}")
            raise
    
    def _predict_doctor_delay(self, request: QueuePredictionRequest, 
                            appointments_count: int) -> float:
        """
        Predict doctor delay
        
        Args:
            request: Queue prediction request
            appointments_count: Number of appointments
            
        Returns:
            Predicted delay in minutes
        """
        try:
            delay_request = {
                "doctorId": request.doctorId,
                "currentTime": request.currentTime or datetime.now(),
                "patientsWaiting": appointments_count,
                "historicalDelays": request.doctorHistoricalDelays or [],
                "scheduledAppointments": appointments_count,
                "averageAppointmentDuration": 30
            }
            
            features = self.feature_service.extract_delay_features(delay_request)
            delay, confidence = self.model_service.predict_doctor_delay(features)
            
            return max(0, delay)  # Don't allow negative delays
            
        except Exception as e:
            logger.error(f"Error predicting doctor delay: {str(e)}")
            # Return average from historical data
            if request.doctorHistoricalDelays:
                return max(0, np.mean(request.doctorHistoricalDelays))
            return 5.0  # Default delay
    
    def _predict_appointment_duration(self, appointment: AppointmentData,
                                     features: Dict[str, Any]) -> int:
        """
        Predict appointment duration
        
        Args:
            appointment: Appointment data
            features: Extracted features
            
        Returns:
            Predicted duration in minutes
        """
        try:
            # If duration already provided, use it
            if appointment.predictedDuration and appointment.predictedDuration > 0:
                return appointment.predictedDuration
            
            # Extract duration features
            duration_request = {
                "patientType": appointment.patientType,
                "patientAge": appointment.patientAge or 40,
                "previousDurations": appointment.previousDurations or [],
                "timeOfDay": features.get('hour', 10),
                "dayOfWeek": features.get('day_of_week', 1)
            }
            
            duration_features = self.feature_service.extract_duration_features(duration_request)
            duration, confidence, min_dur, max_dur = self.model_service.predict_duration(duration_features)
            
            return int(duration)
            
        except Exception as e:
            logger.error(f"Error predicting duration: {str(e)}")
            # Default durations by patient type
            duration_map = {
                "new": 45,
                "follow-up": 30,
                "emergency": 60
            }
            return duration_map.get(appointment.patientType, 30)
    
    def _calculate_timings(self, optimized_appointments: List[Dict[str, Any]],
                          current_time: datetime,
                          doctor_delay: float) -> List[OptimizedAppointment]:
        """
        Calculate predicted start and end times for appointments
        
        Args:
            optimized_appointments: Sorted appointments with scores
            current_time: Current timestamp
            doctor_delay: Predicted doctor delay
            
        Returns:
            List of optimized appointments with timings
        """
        updated_queue = []
        
        # Start time is current time plus doctor delay
        running_time = current_time + timedelta(minutes=doctor_delay)
        
        for apt in optimized_appointments:
            predicted_start = running_time
            predicted_duration = apt["predictedDuration"]
            predicted_end = predicted_start + timedelta(minutes=predicted_duration)
            
            # Calculate wait time from now
            wait_time = max(0, int((predicted_start - current_time).total_seconds() / 60))
            
            # Calculate confidence based on various factors
            confidence = self._calculate_confidence(apt, wait_time)
            
            optimized_apt = OptimizedAppointment(
                appointmentId=apt["appointmentId"],
                predictedStart=predicted_start,
                predictedEnd=predicted_end,
                priorityScore=apt["priorityScore"],
                estimatedWaitTime=wait_time,
                confidence=confidence
            )
            
            updated_queue.append(optimized_apt)
            
            # Update running time for next appointment
            running_time = predicted_end
        
        return updated_queue
    
    def _calculate_confidence(self, appointment: Dict[str, Any], wait_time: int) -> float:
        """
        Calculate prediction confidence
        
        Args:
            appointment: Appointment data
            wait_time: Wait time in minutes
            
        Returns:
            Confidence score (0-1)
        """
        features = appointment.get("features", {})
        
        # Base confidence
        confidence = 0.7
        
        # Higher confidence for confirmed appointments
        if features.get("is_confirmed", 0) > 0:
            confidence += 0.1
        
        # Higher confidence if patient has history
        if features.get("has_duration_history", 0) > 0:
            confidence += 0.1
        
        # Lower confidence for long wait times (more uncertainty)
        if wait_time > 120:
            confidence -= 0.1
        
        # Higher confidence for emergency (more predictable)
        if features.get("is_emergency", 0) > 0:
            confidence += 0.05
        
        return min(1.0, max(0.0, confidence))
    
    def _create_empty_response(self, doctor_id: str) -> QueueResponse:
        """Create empty response when no appointments"""
        return QueueResponse(
            doctorId=doctor_id,
            updatedQueue=[],
            doctorDelayEstimate=0,
            totalQueueDuration=0,
            generatedAt=datetime.now(),
            modelVersion=self.model_service.model_version
        )
    
    def calculate_priority_score_manual(self, appointment: Dict[str, Any],
                                       doctor_data: Dict[str, Any],
                                       current_time: datetime) -> float:
        """
        Manually calculate priority score using weighted formula
        
        Args:
            appointment: Appointment data
            doctor_data: Doctor historical data
            current_time: Current timestamp
            
        Returns:
            Priority score
        """
        # Extract key factors
        confirmed = 1 if appointment.get("confirmed", False) else 0
        
        scheduled_time = appointment["scheduledTime"]
        if isinstance(scheduled_time, str):
            scheduled_time = datetime.fromisoformat(scheduled_time.replace('Z', '+00:00'))
        
        wait_time = (scheduled_time - current_time).total_seconds() / 60
        
        # Historical duration weight
        prev_durations = appointment.get("previousDurations", [])
        duration_weight = np.mean(prev_durations) / 30.0 if prev_durations else 1.0
        
        # Doctor delay factor
        historical_delays = doctor_data.get("historicalDelays", [])
        delay_factor = np.mean(historical_delays) / 10.0 if historical_delays else 0.5
        
        # Calculate score using weights from config
        score = (
            settings.ALPHA_CONFIRMED * confirmed * 100 +
            settings.BETA_WAIT_TIME * max(0, 100 - wait_time / 10) +
            settings.GAMMA_DURATION_WEIGHT * duration_weight * 100 +
            settings.DELTA_DELAY_FACTOR * (1 - delay_factor) * 100
        )
        
        # Emergency override
        if appointment.get("patientType") == "emergency":
            score += 50
        
        return min(100, max(0, score))
