"""
Queue optimization router
"""
from fastapi import APIRouter, HTTPException, status
from datetime import datetime
from app.schemas import QueuePredictionRequest, QueueResponse
from app.services.queue_service import QueueService
from app.utils.logger import get_logger

router = APIRouter(prefix="/ml", tags=["queue"])
logger = get_logger()
queue_service = QueueService()


@router.post("/predict-queue", response_model=QueueResponse, status_code=status.HTTP_200_OK)
async def predict_queue(request: QueuePredictionRequest):
    """
    Predict and optimize appointment queue for a doctor
    
    This endpoint:
    - Extracts features from appointments
    - Predicts priority scores
    - Predicts doctor delay
    - Reorders appointments by priority
    - Calculates predicted start/end times
    
    Returns optimized queue with timings
    """
    try:
        logger.info(f"Received queue prediction request for doctor {request.doctorId}")
        
        if not request.appointments or len(request.appointments) == 0:
            logger.warning(f"No appointments provided for doctor {request.doctorId}")
            return QueueResponse(
                doctorId=request.doctorId,
                updatedQueue=[],
                doctorDelayEstimate=0,
                totalQueueDuration=0,
                generatedAt=datetime.now(),
                modelVersion="1.0.0"
            )
        
        # Optimize queue
        response = queue_service.optimize_queue(request)
        
        logger.info(f"Successfully optimized queue for doctor {request.doctorId} - {len(response.updatedQueue)} appointments")
        
        return response
        
    except Exception as e:
        logger.error(f"Error in predict_queue endpoint: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to optimize queue: {str(e)}"
        )


@router.get("/queue/health", status_code=status.HTTP_200_OK)
async def queue_health_check():
    """Health check endpoint for queue service"""
    return {
        "status": "healthy",
        "service": "queue_optimization",
        "timestamp": datetime.now().isoformat()
    }
