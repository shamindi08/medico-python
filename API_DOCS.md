# API Documentation

## Complete API Reference for Healthcare ML Backend

### Base URL
```
http://localhost:8001
```

---

## Queue Optimization Endpoints

### 1. Predict Queue
**Endpoint**: `POST /ml/predict-queue`

**Description**: Optimizes appointment queue by predicting priority scores and reordering appointments.

**Request Body**:
```json
{
  "doctorId": "string (required)",
  "currentTime": "datetime (optional, defaults to now)",
  "doctorHistoricalDelays": ["array of integers (minutes)"],
  "appointments": [
    {
      "appointmentId": "string (required)",
      "scheduledTime": "datetime (required)",
      "predictedDuration": "integer (optional)",
      "confirmed": "boolean (default: false)",
      "patientType": "enum: 'new', 'follow-up', 'emergency' (required)",
      "createdAt": "datetime (required)",
      "lastStatusUpdate": "datetime (optional)",
      "patientId": "string (optional)",
      "patientAge": "integer (optional)",
      "patientGender": "string (optional)",
      "previousNoShows": "integer (default: 0)",
      "previousDurations": ["array of integers (optional)"]
    }
  ]
}
```

**Response**:
```json
{
  "doctorId": "string",
  "updatedQueue": [
    {
      "appointmentId": "string",
      "predictedStart": "datetime",
      "predictedEnd": "datetime",
      "priorityScore": "float (0-100)",
      "estimatedWaitTime": "integer (minutes)",
      "confidence": "float (0-1)"
    }
  ],
  "doctorDelayEstimate": "integer (minutes)",
  "totalQueueDuration": "integer (minutes)",
  "generatedAt": "datetime",
  "modelVersion": "string"
}
```

**Example**:
```bash
curl -X POST http://localhost:8001/ml/predict-queue \
  -H "Content-Type: application/json" \
  -d '{
    "doctorId": "doc_123",
    "appointments": [
      {
        "appointmentId": "apt_1",
        "scheduledTime": "2025-11-22T10:00:00",
        "confirmed": true,
        "patientType": "follow-up",
        "createdAt": "2025-11-20T14:00:00",
        "patientAge": 45
      }
    ]
  }'
```

---

## Duration Prediction Endpoints

### 2. Predict Duration
**Endpoint**: `POST /ml/predict-duration`

**Description**: Predicts expected consultation duration for an appointment.

**Request Body**:
```json
{
  "patientType": "enum: 'new', 'follow-up', 'emergency' (required)",
  "patientAge": "integer (optional)",
  "patientGender": "string (optional)",
  "chiefComplaint": "string (optional)",
  "doctorSpecialty": "string (optional)",
  "previousDurations": ["array of integers (optional)"],
  "timeOfDay": "integer 0-23 (optional)",
  "dayOfWeek": "integer 0-6 (optional)"
}
```

**Response**:
```json
{
  "predictedDuration": "integer (minutes)",
  "confidence": "float (0-1)",
  "minDuration": "integer (minutes)",
  "maxDuration": "integer (minutes)"
}
```

**Example**:
```bash
curl -X POST http://localhost:8001/ml/predict-duration \
  -H "Content-Type: application/json" \
  -d '{
    "patientType": "new",
    "patientAge": 35,
    "timeOfDay": 10,
    "previousDurations": [30, 35, 28]
  }'
```

---

## Delay Prediction Endpoints

### 3. Predict Doctor Delay
**Endpoint**: `POST /ml/doctor-delay`

**Description**: Predicts how late or early a doctor will be.

**Request Body**:
```json
{
  "doctorId": "string (required)",
  "currentTime": "datetime (required)",
  "patientsWaiting": "integer (required)",
  "historicalDelays": ["array of integers (minutes)"],
  "scheduledAppointments": "integer (required)",
  "averageAppointmentDuration": "integer (default: 30)"
}
```

**Response**:
```json
{
  "doctorId": "string",
  "predictedDelay": "integer (minutes)",
  "confidence": "float (0-1)",
  "estimatedCatchUpTime": "integer or null (minutes)"
}
```

**Example**:
```bash
curl -X POST http://localhost:8001/ml/doctor-delay \
  -H "Content-Type: application/json" \
  -d '{
    "doctorId": "doc_123",
    "currentTime": "2025-11-22T10:00:00",
    "patientsWaiting": 5,
    "historicalDelays": [5, 10, 8],
    "scheduledAppointments": 8
  }'
```

---

## Training Endpoints

### 4. Train Models
**Endpoint**: `POST /ml/train`

**Description**: Train or retrain ML models with historical data.

**Request Body**:
```json
{
  "modelType": "enum: 'priority', 'duration', 'delay', 'all' (default: 'all')",
  "saveModel": "boolean (default: true)",
  "trainingData": [
    {
      "appointmentId": "string (required)",
      "doctorId": "string (required)",
      "patientType": "enum (required)",
      "scheduledTime": "datetime (required)",
      "actualStartTime": "datetime (optional)",
      "actualEndTime": "datetime (optional)",
      "actualDuration": "integer (optional)",
      "wasConfirmed": "boolean (required)",
      "wasNoShow": "boolean (required)",
      "patientAge": "integer (optional)",
      "dayOfWeek": "integer (required)",
      "hourOfDay": "integer (required)",
      "waitTime": "integer (required)",
      "doctorDelay": "integer (required)"
    }
  ]
}
```

**Response**:
```json
{
  "success": "boolean",
  "message": "string",
  "metrics": {
    "priority": {
      "mae": "float",
      "rmse": "float",
      "r2": "float"
    },
    "duration": { "..." },
    "delay": { "..." }
  },
  "modelVersion": "string",
  "trainedAt": "datetime",
  "samplesUsed": "integer"
}
```

### 5. Get Training Status
**Endpoint**: `GET /ml/training/status`

**Description**: Get current model status and available training data.

**Response**:
```json
{
  "modelVersion": "string",
  "modelsAvailable": {
    "priority_model": "boolean",
    "duration_model": "boolean",
    "delay_model": "boolean"
  },
  "availableTrainingData": "integer",
  "timestamp": "datetime"
}
```

---

## Outcome Logging Endpoints

### 6. Log Outcomes
**Endpoint**: `POST /ml/log-outcomes`

**Description**: Log actual appointment outcomes for future model training.

**Request Body**:
```json
{
  "outcomes": [
    {
      "appointmentId": "string (required)",
      "doctorId": "string (required)",
      "scheduledTime": "datetime (required)",
      "actualStartTime": "datetime (required)",
      "actualEndTime": "datetime (required)",
      "wasNoShow": "boolean (default: false)",
      "wasCancelled": "boolean (default: false)",
      "predictedDuration": "integer (optional)",
      "actualDuration": "integer (required)",
      "predictedPriorityScore": "float (optional)",
      "notes": "string (optional)"
    }
  ]
}
```

**Response**:
```json
{
  "success": "boolean",
  "message": "string",
  "logged_count": "integer"
}
```

---

## Health & Status Endpoints

### 7. Health Check
**Endpoint**: `GET /health`

**Response**:
```json
{
  "status": "healthy",
  "service": "ml_backend",
  "version": "1.0.0",
  "timestamp": "datetime"
}
```

### 8. Detailed Status
**Endpoint**: `GET /status`

**Response**:
```json
{
  "status": "operational",
  "version": "1.0.0",
  "models": {
    "priority_model": "boolean",
    "duration_model": "boolean",
    "delay_model": "boolean"
  },
  "logs": {
    "predictions": "boolean",
    "outcomes": "boolean",
    "training": "boolean"
  },
  "config": {
    "alpha_confirmed": "float",
    "beta_wait_time": "float",
    "gamma_duration_weight": "float",
    "delta_delay_factor": "float"
  },
  "timestamp": "datetime"
}
```

### 9. Root
**Endpoint**: `GET /`

**Response**: API information and available endpoints

---

## Error Responses

All endpoints may return error responses:

### 400 Bad Request
```json
{
  "success": false,
  "message": "Error description",
  "timestamp": "datetime"
}
```

### 422 Validation Error
```json
{
  "success": false,
  "message": "Validation error",
  "errors": ["array of validation errors"],
  "timestamp": "datetime"
}
```

### 500 Internal Server Error
```json
{
  "success": false,
  "message": "Internal server error",
  "error": "error details",
  "timestamp": "datetime"
}
```

---

## Rate Limiting

No rate limiting implemented by default. Consider adding rate limiting middleware for production.

## Authentication

No authentication required by default. Consider adding API key authentication for production:

```python
# Add to middleware
@app.middleware("http")
async def verify_api_key(request: Request, call_next):
    api_key = request.headers.get("X-API-Key")
    if api_key != settings.API_SECRET_KEY:
        return JSONResponse(status_code=401, content={"error": "Invalid API key"})
    return await call_next(request)
```

## Interactive Documentation

- Swagger UI: `http://localhost:8001/docs`
- ReDoc: `http://localhost:8001/redoc`
