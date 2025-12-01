# Healthcare ML Backend

Machine Learning backend for Healthcare Appointment Queue Optimization System.

## Overview

This ML backend provides intelligent queue optimization, appointment duration prediction, and doctor delay forecasting for a healthcare management system. It uses machine learning models to analyze appointment patterns and optimize patient wait times.

## Features

- **Queue Optimization**: Intelligently reorder appointments based on multiple factors
- **Duration Prediction**: Predict consultation duration based on patient and appointment data
- **Delay Forecasting**: Predict doctor delays using historical patterns
- **Model Training**: Retrain models with historical data
- **Outcome Logging**: Track actual outcomes for continuous improvement

## Architecture

```
ml_backend/
├── app/
│   ├── routers/          # API endpoints
│   │   ├── queue_router.py
│   │   ├── doctor_router.py
│   │   └── training_router.py
│   ├── services/         # Business logic
│   │   ├── feature_service.py
│   │   ├── model_service.py
│   │   └── queue_service.py
│   ├── schemas/          # Pydantic models
│   │   └── __init__.py
│   ├── models/           # ML model files (.pkl)
│   ├── utils/            # Utilities
│   │   ├── logger.py
│   │   └── preprocessing.py
│   └── config.py         # Configuration
├── logs/                 # Log files
├── main.py              # FastAPI application
├── requirements.txt     # Dependencies
└── .env                 # Environment variables
```

## Installation

### Prerequisites

- Python 3.9 or higher
- pip

### Setup

1. **Clone or navigate to the project**:
   ```bash
   cd ml_backend
   ```

2. **Create virtual environment**:
   ```bash
   python -m venv venv
   ```

3. **Activate virtual environment**:
   - Windows:
     ```bash
     venv\Scripts\activate
     ```
   - Linux/Mac:
     ```bash
     source venv/bin/activate
     ```

4. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

5. **Configure environment**:
   ```bash
   copy .env.example .env
   ```
   
   Edit `.env` and update:
   - `PORT`: Server port (default: 8001)
   - `EXPRESS_BACKEND_URL`: URL of main Express backend
   - `ALPHA_CONFIRMED`, `BETA_WAIT_TIME`, etc.: Feature weights

## Running the Server

### Development Mode

```bash
python main.py
```

Or with uvicorn directly:
```bash
uvicorn main:app --host 0.0.0.0 --port 8001 --reload
```

### Production Mode

```bash
uvicorn main:app --host 0.0.0.0 --port 8001 --workers 4
```

The server will start at `http://localhost:8001`

## API Endpoints

### Queue Optimization

**POST** `/ml/predict-queue`

Optimize appointment queue for a doctor.

Request:
```json
{
  "doctorId": "doc_123",
  "currentTime": "2025-11-22T09:00:00",
  "doctorHistoricalDelays": [5, 10, 8],
  "appointments": [
    {
      "appointmentId": "apt_456",
      "scheduledTime": "2025-11-22T10:00:00",
      "predictedDuration": 30,
      "confirmed": true,
      "patientType": "follow-up",
      "createdAt": "2025-11-20T14:00:00",
      "patientAge": 45
    }
  ]
}
```

Response:
```json
{
  "doctorId": "doc_123",
  "updatedQueue": [
    {
      "appointmentId": "apt_456",
      "predictedStart": "2025-11-22T09:05:00",
      "predictedEnd": "2025-11-22T09:35:00",
      "priorityScore": 85.5,
      "estimatedWaitTime": 5,
      "confidence": 0.85
    }
  ],
  "doctorDelayEstimate": 5,
  "totalQueueDuration": 180,
  "generatedAt": "2025-11-22T09:00:00",
  "modelVersion": "1.0.0"
}
```

### Duration Prediction

**POST** `/ml/predict-duration`

Predict consultation duration.

Request:
```json
{
  "patientType": "new",
  "patientAge": 35,
  "timeOfDay": 10,
  "dayOfWeek": 1,
  "previousDurations": [30, 35, 28]
}
```

Response:
```json
{
  "predictedDuration": 32,
  "confidence": 0.8,
  "minDuration": 24,
  "maxDuration": 40
}
```

### Doctor Delay Prediction

**POST** `/ml/doctor-delay`

Predict doctor running late/early.

Request:
```json
{
  "doctorId": "doc_123",
  "currentTime": "2025-11-22T10:00:00",
  "patientsWaiting": 5,
  "historicalDelays": [5, 10, 8, 12],
  "scheduledAppointments": 8,
  "averageAppointmentDuration": 30
}
```

Response:
```json
{
  "doctorId": "doc_123",
  "predictedDelay": 10,
  "confidence": 0.75,
  "estimatedCatchUpTime": 12
}
```

### Model Training

**POST** `/ml/train`

Train or retrain ML models.

Request:
```json
{
  "modelType": "all",
  "saveModel": true,
  "trainingData": [
    {
      "appointmentId": "apt_789",
      "doctorId": "doc_123",
      "patientType": "follow-up",
      "scheduledTime": "2025-11-20T10:00:00",
      "actualStartTime": "2025-11-20T10:05:00",
      "actualEndTime": "2025-11-20T10:35:00",
      "actualDuration": 30,
      "wasConfirmed": true,
      "wasNoShow": false,
      "patientAge": 45,
      "dayOfWeek": 2,
      "hourOfDay": 10,
      "waitTime": 5,
      "doctorDelay": 5
    }
  ]
}
```

### Outcome Logging

**POST** `/ml/log-outcomes`

Log actual appointment outcomes.

Request:
```json
{
  "outcomes": [
    {
      "appointmentId": "apt_456",
      "doctorId": "doc_123",
      "scheduledTime": "2025-11-22T10:00:00",
      "actualStartTime": "2025-11-22T10:05:00",
      "actualEndTime": "2025-11-22T10:35:00",
      "wasNoShow": false,
      "wasCancelled": false,
      "actualDuration": 30
    }
  ]
}
```

### Health & Status

- **GET** `/health` - Health check
- **GET** `/status` - Detailed status with model info
- **GET** `/` - API information
- **GET** `/docs` - Interactive API documentation (Swagger)

## Priority Scoring Formula

```
priorityScore = α * confirmed + β * (-waitTime) + γ * durationWeight + δ * delayFactor
```

Where:
- `α` (ALPHA_CONFIRMED): Weight for confirmed appointments (default: 0.3)
- `β` (BETA_WAIT_TIME): Weight for wait time (default: 0.25)
- `γ` (GAMMA_DURATION_WEIGHT): Weight for historical duration (default: 0.25)
- `δ` (DELTA_DELAY_FACTOR): Weight for doctor delay patterns (default: 0.2)

## ML Models

### Priority Model
- **Type**: Random Forest Regressor
- **Features**: 24 features including confirmation status, temporal features, patient type, wait time, historical patterns
- **Output**: Priority score (0-100)

### Duration Model
- **Type**: Gradient Boosting Regressor
- **Features**: 9 features including patient type, age, time of day, historical durations
- **Output**: Predicted duration in minutes

### Delay Model
- **Type**: Random Forest Regressor
- **Features**: 12 features including time of day, workload, historical delays
- **Output**: Predicted delay in minutes

## Integration with Express Backend

The ML backend is designed to work with an Express.js backend:

1. **Express → ML**: Send appointment data for queue optimization
2. **ML → Express**: Return optimized queue with timings
3. **Express → ML**: Log actual outcomes for model improvement
4. **Express → ML**: Trigger model retraining with historical data

Example integration from Express:

```javascript
const axios = require('axios');

// Optimize queue
const response = await axios.post('http://localhost:8001/ml/predict-queue', {
  doctorId: doctor._id,
  appointments: appointmentsData,
  doctorHistoricalDelays: doctor.historicalDelays
});

const optimizedQueue = response.data.updatedQueue;
```

## Logging

Logs are stored in `./logs/`:
- `ml_backend.log` - Application logs
- `predictions.jsonl` - Prediction logs (JSONL format)
- `outcomes.jsonl` - Actual outcomes for retraining
- `training.jsonl` - Training session logs
- `training_data.jsonl` - Historical training data

## Configuration

Key configuration options in `.env`:

```env
# Server
PORT=8001
HOST=0.0.0.0

# Backend integration
EXPRESS_BACKEND_URL=http://localhost:5000

# ML model paths
MODEL_PATH=./app/models/ml_model.pkl
DURATION_MODEL_PATH=./app/models/duration_model.pkl
DELAY_MODEL_PATH=./app/models/delay_model.pkl

# Feature weights
ALPHA_CONFIRMED=0.3
BETA_WAIT_TIME=0.25
GAMMA_DURATION_WEIGHT=0.25
DELTA_DELAY_FACTOR=0.2

# Training
MIN_TRAINING_SAMPLES=100
RETRAIN_THRESHOLD_DAYS=7
```

## Development

### Code Structure

- **Routers**: Define API endpoints
- **Services**: Contain business logic
- **Schemas**: Pydantic models for validation
- **Utils**: Helper functions and utilities

### Adding New Features

1. Define schema in `app/schemas/__init__.py`
2. Add service logic in `app/services/`
3. Create router endpoint in `app/routers/`
4. Register router in `main.py`

### Testing

```bash
pytest
```

With coverage:
```bash
pytest --cov=app
```

## Deployment

### Docker (Optional)

Create `Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8001

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
```

Build and run:
```bash
docker build -t ml-backend .
docker run -p 8001:8001 ml-backend
```

## Troubleshooting

### Models not loading
- Check `MODEL_PATH` in `.env`
- Models are auto-initialized with dummy data if missing
- Train models using `/ml/train` endpoint

### High memory usage
- Reduce `MAX_WORKERS` in `.env`
- Use smaller model parameters
- Implement model quantization

### Slow predictions
- Check feature extraction logic
- Optimize preprocessing
- Use caching for repeated requests

## License

Proprietary - Healthcare Management System

## Support

For issues and questions, contact the development team.
