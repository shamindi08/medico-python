"""
Doctor-specific prediction router
"""
from fastapi import APIRouter, HTTPException, status
from datetime import datetime
from app.schemas import (
    DurationPredictionRequest, DurationPredictionResponse,
    DoctorDelayRequest, DoctorDelayResponse
)
from app.services.feature_service import FeatureService
from app.services.model_service import MLModelService
from app.utils.logger import get_logger

router = APIRouter(prefix="/ml", tags=["doctor"])
logger = get_logger()
feature_service = FeatureService()
model_service = MLModelService()


@router.post("/predict-duration", response_model=DurationPredictionResponse, status_code=status.HTTP_200_OK)
async def predict_duration(request: DurationPredictionRequest):
    """
    Predict expected consultation duration
    
    Based on:
    - Patient type (new/follow-up/emergency)
    - Patient demographics
    - Historical patterns
    - Time of day
    - Day of week
    
    Returns predicted duration with confidence interval
    """
    try:
        logger.info(f"Received duration prediction request for {request.patientType} patient")
        
        # Extract features
        features = feature_service.extract_duration_features(request.model_dump())
        
        # Predict duration
        duration, confidence, min_dur, max_dur = model_service.predict_duration(features)
        
        response = DurationPredictionResponse(
            predictedDuration=int(duration),
            confidence=confidence,
            minDuration=int(min_dur),
            maxDuration=int(max_dur)
        )
        
        logger.info(f"Predicted duration: {duration:.1f} minutes (confidence: {confidence:.2f})")
        
        return response
        
    except Exception as e:
        logger.error(f"Error in predict_duration endpoint: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to predict duration: {str(e)}"
        )


@router.post("/doctor-delay", response_model=DoctorDelayResponse, status_code=status.HTTP_200_OK)
async def predict_doctor_delay(request: DoctorDelayRequest):
    """
    Predict how late or early a doctor will be
    
    Based on:
    - Historical delay patterns
    - Number of patients waiting
    - Scheduled appointments remaining
    - Time of day
    - Day of week
    
    Returns predicted delay in minutes
    """
    try:
        logger.info(f"Received delay prediction request for doctor {request.doctorId}")
        
        # Extract features
        features = feature_service.extract_delay_features(request.model_dump())
        
        # Predict delay
        delay, confidence = model_service.predict_doctor_delay(features)
        
        # Calculate estimated catch-up time if running late
        catch_up_time = None
        if delay > 10:
            # Estimate how long to get back on schedule
            avg_duration = request.averageAppointmentDuration or 30
            catch_up_time = int(delay * 1.2)  # Add 20% buffer
        
        response = DoctorDelayResponse(
            doctorId=request.doctorId,
            predictedDelay=int(delay),
            confidence=confidence,
            estimatedCatchUpTime=catch_up_time
        )
        
        logger.info(f"Predicted delay for doctor {request.doctorId}: {delay:.1f} minutes")
        
        return response
        
    except Exception as e:
        logger.error(f"Error in predict_doctor_delay endpoint: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to predict doctor delay: {str(e)}"
        )


@router.get("/doctor/health", status_code=status.HTTP_200_OK)
async def doctor_health_check():
    """Health check endpoint for doctor service"""
    return {
        "status": "healthy",
        "service": "doctor_predictions",
        "timestamp": datetime.now().isoformat()
    }
