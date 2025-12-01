"""
Main FastAPI application for ML Backend
"""
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from contextlib import asynccontextmanager
import uvicorn
from datetime import datetime

from app.config import get_settings
from app.utils.logger import get_logger
from app.routers import queue_router, doctor_router, training_router
from app.routers.queue_prediction_router import router as queue_prediction_router

settings = get_settings()
logger = get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup and shutdown events
    """
    # Startup
    logger.info("="*50)
    logger.info("ML Backend starting up...")
    logger.info(f"Version: 1.0.0")
    logger.info(f"Environment: {settings.LOGGING_LEVEL}")
    logger.info(f"Port: {settings.PORT}")
    logger.info("="*50)
    
    # Initialize services (models are loaded in their constructors)
    try:
        from app.services.model_service import MLModelService
        from app.services.queue_service import QueueService
        
        # This will trigger model loading
        _ = MLModelService()
        logger.info("ML models initialized successfully")
        
    except Exception as e:
        logger.error(f"Error initializing services: {str(e)}")
    
    yield
    
    # Shutdown
    logger.info("ML Backend shutting down...")


# Create FastAPI application
app = FastAPI(
    title="Healthcare ML Backend",
    description="Machine Learning backend for Healthcare Appointment Queue Optimization",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors"""
    logger.error(f"Validation error: {exc.errors()}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "success": False,
            "message": "Validation error",
            "errors": exc.errors(),
            "timestamp": datetime.now().isoformat()
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions"""
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "message": "Internal server error",
            "error": str(exc),
            "timestamp": datetime.now().isoformat()
        }
    )


# Middleware for request logging
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all requests"""
    start_time = datetime.now()
    
    # Log request
    logger.info(f"Request: {request.method} {request.url.path}")
    
    # Process request
    response = await call_next(request)
    
    # Log response
    duration = (datetime.now() - start_time).total_seconds() * 1000
    logger.info(f"Response: {response.status_code} - Duration: {duration:.2f}ms")
    
    return response


# Include routers
app.include_router(queue_router)
app.include_router(doctor_router)
app.include_router(training_router)
app.include_router(queue_prediction_router)


# Root endpoints
@app.get("/", status_code=status.HTTP_200_OK)
async def root():
    """Root endpoint"""
    return {
        "service": "Healthcare ML Backend",
        "version": "1.0.0",
        "status": "running",
        "timestamp": datetime.now().isoformat(),
        "endpoints": {
            "queue": "/ml/predict-queue",
            "duration": "/ml/predict-duration",
            "delay": "/ml/doctor-delay",
            "train": "/ml/train",
            "log_outcomes": "/ml/log-outcomes",
            "docs": "/docs"
        }
    }


@app.get("/health", status_code=status.HTTP_200_OK)
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "ml_backend",
        "version": "1.0.0",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/status", status_code=status.HTTP_200_OK)
async def get_status():
    """Get detailed status information"""
    try:
        from app.services.model_service import MLModelService
        from pathlib import Path
        
        model_service = MLModelService()
        
        # Check model availability
        models_status = {
            "priority_model": model_service.priority_model is not None,
            "duration_model": model_service.duration_model is not None,
            "delay_model": model_service.delay_model is not None
        }
        
        # Check log files
        logs_exist = {
            "predictions": Path("./logs/predictions.jsonl").exists(),
            "outcomes": Path("./logs/outcomes.jsonl").exists(),
            "training": Path("./logs/training.jsonl").exists()
        }
        
        return {
            "status": "operational",
            "version": "1.0.0",
            "models": models_status,
            "logs": logs_exist,
            "config": {
                "alpha_confirmed": settings.ALPHA_CONFIRMED,
                "beta_wait_time": settings.BETA_WAIT_TIME,
                "gamma_duration_weight": settings.GAMMA_DURATION_WEIGHT,
                "delta_delay_factor": settings.DELTA_DELAY_FACTOR
            },
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting status: {str(e)}")
        return {
            "status": "degraded",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }


if __name__ == "__main__":
    # Run the application
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True,
        log_level=settings.LOGGING_LEVEL.lower()
    )
