"""
Sample integration script demonstrating how to use the ML backend from Express/Node.js

This file shows example API calls that your Express backend would make.
"""
import requests
from datetime import datetime, timedelta
import json


# Configuration
ML_BACKEND_URL = "http://localhost:8001"


def predict_queue_example():
    """
    Example: Optimize appointment queue
    """
    print("\n" + "="*50)
    print("EXAMPLE 1: Queue Optimization")
    print("="*50)
    
    # Prepare appointment data
    current_time = datetime.now()
    
    appointments = [
        {
            "appointmentId": "apt_001",
            "scheduledTime": (current_time + timedelta(hours=1)).isoformat(),
            "predictedDuration": 30,
            "confirmed": True,
            "patientType": "follow-up",
            "createdAt": (current_time - timedelta(days=2)).isoformat(),
            "patientAge": 45,
            "previousDurations": [28, 32, 30],
            "previousNoShows": 0
        },
        {
            "appointmentId": "apt_002",
            "scheduledTime": (current_time + timedelta(hours=1, minutes=30)).isoformat(),
            "predictedDuration": 45,
            "confirmed": False,
            "patientType": "new",
            "createdAt": (current_time - timedelta(days=1)).isoformat(),
            "patientAge": 32,
            "previousNoShows": 1
        },
        {
            "appointmentId": "apt_003",
            "scheduledTime": (current_time + timedelta(hours=2)).isoformat(),
            "confirmed": True,
            "patientType": "emergency",
            "createdAt": current_time.isoformat(),
            "patientAge": 60
        }
    ]
    
    payload = {
        "doctorId": "doc_123",
        "currentTime": current_time.isoformat(),
        "doctorHistoricalDelays": [5, 8, 10, 7, 12],
        "appointments": appointments
    }
    
    try:
        response = requests.post(
            f"{ML_BACKEND_URL}/ml/predict-queue",
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"\n✅ Queue optimized successfully!")
            print(f"Doctor Delay Estimate: {result['doctorDelayEstimate']} minutes")
            print(f"Total Queue Duration: {result['totalQueueDuration']} minutes")
            print(f"\nOptimized Queue Order:")
            
            for i, apt in enumerate(result['updatedQueue'], 1):
                print(f"\n{i}. Appointment: {apt['appointmentId']}")
                print(f"   Priority Score: {apt['priorityScore']:.2f}")
                print(f"   Predicted Start: {apt['predictedStart']}")
                print(f"   Estimated Wait: {apt['estimatedWaitTime']} minutes")
                print(f"   Confidence: {apt['confidence']:.2%}")
            
            return result
        else:
            print(f"❌ Error: {response.status_code}")
            print(response.text)
            
    except Exception as e:
        print(f"❌ Exception: {str(e)}")


def predict_duration_example():
    """
    Example: Predict appointment duration
    """
    print("\n" + "="*50)
    print("EXAMPLE 2: Duration Prediction")
    print("="*50)
    
    payload = {
        "patientType": "new",
        "patientAge": 35,
        "timeOfDay": 14,
        "dayOfWeek": 2,
        "previousDurations": [30, 35, 32, 28]
    }
    
    try:
        response = requests.post(
            f"{ML_BACKEND_URL}/ml/predict-duration",
            json=payload
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"\n✅ Duration predicted successfully!")
            print(f"Predicted Duration: {result['predictedDuration']} minutes")
            print(f"Confidence: {result['confidence']:.2%}")
            print(f"Range: {result['minDuration']}-{result['maxDuration']} minutes")
            return result
        else:
            print(f"❌ Error: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Exception: {str(e)}")


def predict_doctor_delay_example():
    """
    Example: Predict doctor delay
    """
    print("\n" + "="*50)
    print("EXAMPLE 3: Doctor Delay Prediction")
    print("="*50)
    
    payload = {
        "doctorId": "doc_123",
        "currentTime": datetime.now().isoformat(),
        "patientsWaiting": 5,
        "historicalDelays": [5, 10, 8, 12, 7, 15],
        "scheduledAppointments": 8,
        "averageAppointmentDuration": 35
    }
    
    try:
        response = requests.post(
            f"{ML_BACKEND_URL}/ml/doctor-delay",
            json=payload
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"\n✅ Delay predicted successfully!")
            print(f"Predicted Delay: {result['predictedDelay']} minutes")
            print(f"Confidence: {result['confidence']:.2%}")
            if result.get('estimatedCatchUpTime'):
                print(f"Estimated Catch-up Time: {result['estimatedCatchUpTime']} minutes")
            return result
        else:
            print(f"❌ Error: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Exception: {str(e)}")


def log_outcomes_example():
    """
    Example: Log actual outcomes
    """
    print("\n" + "="*50)
    print("EXAMPLE 4: Log Outcomes")
    print("="*50)
    
    outcomes = [
        {
            "appointmentId": "apt_001",
            "doctorId": "doc_123",
            "scheduledTime": "2025-11-22T10:00:00",
            "actualStartTime": "2025-11-22T10:05:00",
            "actualEndTime": "2025-11-22T10:33:00",
            "wasNoShow": False,
            "wasCancelled": False,
            "actualDuration": 28,
            "predictedDuration": 30,
            "predictedPriorityScore": 85.5
        },
        {
            "appointmentId": "apt_002",
            "doctorId": "doc_123",
            "scheduledTime": "2025-11-22T10:30:00",
            "actualStartTime": "2025-11-22T10:33:00",
            "actualEndTime": "2025-11-22T11:15:00",
            "wasNoShow": False,
            "wasCancelled": False,
            "actualDuration": 42,
            "predictedDuration": 45
        }
    ]
    
    payload = {"outcomes": outcomes}
    
    try:
        response = requests.post(
            f"{ML_BACKEND_URL}/ml/log-outcomes",
            json=payload
        )
        
        if response.status_code == 201:
            result = response.json()
            print(f"\n✅ {result['message']}")
            print(f"Logged Count: {result['logged_count']}")
            return result
        else:
            print(f"❌ Error: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Exception: {str(e)}")


def check_health():
    """
    Example: Health check
    """
    print("\n" + "="*50)
    print("CHECKING ML BACKEND HEALTH")
    print("="*50)
    
    try:
        response = requests.get(f"{ML_BACKEND_URL}/health")
        
        if response.status_code == 200:
            result = response.json()
            print(f"\n✅ ML Backend is {result['status']}")
            print(f"Version: {result['version']}")
            return True
        else:
            print(f"❌ ML Backend is not healthy")
            return False
            
    except Exception as e:
        print(f"❌ Cannot reach ML Backend: {str(e)}")
        return False


def get_status():
    """
    Example: Get detailed status
    """
    print("\n" + "="*50)
    print("GETTING DETAILED STATUS")
    print("="*50)
    
    try:
        response = requests.get(f"{ML_BACKEND_URL}/status")
        
        if response.status_code == 200:
            result = response.json()
            print(f"\n✅ Status: {result['status']}")
            print(f"\nModels Available:")
            for model, available in result['models'].items():
                status = "✅" if available else "❌"
                print(f"  {status} {model}")
            
            print(f"\nConfiguration:")
            for key, value in result['config'].items():
                print(f"  {key}: {value}")
                
            return result
        else:
            print(f"❌ Error getting status")
            
    except Exception as e:
        print(f"❌ Exception: {str(e)}")


def main():
    """
    Run all examples
    """
    print("\n" + "="*60)
    print("ML BACKEND INTEGRATION EXAMPLES")
    print("="*60)
    print("\nMake sure the ML backend is running on http://localhost:8001")
    print("Start it with: python main.py")
    input("\nPress Enter to continue...")
    
    # Check health first
    if not check_health():
        print("\n⚠️  ML Backend is not running. Please start it first.")
        return
    
    # Get status
    get_status()
    
    # Run examples
    predict_queue_example()
    predict_duration_example()
    predict_doctor_delay_example()
    log_outcomes_example()
    
    print("\n" + "="*60)
    print("ALL EXAMPLES COMPLETED")
    print("="*60)


if __name__ == "__main__":
    main()
