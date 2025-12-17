"""
Kinesis worker - continuously reads events from Kinesis and processes them.
This is the main worker service that runs on ECS.
It reads events, scores them, saves to RDS, and sends alerts.
"""
import json
import time
import boto3
import os
from typing import List, Dict, Any
from botocore.exceptions import ClientError
from dotenv import load_dotenv

from database import SessionLocal
from models import Event
from detector import AnomalyDetector
from alerts import AlertManager

load_dotenv()

# AWS configuration
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
STREAM_NAME = os.getenv("KINESIS_STREAM_NAME", "fraud-events-stream")


class KinesisWorker:
    """
    Worker that reads from Kinesis, processes events, and scores them.
    This runs continuously as a service.
    """
    
    def __init__(self):
        self.kinesis_client = boto3.client('kinesis', region_name=AWS_REGION)
        self.stream_name = STREAM_NAME
        self.detector = AnomalyDetector()
        self.alert_manager = AlertManager()
        self.shard_iterator = None
    
    def get_shard_iterator(self):
        """Get an iterator to read from the Kinesis stream"""
        try:
            # Get the first shard (for simplicity)
            response = self.kinesis_client.describe_stream(StreamName=self.stream_name)
            shard_id = response['StreamDescription']['Shards'][0]['ShardId']
            
            # Get iterator starting from latest
            response = self.kinesis_client.get_shard_iterator(
                StreamName=self.stream_name,
                ShardId=shard_id,
                ShardIteratorType='LATEST'  # Start from latest, or 'TRIM_HORIZON' for all
            )
            
            return response['ShardIterator']
        except ClientError as e:
            print(f"❌ Error getting shard iterator: {e}")
            raise
    
    def process_record(self, record: Dict[str, Any], db):
        """
        Process a single Kinesis record:
        1. Parse the event
        2. Save to database
        3. Score for anomalies
        4. Send alert if high severity
        """
        try:
            # Parse the event data
            event_data = json.loads(record['Data'])
            
            # Save event to database
            event = Event(
                event_type=event_data.get("event_type"),
                user_id=event_data.get("user_id"),
                amount=event_data.get("amount"),
                merchant=event_data.get("merchant"),
                location=event_data.get("location"),
                raw_data=json.dumps(event_data)
            )
            db.add(event)
            db.commit()
            db.refresh(event)
            
            print(f"✅ Saved event {event.id} from user {event.user_id}")
            
            # Score the event
            anomaly = self.detector.score_event(db, event)
            
            # Send alert if high severity
            if anomaly.severity.value == "HIGH":
                self.alert_manager.send_alert(event, anomaly)
            
            return event, anomaly
            
        except Exception as e:
            print(f"❌ Error processing record: {e}")
            db.rollback()
            return None, None
    
    def run(self, poll_interval: int = 2):
        """
        Main loop: continuously poll Kinesis for new records and process them.
        This runs forever until interrupted.
        """
        print(f"🚀 Kinesis worker started. Reading from '{self.stream_name}'...")
        print("   (Press Ctrl+C to stop)\n")
        
        db = SessionLocal()
        shard_iterator = self.get_shard_iterator()
        
        try:
            while True:
                try:
                    # Get records from Kinesis
                    response = self.kinesis_client.get_records(
                        ShardIterator=shard_iterator,
                        Limit=100  # Max records per request
                    )
                    
                    records = response.get('Records', [])
                    
                    if records:
                        print(f"📥 Received {len(records)} records from Kinesis")
                        
                        for record in records:
                            self.process_record(record, db)
                    
                    # Update iterator for next poll
                    shard_iterator = response['NextShardIterator']
                    
                    # Wait before next poll
                    time.sleep(poll_interval)
                    
                except ClientError as e:
                    print(f"❌ Kinesis error: {e}")
                    time.sleep(5)  # Wait before retrying
                    shard_iterator = self.get_shard_iterator()  # Reset iterator
                    
        except KeyboardInterrupt:
            print("\n👋 Worker stopped.")
        finally:
            db.close()


if __name__ == "__main__":
    worker = KinesisWorker()
    worker.run()

