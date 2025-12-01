# ML Backend - Installation & Integration Checklist

## ✅ Phase 1: Installation

### Prerequisites
- [ ] Python 3.9+ installed
- [ ] pip installed and updated
- [ ] 2GB+ RAM available
- [ ] Internet connection for package installation

### Setup Steps
- [ ] Navigate to `ml_backend` directory
- [ ] Create virtual environment: `python -m venv venv`
- [ ] Activate virtual environment
  - Windows: `venv\Scripts\activate`
  - Linux/Mac: `source venv/bin/activate`
- [ ] Install dependencies: `pip install -r requirements.txt`
- [ ] Copy `.env.example` to `.env`
- [ ] Configure `.env` file (at minimum set `EXPRESS_BACKEND_URL`)
- [ ] Create `logs` directory (auto-created on first run)
- [ ] Run server: `python main.py`

### Verification
- [ ] Server starts without errors
- [ ] Health check works: `http://localhost:8001/health`
- [ ] API docs accessible: `http://localhost:8001/docs`
- [ ] Status endpoint shows models initialized: `http://localhost:8001/status`

---

## ✅ Phase 2: Testing

### Basic Tests
- [ ] Run health check
- [ ] Access Swagger UI at `/docs`
- [ ] Test with example script: `python example_integration.py`
- [ ] Verify logs are being created in `logs/` directory

### API Endpoint Tests
- [ ] Test `/ml/predict-queue` with sample data
- [ ] Test `/ml/predict-duration` with sample data
- [ ] Test `/ml/doctor-delay` with sample data
- [ ] Test `/ml/log-outcomes` with sample data
- [ ] Verify responses match expected format

### Model Tests
- [ ] Verify models load successfully
- [ ] Check model predictions return reasonable values
- [ ] Test with edge cases (empty appointments, etc.)

---

## ✅ Phase 3: Express Backend Integration

### Setup in Express
- [ ] Install axios in Express project: `npm install axios`
- [ ] Create `src/services/mlService.js` (see INTEGRATION_GUIDE.js)
- [ ] Add `ML_BACKEND_URL` to Express `.env` file
- [ ] Import mlService in relevant controllers

### Integration Points

#### 1. Appointment Booking
- [ ] Call `/ml/predict-duration` when booking new appointment
- [ ] Store predicted duration in appointment document
- [ ] Call `/ml/predict-queue` after booking
- [ ] Update appointment with predicted start/end times

#### 2. Queue Optimization
- [ ] Create endpoint to trigger queue optimization
- [ ] Call ML backend with doctor's appointments
- [ ] Update appointments with new predicted times
- [ ] Notify patients of updated times (optional)

#### 3. Appointment Completion
- [ ] Call `/ml/log-outcomes` after appointment completes
- [ ] Log actual start time, end time, duration
- [ ] Log no-shows and cancellations
- [ ] Build dataset for model retraining

#### 4. Doctor Dashboard
- [ ] Show predicted delay on doctor dashboard
- [ ] Display optimized queue order
- [ ] Show estimated wait times for patients

### Test Integration
- [ ] Book test appointment through Express
- [ ] Verify ML backend is called
- [ ] Check predicted times are saved
- [ ] Complete appointment and verify outcome logging
- [ ] Check logs in ML backend

---

## ✅ Phase 4: Configuration & Tuning

### Environment Configuration
- [ ] Set correct `EXPRESS_BACKEND_URL`
- [ ] Configure `PORT` (default: 8001)
- [ ] Set `LOGGING_LEVEL` (INFO for production)
- [ ] Configure CORS origins if needed

### Priority Weight Tuning
- [ ] Test with default weights
- [ ] Adjust `ALPHA_CONFIRMED` if needed (importance of confirmation)
- [ ] Adjust `BETA_WAIT_TIME` if needed (importance of wait time)
- [ ] Adjust `GAMMA_DURATION_WEIGHT` if needed (importance of duration)
- [ ] Adjust `DELTA_DELAY_FACTOR` if needed (importance of doctor delay)
- [ ] Test with adjusted weights
- [ ] Document final weight values

### Performance Tuning
- [ ] Monitor response times
- [ ] Adjust `MAX_WORKERS` based on CPU cores
- [ ] Enable caching if needed
- [ ] Optimize feature extraction if slow

---

## ✅ Phase 5: Data Collection & Training

### Initial Period (Week 1-2)
- [ ] Run system with default models
- [ ] Log all appointment outcomes
- [ ] Collect at least 100 data points
- [ ] Monitor prediction accuracy

### First Training (After 100+ samples)
- [ ] Export outcomes data
- [ ] Format as training data
- [ ] Call `/ml/train` endpoint
- [ ] Verify training completes successfully
- [ ] Check model metrics (MAE, RMSE, R²)
- [ ] Backup old models before replacing

### Continuous Improvement
- [ ] Set up weekly/monthly retraining schedule
- [ ] Monitor model performance over time
- [ ] Retrain when performance degrades
- [ ] Compare before/after metrics

---

## ✅ Phase 6: Monitoring & Maintenance

### Daily Monitoring
- [ ] Check server is running: `curl http://localhost:8001/health`
- [ ] Review error logs for issues
- [ ] Monitor response times
- [ ] Check disk space for logs

### Weekly Tasks
- [ ] Review prediction logs
- [ ] Analyze model performance
- [ ] Check for anomalies
- [ ] Archive old logs

### Monthly Tasks
- [ ] Retrain models with new data
- [ ] Update configuration if needed
- [ ] Review and optimize weights
- [ ] Performance analysis report

---

## ✅ Phase 7: Production Deployment

### Pre-Deployment
- [ ] Test thoroughly in development
- [ ] Backup current models
- [ ] Document configuration
- [ ] Prepare rollback plan

### Security
- [ ] Add API key authentication (if needed)
- [ ] Configure CORS properly
- [ ] Set up HTTPS (with reverse proxy)
- [ ] Review and secure environment variables
- [ ] Implement rate limiting (if needed)

### Deployment
- [ ] Set up production server/VM
- [ ] Install Python and dependencies
- [ ] Copy application files
- [ ] Configure production `.env`
- [ ] Set up process manager (systemd, nssm, PM2)
- [ ] Configure reverse proxy (Nginx/Apache)
- [ ] Set up log rotation
- [ ] Configure firewall rules

### Post-Deployment
- [ ] Verify health check
- [ ] Test all endpoints
- [ ] Monitor logs for errors
- [ ] Test integration with Express
- [ ] Set up monitoring/alerting
- [ ] Document deployment process

---

## ✅ Phase 8: Documentation & Training

### Documentation
- [ ] Document API endpoints for team
- [ ] Document configuration options
- [ ] Document integration process
- [ ] Document troubleshooting steps
- [ ] Document deployment process

### Team Training
- [ ] Train backend developers on ML API
- [ ] Train DevOps on deployment
- [ ] Train support team on monitoring
- [ ] Document common issues and solutions

---

## 🎯 Success Criteria

### Functional Requirements
- [x] ML backend runs without errors
- [x] All API endpoints work correctly
- [x] Models make reasonable predictions
- [x] Integration with Express works
- [x] Outcomes are logged successfully
- [x] Models can be retrained

### Performance Requirements
- [ ] Response time < 200ms for predictions
- [ ] Can handle 50+ requests/second
- [ ] Memory usage < 500MB
- [ ] CPU usage < 50% under normal load

### Quality Requirements
- [ ] Code is well-documented
- [ ] Error handling is comprehensive
- [ ] Logging is informative
- [ ] Tests pass successfully
- [ ] Documentation is complete

---

## 📊 Key Metrics to Track

### Prediction Metrics
- [ ] Queue optimization accuracy
- [ ] Duration prediction error (MAE)
- [ ] Delay prediction accuracy
- [ ] Model confidence scores

### System Metrics
- [ ] Response time (avg, p95, p99)
- [ ] Request rate
- [ ] Error rate
- [ ] Uptime percentage

### Business Metrics
- [ ] Patient wait time reduction
- [ ] Schedule optimization improvement
- [ ] No-show prediction accuracy
- [ ] Doctor satisfaction scores

---

## 🚨 Troubleshooting Checklist

If something goes wrong:
- [ ] Check server logs: `logs/ml_backend.log`
- [ ] Verify virtual environment is activated
- [ ] Check all dependencies are installed
- [ ] Verify `.env` configuration
- [ ] Test health endpoint
- [ ] Check Express backend can reach ML backend
- [ ] Verify network/firewall settings
- [ ] Review error messages carefully
- [ ] Check disk space
- [ ] Restart server

---

## 📝 Notes & Customization

### Custom Weights Configuration
Record your final weight settings:
- ALPHA_CONFIRMED: ______
- BETA_WAIT_TIME: ______
- GAMMA_DURATION_WEIGHT: ______
- DELTA_DELAY_FACTOR: ______

### Custom Features
Document any custom features added:
- _________________________________
- _________________________________
- _________________________________

### Known Issues
Document any known issues or limitations:
- _________________________________
- _________________________________
- _________________________________

---

## ✅ Final Checklist

- [ ] ML Backend is running in production
- [ ] Express Backend integration is complete
- [ ] Models are trained with real data
- [ ] Monitoring is in place
- [ ] Documentation is complete
- [ ] Team is trained
- [ ] Backup procedures are established
- [ ] Performance meets requirements

---

## 🎉 Completion

Date Completed: _______________
Completed By: _______________
Production URL: _______________

**Congratulations! Your ML Backend is fully deployed and operational!**
