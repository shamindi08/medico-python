"""
Model training and outcome logging router
"""
from fastapi import APIRouter, HTTPException, status, BackgroundTasks
from datetime import datetime
from typing import List
import json
from pathlib import Path

from app.schemas import (
    TrainingRequest, TrainingResponse,
    OutcomeLogRequest, OutcomeLogResponse,
    OutcomeLog
)
from app.services.model_service import MLModelService
from app.utils.logger import get_logger

router = APIRouter(prefix="/ml", tags=["training"])
logger = get_logger()
model_service = MLModelService()


@router.post("/train", response_model=TrainingResponse, status_code=status.HTTP_200_OK)
async def train_models(request: TrainingRequest, background_tasks: BackgroundTasks):
    """
    Train or retrain ML models with historical data
    
    Accepts historical appointment data and trains:
    - Priority/Queue optimization model
    - Duration prediction model
    - Doctor delay prediction model
    
    Training can be done for specific model or all models.
    This is a potentially long-running operation.
    """
    try:
        logger.info(f"Received training request for {request.modelType} model(s) with {len(request.trainingData)} samples")
        
        if not request.trainingData or len(request.trainingData) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No training data provided"
            )
        
        # Convert to dict format
        training_data = [point.model_dump() for point in request.trainingData]
        
        # Train models
        results = model_service.train_models(training_data, request.modelType)
        
        if not results["success"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=results.get("message", "Training failed")
            )
        
        response = TrainingResponse(
            success=True,
            message=results["message"],
            metrics=results["metrics"],
            modelVersion=model_service.model_version,
            trainedAt=datetime.now(),
            samplesUsed=len(training_data)
        )
        
        logger.info(f"Successfully trained {len(results['models_trained'])} model(s)")
        
        # Optionally save training data for future use in background
        if request.saveModel:
            background_tasks.add_task(save_training_data, training_data)
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in train endpoint: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Training failed: {str(e)}"
        )


@router.post("/log-outcomes", response_model=OutcomeLogResponse, status_code=status.HTTP_201_CREATED)
async def log_outcomes(request: OutcomeLogRequest):
    """
    Log actual appointment outcomes for model improvement
    
    This endpoint accepts real outcomes (actual start/end times, durations, no-shows)
    to build a dataset for future model retraining.
    
    Logs are stored in JSONL format for easy ingestion.
    """
    try:
        logger.info(f"Received {len(request.outcomes)} outcome logs")
        
        if not request.outcomes or len(request.outcomes) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No outcomes provided"
            )
        
        # Save outcomes to log file
        logged_count = 0
        log_file = Path("./logs/outcomes.jsonl")
        log_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(log_file, "a") as f:
            for outcome in request.outcomes:
                try:
                    # Convert to dict and write as JSON line
                    outcome_dict = outcome.model_dump()
                    
                    # Convert datetime to ISO format
                    for key in outcome_dict:
                        if isinstance(outcome_dict[key], datetime):
                            outcome_dict[key] = outcome_dict[key].isoformat()
                    
                    f.write(json.dumps(outcome_dict) + "\n")
                    logged_count += 1
                    
                except Exception as e:
                    logger.error(f"Error logging outcome {outcome.appointmentId}: {str(e)}")
                    continue
        
        response = OutcomeLogResponse(
            success=True,
            message=f"Successfully logged {logged_count} outcomes",
            logged_count=logged_count
        )
        
        logger.info(f"Logged {logged_count} outcomes to {log_file}")
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in log_outcomes endpoint: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to log outcomes: {str(e)}"
        )


@router.get("/training/status", status_code=status.HTTP_200_OK)
async def get_training_status():
    """
    Get current model status and statistics
    
    Returns information about:
    - Model versions
    - Last training date
    - Available training data count
    """
    try:
        # Count available outcomes for training
        outcome_log = Path("./logs/outcomes.jsonl")
        outcome_count = 0
        if outcome_log.exists():
            with open(outcome_log, "r") as f:
                outcome_count = sum(1 for _ in f)
        
        # Check model files
        model_files = {
            "priority_model": Path(model_service.model_service.priority_model if hasattr(model_service, 'model_service') else "./app/models/ml_model.pkl").exists(),
            "duration_model": Path("./app/models/duration_model.pkl").exists(),
            "delay_model": Path("./app/models/delay_model.pkl").exists()
        }
        
        return {
            "modelVersion": model_service.model_version,
            "modelsAvailable": model_files,
            "availableTrainingData": outcome_count,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting training status: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get training status: {str(e)}"
        )


@router.get("/training/health", status_code=status.HTTP_200_OK)
async def training_health_check():
    """Health check endpoint for training service"""
    return {
        "status": "healthy",
        "service": "model_training",
        "timestamp": datetime.now().isoformat()
    }


def save_training_data(training_data: List[dict]):
    """
    Background task to save training data
    
    Args:
        training_data: List of training data points
    """
    try:
        log_file = Path("./logs/training_data.jsonl")
        log_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(log_file, "a") as f:
            for data_point in training_data:
                # Convert datetime to ISO format
                for key in data_point:
                    if isinstance(data_point[key], datetime):
                        data_point[key] = data_point[key].isoformat()
                
                f.write(json.dumps(data_point) + "\n")
        
        logger.info(f"Saved {len(training_data)} training data points")
        
    except Exception as e:
        logger.error(f"Error saving training data: {str(e)}")
