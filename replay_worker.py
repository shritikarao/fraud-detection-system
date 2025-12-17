"""
Replay worker - processes replay jobs from SQS.
When you want to re-score historical events, this worker picks up the job and does it.
"""
import json
import boto3
import os
from datetime import datetime
from typing import Dict, Any
from botocore.exceptions import ClientError
from dotenv import load_dotenv
from sqlalchemy import and_

from database import SessionLocal
from models import Event
from detector import AnomalyDetector

load_dotenv()

AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
SQS_QUEUE_URL = os.getenv("SQS_QUEUE_URL")


class ReplayWorker:
    """
    Worker that processes replay jobs from SQS.
    A replay job says "re-score all events between time X and time Y".
    """
    
    def __init__(self):
        self.sqs_client = boto3.client('sqs', region_name=AWS_REGION)
        self.queue_url = SQS_QUEUE_URL
        self.detector = AnomalyDetector()
    
    def process_replay_job(self, job_data: Dict[str, Any], db):
        """
        Process a single replay job:
        1. Find all events in the time window
        2. Delete their old anomaly scores
        3. Re-score them with current detector logic
        """
        start_time = datetime.fromisoformat(job_data['start_time'])
        end_time = datetime.fromisoformat(job_data['end_time'])
        
        print(f"🔄 Processing replay: {start_time} to {end_time}")
        
        # Find events in the time window
        events = db.query(Event).filter(
            and_(
                Event.timestamp >= start_time,
                Event.timestamp <= end_time
            )
        ).all()
        
        print(f"   Found {len(events)} events to re-score")
        
        # Delete old anomaly scores for these events
        from models import AnomalyScore
        event_ids = [e.id for e in events]
        deleted = db.query(AnomalyScore).filter(
            AnomalyScore.event_id.in_(event_ids)
        ).delete(synchronize_session=False)
        db.commit()
        
        print(f"   Deleted {deleted} old anomaly scores")
        
        # Re-score all events
        high_count = 0
        for event in events:
            anomaly = self.detector.score_event(db, event)
            if anomaly.severity.value == "HIGH":
                high_count += 1
        
        print(f"✅ Replay complete. {high_count} high-severity anomalies found.")
        
        return {
            "events_processed": len(events),
            "high_severity_count": high_count
        }
    
    def run(self, poll_interval: int = 5):
        """
        Main loop: continuously poll SQS for replay jobs and process them.
        """
        if not self.queue_url:
            print("❌ SQS_QUEUE_URL not configured. Replay worker cannot start.")
            return
        
        print(f"🚀 Replay worker started. Polling '{self.queue_url}'...")
        print("   (Press Ctrl+C to stop)\n")
        
        db = SessionLocal()
        
        try:
            while True:
                try:
                    # Receive messages from SQS
                    response = self.sqs_client.receive_message(
                        QueueUrl=self.queue_url,
                        MaxNumberOfMessages=1,  # Process one at a time
                        WaitTimeSeconds=20  # Long polling
                    )
                    
                    messages = response.get('Messages', [])
                    
                    if messages:
                        for message in messages:
                            try:
                                # Parse the job
                                job_data = json.loads(message['Body'])
                                
                                # Process the replay
                                result = self.process_replay_job(job_data, db)
                                
                                # Delete the message from queue (job complete)
                                self.sqs_client.delete_message(
                                    QueueUrl=self.queue_url,
                                    ReceiptHandle=message['ReceiptHandle']
                                )
                                
                                print(f"✅ Replay job completed: {result}")
                                
                            except Exception as e:
                                print(f"❌ Error processing replay job: {e}")
                                # Don't delete the message - let it retry
                    
                    time.sleep(poll_interval)
                    
                except ClientError as e:
                    print(f"❌ SQS error: {e}")
                    time.sleep(5)
                    
        except KeyboardInterrupt:
            print("\n👋 Replay worker stopped.")
        finally:
            db.close()


if __name__ == "__main__":
    import time
    worker = ReplayWorker()
    worker.run()

