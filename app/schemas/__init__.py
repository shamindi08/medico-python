"""
Pydantic schemas for request/response validation
"""
from pydantic import BaseModel, Field, field_validator
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


class PatientType(str, Enum):
    """Patient visit type"""
    NEW = "new"
    FOLLOW_UP = "follow-up"
    EMERGENCY = "emergency"


class AppointmentStatus(str, Enum):
    """Appointment status"""
    SCHEDULED = "scheduled"
    CONFIRMED = "confirmed"
    IN_PROGRESS = "in-progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    NO_SHOW = "no-show"


class AppointmentData(BaseModel):
    """Individual appointment data"""
    appointmentId: str = Field(..., description="Unique appointment identifier")
    scheduledTime: datetime = Field(..., description="Scheduled appointment time")
    predictedDuration: Optional[int] = Field(None, description="Predicted duration in minutes")
    confirmed: bool = Field(default=False, description="Whether patient confirmed attendance")
    patientType: PatientType = Field(..., description="Type of patient visit")
    createdAt: datetime = Field(..., description="When appointment was created")
    lastStatusUpdate: Optional[datetime] = Field(None, description="Last status change timestamp")
    patientId: Optional[str] = Field(None, description="Patient identifier")
    patientAge: Optional[int] = Field(None, description="Patient age")
    patientGender: Optional[str] = Field(None, description="Patient gender")
    chiefComplaint: Optional[str] = Field(None, description="Reason for visit")
    previousNoShows: Optional[int] = Field(0, description="Patient's previous no-show count")
    previousDurations: Optional[List[int]] = Field(default_factory=list, description="Historical consultation durations")
    
    class Config:
        json_schema_extra = {
            "example": {
                "appointmentId": "apt_123456",
                "scheduledTime": "2025-11-22T10:30:00",
                "predictedDuration": 30,
                "confirmed": True,
                "patientType": "follow-up",
                "createdAt": "2025-11-20T14:20:00",
                "lastStatusUpdate": "2025-11-21T09:15:00",
                "patientId": "pat_789",
                "patientAge": 45,
                "previousNoShows": 0,
                "previousDurations": [25, 30, 28]
            }
        }


class QueuePredictionRequest(BaseModel):
    """Request for queue prediction"""
    doctorId: str = Field(..., description="Doctor identifier")
    appointments: List[AppointmentData] = Field(..., description="List of appointments to optimize")
    doctorHistoricalDelays: Optional[List[int]] = Field(default_factory=list, description="Doctor's historical delays in minutes")
    currentTime: Optional[datetime] = Field(default_factory=datetime.now, description="Current timestamp")
    
    class Config:
        json_schema_extra = {
            "example": {
                "doctorId": "doc_456",
                "currentTime": "2025-11-22T09:00:00",
                "doctorHistoricalDelays": [5, 10, -3, 8, 12],
                "appointments": []
            }
        }


class OptimizedAppointment(BaseModel):
    """Optimized appointment with predictions"""
    appointmentId: str
    predictedStart: datetime
    predictedEnd: datetime
    priorityScore: float
    estimatedWaitTime: int = Field(..., description="Expected wait time in minutes")
    confidence: float = Field(..., description="Prediction confidence 0-1")


class QueueResponse(BaseModel):
    """Response with optimized queue"""
    doctorId: str
    updatedQueue: List[OptimizedAppointment]
    doctorDelayEstimate: int = Field(..., description="Expected doctor delay in minutes")
    totalQueueDuration: int = Field(..., description="Total expected duration in minutes")
    generatedAt: datetime
    modelVersion: str = Field(default="1.0.0", description="ML model version")
    
    class Config:
        json_schema_extra = {
            "example": {
                "doctorId": "doc_456",
                "updatedQueue": [],
                "doctorDelayEstimate": 8,
                "totalQueueDuration": 180,
                "generatedAt": "2025-11-22T09:05:00",
                "modelVersion": "1.0.0"
            }
        }


class DurationPredictionRequest(BaseModel):
    """Request for duration prediction"""
    patientType: PatientType
    patientAge: Optional[int] = None
    patientGender: Optional[str] = None
    chiefComplaint: Optional[str] = None
    doctorSpecialty: Optional[str] = None
    previousDurations: Optional[List[int]] = Field(default_factory=list)
    timeOfDay: Optional[int] = Field(None, description="Hour of day (0-23)")
    dayOfWeek: Optional[int] = Field(None, description="Day of week (0-6)")


class DurationPredictionResponse(BaseModel):
    """Response with duration prediction"""
    predictedDuration: int = Field(..., description="Predicted duration in minutes")
    confidence: float = Field(..., description="Prediction confidence 0-1")
    minDuration: int = Field(..., description="Minimum expected duration")
    maxDuration: int = Field(..., description="Maximum expected duration")


class DoctorDelayRequest(BaseModel):
    """Request for doctor delay prediction"""
    doctorId: str
    currentTime: datetime
    patientsWaiting: int
    historicalDelays: List[int] = Field(default_factory=list, description="Recent delays in minutes")
    scheduledAppointments: int = Field(..., description="Number of appointments remaining")
    averageAppointmentDuration: Optional[int] = Field(30, description="Average duration per appointment")


class DoctorDelayResponse(BaseModel):
    """Response with doctor delay prediction"""
    doctorId: str
    predictedDelay: int = Field(..., description="Predicted delay in minutes")
    confidence: float
    estimatedCatchUpTime: Optional[int] = Field(None, description="Time to get back on schedule")


class TrainingDataPoint(BaseModel):
    """Single training data point"""
    appointmentId: str
    doctorId: str
    patientType: PatientType
    scheduledTime: datetime
    actualStartTime: Optional[datetime] = None
    actualEndTime: Optional[datetime] = None
    actualDuration: Optional[int] = None
    wasConfirmed: bool
    wasNoShow: bool
    patientAge: Optional[int] = None
    dayOfWeek: int
    hourOfDay: int
    waitTime: int
    doctorDelay: int = Field(..., description="Doctor's delay at this appointment")


class TrainingRequest(BaseModel):
    """Request to train/retrain models"""
    trainingData: List[TrainingDataPoint] = Field(..., description="Historical data for training")
    modelType: str = Field(default="all", description="Which model to train: 'queue', 'duration', 'delay', or 'all'")
    saveModel: bool = Field(default=True, description="Whether to save trained model")


class TrainingResponse(BaseModel):
    """Response after training"""
    success: bool
    message: str
    metrics: Dict[str, Any] = Field(default_factory=dict, description="Model performance metrics")
    modelVersion: str
    trainedAt: datetime
    samplesUsed: int


class OutcomeLog(BaseModel):
    """Log of actual appointment outcome"""
    appointmentId: str
    doctorId: str
    scheduledTime: datetime
    actualStartTime: datetime
    actualEndTime: datetime
    wasNoShow: bool = False
    wasCancelled: bool = False
    predictedDuration: Optional[int] = None
    actualDuration: int
    predictedPriorityScore: Optional[float] = None
    notes: Optional[str] = None
    loggedAt: datetime = Field(default_factory=datetime.now)


class OutcomeLogRequest(BaseModel):
    """Request to log outcomes"""
    outcomes: List[OutcomeLog]


class OutcomeLogResponse(BaseModel):
    """Response after logging outcomes"""
    success: bool
    message: str
    logged_count: int
