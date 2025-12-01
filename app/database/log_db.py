"""
Optional database handler for storing prediction logs
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
import json
from pathlib import Path

try:
    from pymongo import MongoClient
    from pymongo.collection import Collection
    MONGO_AVAILABLE = True
except ImportError:
    MONGO_AVAILABLE = False

from app.config import get_settings
from app.utils.logger import get_logger

settings = get_settings()
logger = get_logger()


class LogDatabase:
    """Database handler for ML logs"""
    
    def __init__(self):
        """Initialize database connection"""
        self.client = None
        self.db = None
        self.use_db = settings.USE_DATABASE and MONGO_AVAILABLE
        
        if self.use_db:
            try:
                self._connect()
            except Exception as e:
                logger.warning(f"Failed to connect to MongoDB: {str(e)}. Using file-based logging.")
                self.use_db = False
    
    def _connect(self):
        """Connect to MongoDB"""
        if not MONGO_AVAILABLE:
            raise ImportError("pymongo not installed")
        
        self.client = MongoClient(settings.MONGODB_URI)
        self.db = self.client[settings.DATABASE_NAME]
        logger.info(f"Connected to MongoDB: {settings.DATABASE_NAME}")
    
    def log_prediction(self, prediction_data: Dict[str, Any]) -> bool:
        """
        Log prediction to database
        
        Args:
            prediction_data: Prediction data to log
            
        Returns:
            Success status
        """
        if not self.use_db:
            return self._log_to_file("predictions", prediction_data)
        
        try:
            collection: Collection = self.db.predictions
            prediction_data['timestamp'] = datetime.now()
            collection.insert_one(prediction_data)
            return True
        except Exception as e:
            logger.error(f"Error logging prediction to DB: {str(e)}")
            return False
    
    def log_outcome(self, outcome_data: Dict[str, Any]) -> bool:
        """
        Log actual outcome to database
        
        Args:
            outcome_data: Outcome data to log
            
        Returns:
            Success status
        """
        if not self.use_db:
            return self._log_to_file("outcomes", outcome_data)
        
        try:
            collection: Collection = self.db.outcomes
            outcome_data['timestamp'] = datetime.now()
            collection.insert_one(outcome_data)
            return True
        except Exception as e:
            logger.error(f"Error logging outcome to DB: {str(e)}")
            return False
    
    def get_training_data(self, limit: int = 1000, 
                         start_date: Optional[datetime] = None) -> List[Dict[str, Any]]:
        """
        Retrieve training data from database
        
        Args:
            limit: Maximum number of records
            start_date: Filter by date
            
        Returns:
            List of training data points
        """
        if not self.use_db:
            return self._load_from_file("outcomes", limit)
        
        try:
            collection: Collection = self.db.outcomes
            
            query = {}
            if start_date:
                query['timestamp'] = {'$gte': start_date}
            
            cursor = collection.find(query).limit(limit).sort('timestamp', -1)
            return list(cursor)
            
        except Exception as e:
            logger.error(f"Error retrieving training data: {str(e)}")
            return []
    
    def get_prediction_metrics(self, days: int = 7) -> Dict[str, Any]:
        """
        Get prediction metrics from database
        
        Args:
            days: Number of days to look back
            
        Returns:
            Metrics dictionary
        """
        if not self.use_db:
            return {}
        
        try:
            from datetime import timedelta
            
            collection: Collection = self.db.predictions
            start_date = datetime.now() - timedelta(days=days)
            
            total_predictions = collection.count_documents({'timestamp': {'$gte': start_date}})
            
            # Aggregate by type
            pipeline = [
                {'$match': {'timestamp': {'$gte': start_date}}},
                {'$group': {
                    '_id': '$type',
                    'count': {'$sum': 1},
                    'avg_duration_ms': {'$avg': '$duration_ms'}
                }}
            ]
            
            type_stats = list(collection.aggregate(pipeline))
            
            return {
                'total_predictions': total_predictions,
                'by_type': type_stats,
                'period_days': days
            }
            
        except Exception as e:
            logger.error(f"Error getting prediction metrics: {str(e)}")
            return {}
    
    def _log_to_file(self, log_type: str, data: Dict[str, Any]) -> bool:
        """
        Fallback: Log to file when database unavailable
        
        Args:
            log_type: Type of log (predictions, outcomes)
            data: Data to log
            
        Returns:
            Success status
        """
        try:
            log_file = Path(f"./logs/{log_type}.jsonl")
            log_file.parent.mkdir(parents=True, exist_ok=True)
            
            # Add timestamp if not present
            if 'timestamp' not in data:
                data['timestamp'] = datetime.now().isoformat()
            
            # Convert datetime objects to ISO format
            for key, value in data.items():
                if isinstance(value, datetime):
                    data[key] = value.isoformat()
            
            with open(log_file, "a") as f:
                f.write(json.dumps(data) + "\n")
            
            return True
            
        except Exception as e:
            logger.error(f"Error logging to file: {str(e)}")
            return False
    
    def _load_from_file(self, log_type: str, limit: int = 1000) -> List[Dict[str, Any]]:
        """
        Load data from file when database unavailable
        
        Args:
            log_type: Type of log
            limit: Maximum records to load
            
        Returns:
            List of log entries
        """
        try:
            log_file = Path(f"./logs/{log_type}.jsonl")
            
            if not log_file.exists():
                return []
            
            data = []
            with open(log_file, "r") as f:
                for line in f:
                    if len(data) >= limit:
                        break
                    try:
                        data.append(json.loads(line.strip()))
                    except json.JSONDecodeError:
                        continue
            
            return data
            
        except Exception as e:
            logger.error(f"Error loading from file: {str(e)}")
            return []
    
    def close(self):
        """Close database connection"""
        if self.client:
            self.client.close()
            logger.info("Closed MongoDB connection")


# Global database instance
_db_instance = None


def get_log_database() -> LogDatabase:
    """Get global database instance"""
    global _db_instance
    if _db_instance is None:
        _db_instance = LogDatabase()
    return _db_instance
