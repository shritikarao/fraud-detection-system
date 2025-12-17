"""
Kinesis producer - sends events to AWS Kinesis stream.
This replaces the direct database writes in data_generator.py for production.
"""
import json
import boto3
import os
from typing import Dict, Any
from botocore.exceptions import ClientError
from dotenv import load_dotenv

load_dotenv()

# AWS configuration
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
STREAM_NAME = os.getenv("KINESIS_STREAM_NAME", "fraud-events-stream")


class KinesisProducer:
    """Sends events to Kinesis stream"""
    
    def __init__(self):
        self.kinesis_client = boto3.client('kinesis', region_name=AWS_REGION)
        self.stream_name = STREAM_NAME
    
    def send_event(self, event_data: Dict[str, Any], partition_key: str = None):
        """
        Send a single event to Kinesis.
        
        Args:
            event_data: The event dictionary
            partition_key: Optional partition key (defaults to user_id)
        """
        if partition_key is None:
            partition_key = event_data.get("user_id", "default")
        
        try:
            response = self.kinesis_client.put_record(
                StreamName=self.stream_name,
                Data=json.dumps(event_data),
                PartitionKey=partition_key
            )
            return response
        except ClientError as e:
            print(f"❌ Error sending event to Kinesis: {e}")
            raise
    
    def send_batch(self, events: list[Dict[str, Any]]):
        """Send multiple events in a batch (more efficient)"""
        records = []
        for event in events:
            partition_key = event.get("user_id", "default")
            records.append({
                "Data": json.dumps(event),
                "PartitionKey": partition_key
            })
        
        try:
            response = self.kinesis_client.put_records(
                Records=records,
                StreamName=self.stream_name
            )
            return response
        except ClientError as e:
            print(f"❌ Error sending batch to Kinesis: {e}")
            raise


def create_stream_if_not_exists():
    """Create Kinesis stream if it doesn't exist (for local testing)"""
    kinesis = boto3.client('kinesis', region_name=AWS_REGION)
    
    try:
        kinesis.describe_stream(StreamName=STREAM_NAME)
        print(f"✅ Stream '{STREAM_NAME}' already exists")
    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceNotFoundException':
            print(f"📦 Creating stream '{STREAM_NAME}'...")
            kinesis.create_stream(
                StreamName=STREAM_NAME,
                ShardCount=1  # Start with 1 shard for simplicity
            )
            print(f"✅ Stream '{STREAM_NAME}' created")
        else:
            raise


if __name__ == "__main__":
    # Test the producer
    producer = KinesisProducer()
    
    test_event = {
        "event_type": "transaction",
        "user_id": "user_001",
        "amount": 150.0,
        "merchant": "Amazon",
        "location": "New York, NY"
    }
    
    print(f"Sending test event to {STREAM_NAME}...")
    producer.send_event(test_event)
    print("✅ Event sent successfully!")

