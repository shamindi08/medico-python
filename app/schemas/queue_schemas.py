"""
Queue Prediction Schemas for Real-Time and Future Date Predictions
"""
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, Field


class CurrentPatientStatus(BaseModel):
    """Current status of a patient in the queue"""
    appointmentId: str
    actualStartTime: Optional[datetime] = None
    actualDuration: Optional[int] = None  # minutes
    isDelayed: bool = False
    delayMinutes: int = 0


class QueueStateUpdate(BaseModel):
    """Real-time queue state from staff"""
    currentPatientNumber: int = Field(..., ge=1, description="Current patient being seen (1-based)")
    currentTime: datetime = Field(default_factory=datetime.now)
    delayMinutes: Optional[int] = Field(0, description="Doctor delay in minutes")
    forceUpdate: bool = Field(False, description="Force recalculation of entire queue")
    completedPatients: List[CurrentPatientStatus] = Field(default_factory=list)


class PredictTimeRequest(BaseModel):
    """Request for real-time queue position prediction"""
    doctorId: str
    appointmentDate: datetime
    patientNumberInQueue: int = Field(..., ge=1)
    currentQueueState: Optional[QueueStateUpdate] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "doctorId": "507f1f77bcf86cd799439011",
                "appointmentDate": "2025-11-22T09:00:00",
                "patientNumberInQueue": 5,
                "currentQueueState": {
                    "currentPatientNumber": 2,
                    "currentTime": "2025-11-22T09:15:00",
                    "delayMinutes": 10,
                    "forceUpdate": False
                }
            }
        }


class PredictTimeResponse(BaseModel):
    """Response with predicted consultation time"""
    predictedStartTime: datetime
    predictedWaitMinutes: int
    estimatedDuration: int = Field(5, description="Expected consultation duration in minutes")
    confidence: float = Field(..., ge=0, le=1)
    lastUpdated: datetime = Field(default_factory=datetime.now)
    queuePosition: int
    patientsAhead: int
    
    class Config:
        json_schema_extra = {
            "example": {
                "predictedStartTime": "2025-11-22T09:45:00",
                "predictedWaitMinutes": 45,
                "estimatedDuration": 5,
                "confidence": 0.85,
                "lastUpdated": "2025-11-22T09:15:00",
                "queuePosition": 5,
                "patientsAhead": 4
            }
        }


class HistoricalQueueData(BaseModel):
    """Historical data point for training"""
    appointmentId: str
    doctorId: str
    date: datetime
    queuePosition: int
    scheduledTime: datetime
    actualStartTime: datetime
    actualEndTime: datetime
    actualDuration: int  # minutes
    patientType: str = "REGULAR"
    wasDelayed: bool = False
    dayOfWeek: int  # 0=Monday, 6=Sunday


class PredictFutureDateRequest(BaseModel):
    """Request for future appointment prediction"""
    doctorId: str
    appointmentDate: datetime
    appointmentNumber: int = Field(..., ge=1, description="Position in queue for that day")
    historicalData: Optional[List[HistoricalQueueData]] = Field(default_factory=list)
    expectedPatientsCount: Optional[int] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "doctorId": "507f1f77bcf86cd799439011",
                "appointmentDate": "2025-11-25T09:00:00",
                "appointmentNumber": 3,
                "expectedPatientsCount": 10,
                "historicalData": []
            }
        }


class PredictFutureDateResponse(BaseModel):
    """Response with predicted consultation time for future date"""
    predictedConsultationTime: datetime
    predictedStartTime: datetime
    predictedEndTime: datetime
    estimatedWaitMinutes: int
    estimatedDuration: int = 5
    confidence: float = Field(..., ge=0, le=1)
    basedOnHistoricalSamples: int
    doctorAverageDuration: float
    dayOfWeekPattern: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "predictedConsultationTime": "2025-11-25T09:30:00",
                "predictedStartTime": "2025-11-25T09:30:00",
                "predictedEndTime": "2025-11-25T09:35:00",
                "estimatedWaitMinutes": 30,
                "estimatedDuration": 5,
                "confidence": 0.75,
                "basedOnHistoricalSamples": 45,
                "doctorAverageDuration": 5.2,
                "dayOfWeekPattern": "MONDAY_MORNING"
            }
        }


class QueueRecalculationRequest(BaseModel):
    """Request to recalculate entire queue after update"""
    doctorId: str
    date: datetime
    currentQueueState: QueueStateUpdate
    remainingAppointments: List[dict]
