"""
Queue Prediction Router - Real-time and Future Date Predictions
"""
from fastapi import APIRouter, HTTPException, BackgroundTasks
from datetime import datetime
import logging

from app.schemas.queue_schemas import (
    PredictTimeRequest,
    PredictTimeResponse,
    PredictFutureDateRequest,
    PredictFutureDateResponse,
    HistoricalQueueData,
    QueueRecalculationRequest
)
from app.services.queue_prediction_service import queue_prediction_service
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api", tags=["Queue Predictions"])


@router.post("/predict-time", response_model=PredictTimeResponse)
async def predict_consultation_time(request: PredictTimeRequest):
    """
    Predict consultation time for a patient in real-time queue.
    
    **Usage:**
    - Called by Express backend when patient checks their position
    - Called by staff dashboard for real-time updates
    - Considers current queue state and doctor delays
    
    **Input:**
    - doctorId: Doctor's unique identifier
    - appointmentDate: Date of appointment
    - patientNumberInQueue: Patient's position (1-based)
    - currentQueueState: Optional real-time state from staff
    
    **Output:**
    - predictedStartTime: When consultation will start
    - predictedWaitMinutes: Minutes until consultation
    - estimatedDuration: Expected consultation length
    - confidence: Prediction confidence (0-1)
    
    **Example:**
    ```json
    {
      "doctorId": "507f1f77bcf86cd799439011",
      "appointmentDate": "2025-11-22T09:00:00",
      "patientNumberInQueue": 5,
      "currentQueueState": {
        "currentPatientNumber": 2,
        "currentTime": "2025-11-22T09:15:00",
        "delayMinutes": 10
      }
    }
    ```
    """
    try:
        logger.info(
            f"Prediction request: doctor={request.doctorId}, "
            f"position={request.patientNumberInQueue}, "
            f"date={request.appointmentDate}"
        )
        
        prediction = queue_prediction_service.predict_real_time_queue(request)
        
        logger.info(
            f"Prediction result: start={prediction.predictedStartTime}, "
            f"wait={prediction.predictedWaitMinutes}min"
        )
        
        return prediction
        
    except Exception as e:
        logger.error(f"Error predicting consultation time: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")


@router.post("/predict-future-date", response_model=PredictFutureDateResponse)
async def predict_future_appointment(request: PredictFutureDateRequest):
    """
    Predict consultation time for a future appointment.
    
    **Usage:**
    - Called when booking new appointments for future dates
    - Uses historical patterns and doctor averages
    - Considers day-of-week and time-of-day patterns
    
    **Input:**
    - doctorId: Doctor's unique identifier
    - appointmentDate: Future date/time of appointment
    - appointmentNumber: Position in that day's queue (1-based)
    - historicalData: Optional list of past consultation records
    - expectedPatientsCount: Optional total patients expected that day
    
    **Output:**
    - predictedConsultationTime: When consultation will start
    - predictedStartTime: Same as above
    - predictedEndTime: When consultation will end
    - estimatedDuration: Expected consultation length
    - confidence: Prediction confidence (0-1)
    - basedOnHistoricalSamples: Number of historical records used
    - doctorAverageDuration: Doctor's overall average
    - dayOfWeekPattern: Pattern name (e.g., "MONDAY_MORNING")
    
    **Example:**
    ```json
    {
      "doctorId": "507f1f77bcf86cd799439011",
      "appointmentDate": "2025-11-25T09:00:00",
      "appointmentNumber": 3,
      "expectedPatientsCount": 10
    }
    ```
    """
    try:
        logger.info(
            f"Future prediction request: doctor={request.doctorId}, "
            f"date={request.appointmentDate}, position={request.appointmentNumber}"
        )
        
        prediction = queue_prediction_service.predict_future_date(request)
        
        logger.info(
            f"Future prediction result: time={prediction.predictedConsultationTime}, "
            f"duration={prediction.estimatedDuration}min, "
            f"confidence={prediction.confidence}"
        )
        
        return prediction
        
    except Exception as e:
        logger.error(f"Error predicting future appointment: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")


@router.post("/update-actual-data")
async def update_with_actual_data(
    data: HistoricalQueueData,
    background_tasks: BackgroundTasks
):
    """
    Update ML model with actual consultation data.
    
    **Usage:**
    - Called by Express backend when appointment is completed
    - Updates doctor statistics and improves future predictions
    - Runs in background to not block response
    
    **Input:**
    - appointmentId: Completed appointment ID
    - doctorId: Doctor who performed consultation
    - date: Date of consultation
    - queuePosition: Patient's position in queue
    - scheduledTime: Original scheduled time
    - actualStartTime: When consultation actually started
    - actualEndTime: When consultation ended
    - actualDuration: Duration in minutes
    - patientType: Type of patient (REGULAR, NEW, EMERGENCY)
    - wasDelayed: Whether doctor was delayed
    - dayOfWeek: Day of week (0=Monday)
    
    **Example:**
    ```json
    {
      "appointmentId": "507f1f77bcf86cd799439012",
      "doctorId": "507f1f77bcf86cd799439011",
      "date": "2025-11-22T09:00:00",
      "queuePosition": 3,
      "scheduledTime": "2025-11-22T09:10:00",
      "actualStartTime": "2025-11-22T09:15:00",
      "actualEndTime": "2025-11-22T09:20:00",
      "actualDuration": 5,
      "patientType": "REGULAR",
      "wasDelayed": true,
      "dayOfWeek": 4
    }
    ```
    """
    try:
        logger.info(
            f"Updating actual data: appointment={data.appointmentId}, "
            f"doctor={data.doctorId}, duration={data.actualDuration}min"
        )
        
        # Update in background
        background_tasks.add_task(
            queue_prediction_service.update_with_actual_data,
            data
        )
        
        return {
            "status": "success",
            "message": "Actual data update scheduled",
            "appointmentId": data.appointmentId
        }
        
    except Exception as e:
        logger.error(f"Error updating actual data: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Update failed: {str(e)}")


@router.post("/recalculate-queue")
async def recalculate_queue(request: QueueRecalculationRequest):
    """
    Recalculate entire queue after staff update.
    
    **Usage:**
    - Called when staff updates current patient number
    - Called when doctor is delayed
    - Recalculates all remaining appointments
    
    **Input:**
    - doctorId: Doctor's unique identifier
    - date: Date of appointments
    - currentQueueState: Current state from staff
    - remainingAppointments: List of pending appointments
    
    **Output:**
    - List of updated predictions for all remaining appointments
    
    **Example:**
    ```json
    {
      "doctorId": "507f1f77bcf86cd799439011",
      "date": "2025-11-22T09:00:00",
      "currentQueueState": {
        "currentPatientNumber": 3,
        "currentTime": "2025-11-22T09:25:00",
        "delayMinutes": 15,
        "forceUpdate": true
      },
      "remainingAppointments": [
        {"appointmentId": "abc123", "position": 4},
        {"appointmentId": "abc124", "position": 5}
      ]
    }
    ```
    """
    try:
        logger.info(
            f"Recalculating queue: doctor={request.doctorId}, "
            f"date={request.date}, remaining={len(request.remainingAppointments)}"
        )
        
        predictions = queue_prediction_service.recalculate_queue(
            doctor_id=request.doctorId,
            date=request.date,
            current_state=request.currentQueueState,
            remaining_appointments=request.remainingAppointments
        )
        
        logger.info(f"Queue recalculated: {len(predictions)} appointments updated")
        
        return {
            "status": "success",
            "updatedCount": len(predictions),
            "predictions": predictions
        }
        
    except Exception as e:
        logger.error(f"Error recalculating queue: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Recalculation failed: {str(e)}")


@router.get("/doctor-stats/{doctor_id}")
async def get_doctor_statistics(doctor_id: str):
    """
    Get current statistics for a doctor.
    
    **Output:**
    - doctorId: Doctor's ID
    - averageDuration: Average consultation duration
    - averageDelay: Average delay in minutes
    - consultationCount: Total consultations tracked
    - dayPatterns: Average duration by day/hour
    
    **Example Response:**
    ```json
    {
      "doctorId": "507f1f77bcf86cd799439011",
      "averageDuration": 5.2,
      "averageDelay": 8.5,
      "consultationCount": 145,
      "dayPatterns": {
        "0_9": 5.5,
        "0_14": 4.8
      }
    }
    ```
    """
    try:
        stats = queue_prediction_service.get_doctor_statistics(doctor_id)
        return stats
        
    except Exception as e:
        logger.error(f"Error fetching doctor stats: {str(e)}", exc_info=True)
        raise HTTPException(status_code=404, detail=f"Doctor not found: {str(e)}")


@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "queue-prediction",
        "timestamp": datetime.now().isoformat()
    }
