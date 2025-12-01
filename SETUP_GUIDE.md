# Complete Setup Guide - ML Backend

## Quick Start Guide

### Prerequisites
- Python 3.9 or higher
- pip (Python package manager)
- 2GB RAM minimum
- Windows/Linux/Mac OS

### Installation Steps

#### 1. Navigate to ML Backend Directory
```bash
cd d:\MedicalFinalProject\ml_backend
```

#### 2. Create Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

#### 3. Install Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

This will install:
- FastAPI (web framework)
- scikit-learn (ML models)
- pandas & numpy (data processing)
- uvicorn (ASGI server)
- Other dependencies

#### 4. Configure Environment
```bash
# Windows
copy .env.example .env

# Linux/Mac
cp .env.example .env
```

Edit `.env` file:
```env
PORT=8001
EXPRESS_BACKEND_URL=http://localhost:5000
LOGGING_LEVEL=INFO
```

#### 5. Create Log Directory
```bash
mkdir logs
```

#### 6. Run the Server
```bash
# Development mode with auto-reload
python main.py

# Or with uvicorn directly
uvicorn main:app --host 0.0.0.0 --port 8001 --reload
```

#### 7. Verify Installation
Open your browser and go to:
- Health Check: http://localhost:8001/health
- API Docs: http://localhost:8001/docs
- Status: http://localhost:8001/status

You should see:
```json
{
  "status": "healthy",
  "service": "ml_backend",
  "version": "1.0.0",
  "timestamp": "..."
}
```

---

## Testing the Installation

### Option 1: Using Python Test Script
```bash
python example_integration.py
```

### Option 2: Using cURL

**Test Health:**
```bash
curl http://localhost:8001/health
```

**Test Queue Optimization:**
```bash
curl -X POST http://localhost:8001/ml/predict-queue \
  -H "Content-Type: application/json" \
  -d "{\"doctorId\":\"doc_123\",\"appointments\":[]}"
```

### Option 3: Using Swagger UI
Visit http://localhost:8001/docs and test endpoints interactively.

---

## Integration with Express Backend

### Step 1: Install axios in Express Backend
```bash
cd ../medicoback
npm install axios
```

### Step 2: Create ML Service Module

Create `medicoback/src/services/mlService.js`:
```javascript
const axios = require('axios');

const ML_BASE_URL = process.env.ML_BACKEND_URL || 'http://localhost:8001';

class MLService {
  async optimizeQueue(doctorId, appointments) {
    try {
      const response = await axios.post(`${ML_BASE_URL}/ml/predict-queue`, {
        doctorId,
        appointments
      });
      return response.data;
    } catch (error) {
      console.error('ML Service Error:', error.message);
      throw error;
    }
  }
}

module.exports = new MLService();
```

### Step 3: Use in Doctor Controller

```javascript
const mlService = require('../services/mlService');

// In your appointment booking/update logic
const optimizedQueue = await mlService.optimizeQueue(
  doctorId,
  doctorAppointments
);

// Update appointments with predicted times
for (const apt of optimizedQueue.updatedQueue) {
  await Appointment.findByIdAndUpdate(apt.appointmentId, {
    predictedStart: apt.predictedStart,
    predictedEnd: apt.predictedEnd,
    priorityScore: apt.priorityScore
  });
}
```

---

## Configuration Guide

### Environment Variables

**Required:**
- `PORT` - Server port (default: 8001)
- `EXPRESS_BACKEND_URL` - Your Express backend URL

**Optional but Recommended:**
- `LOGGING_LEVEL` - INFO, DEBUG, WARNING, ERROR
- `MODEL_PATH` - Path to store ML models
- `ALPHA_CONFIRMED` - Weight for confirmed appointments (0-1)
- `BETA_WAIT_TIME` - Weight for wait time (0-1)
- `GAMMA_DURATION_WEIGHT` - Weight for duration (0-1)
- `DELTA_DELAY_FACTOR` - Weight for doctor delay (0-1)

### Tuning Priority Weights

The priority scoring uses weighted features. Adjust these in `.env`:

```env
# Give more weight to confirmed appointments
ALPHA_CONFIRMED=0.4
BETA_WAIT_TIME=0.2
GAMMA_DURATION_WEIGHT=0.2
DELTA_DELAY_FACTOR=0.2
```

Higher values = more importance in priority calculation.

---

## Training the Models

### Initial Training

The system starts with basic models trained on dummy data. To train with real data:

1. **Collect Historical Data**
   - Appointment outcomes
   - Actual durations
   - Doctor delays
   - Patient no-shows

2. **Prepare Training Data**
   ```python
   training_data = [
       {
           "appointmentId": "apt_001",
           "doctorId": "doc_123",
           "patientType": "follow-up",
           "scheduledTime": "2025-11-20T10:00:00",
           "actualStartTime": "2025-11-20T10:05:00",
           "actualEndTime": "2025-11-20T10:35:00",
           "actualDuration": 30,
           "wasConfirmed": True,
           "wasNoShow": False,
           "patientAge": 45,
           "dayOfWeek": 2,
           "hourOfDay": 10,
           "waitTime": 5,
           "doctorDelay": 5
       },
       # ... more data points
   ]
   ```

3. **Train via API**
   ```bash
   curl -X POST http://localhost:8001/ml/train \
     -H "Content-Type: application/json" \
     -d @training_data.json
   ```

### Continuous Improvement

Use the outcome logging endpoint after each appointment:

```javascript
// In Express backend after appointment completion
await axios.post('http://localhost:8001/ml/log-outcomes', {
  outcomes: [{
    appointmentId: appointment._id,
    doctorId: appointment.doctor,
    scheduledTime: appointment.scheduledTime,
    actualStartTime: appointment.actualStartTime,
    actualEndTime: appointment.actualEndTime,
    actualDuration: actualDurationMinutes,
    wasNoShow: appointment.status === 'no-show'
  }]
});
```

The system will accumulate outcomes and you can retrain periodically.

---

## Production Deployment

### 1. Security Hardening

Add API key authentication:
```python
# In main.py
@app.middleware("http")
async def verify_api_key(request: Request, call_next):
    if request.url.path.startswith("/ml"):
        api_key = request.headers.get("X-API-Key")
        if api_key != settings.API_SECRET_KEY:
            return JSONResponse(
                status_code=401,
                content={"error": "Unauthorized"}
            )
    return await call_next(request)
```

### 2. Production Server

Use gunicorn for production:
```bash
pip install gunicorn

# Run with workers
gunicorn main:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8001
```

### 3. Process Manager (Windows)

Use `nssm` or Windows Service:
```bash
nssm install MLBackend "C:\path\to\venv\Scripts\python.exe" "C:\path\to\main.py"
nssm start MLBackend
```

### 4. Process Manager (Linux)

Create systemd service `/etc/systemd/system/ml-backend.service`:
```ini
[Unit]
Description=ML Backend Service
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/path/to/ml_backend
Environment="PATH=/path/to/venv/bin"
ExecStart=/path/to/venv/bin/python main.py
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable ml-backend
sudo systemctl start ml-backend
```

### 5. Reverse Proxy (Nginx)

```nginx
server {
    listen 80;
    server_name ml.yourdomain.com;

    location / {
        proxy_pass http://127.0.0.1:8001;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

---

## Monitoring & Maintenance

### View Logs
```bash
# Real-time logs
tail -f logs/ml_backend.log

# Predictions log
tail -f logs/predictions.jsonl

# Outcomes log
tail -f logs/outcomes.jsonl
```

### Check Status
```bash
curl http://localhost:8001/status
```

### Model Performance
```bash
curl http://localhost:8001/ml/training/status
```

### Disk Space
Models and logs can grow. Set up log rotation:
```bash
# Linux logrotate config
/path/to/ml_backend/logs/*.log {
    daily
    rotate 7
    compress
    missingok
    notifempty
}
```

---

## Troubleshooting

### Issue: "Module not found"
**Solution:**
```bash
# Activate venv first
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac

# Reinstall dependencies
pip install -r requirements.txt
```

### Issue: "Port already in use"
**Solution:**
```bash
# Windows - find process
netstat -ano | findstr :8001
taskkill /PID <PID> /F

# Linux - find process
lsof -i :8001
kill -9 <PID>

# Or change port in .env
PORT=8002
```

### Issue: "Models not loading"
**Solution:**
Models auto-initialize. Check:
```bash
curl http://localhost:8001/status
```

### Issue: "High memory usage"
**Solution:**
Reduce workers in `.env`:
```env
MAX_WORKERS=2
```

### Issue: "Slow predictions"
**Solution:**
1. Check feature extraction logs
2. Reduce model complexity
3. Use caching for repeated requests
4. Consider using LightGBM instead of RandomForest

---

## Performance Optimization

### 1. Model Optimization
- Use LightGBM for faster predictions
- Reduce tree depth
- Implement model quantization

### 2. Caching
Add Redis caching:
```python
from redis import Redis
cache = Redis(host='localhost', port=6379)

# Cache predictions
cache_key = f"queue:{doctor_id}"
cached = cache.get(cache_key)
if cached:
    return json.loads(cached)
```

### 3. Async Processing
For heavy operations:
```python
from fastapi import BackgroundTasks

@router.post("/ml/train")
async def train(request, background_tasks: BackgroundTasks):
    background_tasks.add_task(train_models, request.trainingData)
    return {"status": "training started"}
```

---

## Backup & Recovery

### Backup Models
```bash
# Create backup
tar -czf models_backup_$(date +%Y%m%d).tar.gz app/models/

# Restore backup
tar -xzf models_backup_20251122.tar.gz
```

### Backup Logs
```bash
# Archive logs
zip -r logs_backup_$(date +%Y%m%d).zip logs/
```

---

## Support & Resources

- **API Documentation**: http://localhost:8001/docs
- **Health Check**: http://localhost:8001/health
- **Status**: http://localhost:8001/status

For issues, check logs in `./logs/ml_backend.log`

---

## Next Steps

1. ✅ Install and run ML backend
2. ✅ Test with example scripts
3. ✅ Integrate with Express backend
4. ✅ Start logging outcomes
5. ✅ Train models with real data
6. ✅ Monitor performance
7. ✅ Deploy to production

Congratulations! Your ML backend is ready for Healthcare Queue Optimization! 🎉
