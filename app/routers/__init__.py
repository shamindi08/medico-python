"""
Router initialization
"""
from app.routers.queue_router import router as queue_router
from app.routers.doctor_router import router as doctor_router
from app.routers.training_router import router as training_router

__all__ = ["queue_router", "doctor_router", "training_router"]
