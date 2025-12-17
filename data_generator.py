"""
Fake data generator - creates realistic transaction events.
Most are normal, but occasionally injects suspicious ones for testing.

Can run in two modes:
1. Local mode: Saves directly to database (for testing)
2. Kinesis mode: Sends to AWS Kinesis stream (for production)
"""
import random
import time
import json
import os
import argparse
from datetime import datetime, timedelta
from typing import Dict, Any
from sqlalchemy.orm import Session
from database import SessionLocal
from models import Event
from dotenv import load_dotenv

load_dotenv()

# Simulate a pool of users with their "normal" behavior
USERS = {
    "user_001": {"avg_amount": 50.0, "normal_location": "New York, NY"},
    "user_002": {"avg_amount": 25.0, "normal_location": "San Francisco, CA"},
    "user_003": {"avg_amount": 100.0, "normal_location": "Chicago, IL"},
    "user_004": {"avg_amount": 75.0, "normal_location": "Miami, FL"},
    "user_005": {"avg_amount": 30.0, "normal_location": "Seattle, WA"},
}

MERCHANTS = [
    "Amazon", "Target", "Starbucks", "Walmart", "Best Buy",
    "Home Depot", "CVS", "McDonald's", "Shell", "Exxon"
]


def generate_normal_event(user_id: str, user_profile: Dict[str, Any]) -> Dict[str, Any]:
    """
    Generate a normal-looking transaction.
    Uses the user's typical amount (with some randomness) and normal location.
    """
    # Amount is usually within 2x of their average
    amount = random.uniform(
        user_profile["avg_amount"] * 0.5,
        user_profile["avg_amount"] * 2.0
    )
    
    return {
        "event_type": "transaction",
        "user_id": user_id,
        "amount": round(amount, 2),
        "merchant": random.choice(MERCHANTS),
        "location": user_profile["normal_location"],
        "raw_data": json.dumps({
            "payment_method": random.choice(["credit_card", "debit_card", "paypal"]),
            "device": random.choice(["mobile", "desktop", "tablet"])
        })
    }


def generate_suspicious_event(user_id: str, user_profile: Dict[str, Any], anomaly_type: str) -> Dict[str, Any]:
    """
    Generate a suspicious transaction based on the anomaly type.
    These are the "weird" ones we want our detector to catch.
    """
    if anomaly_type == "amount_spike":
        # Huge amount - way more than normal
        amount = user_profile["avg_amount"] * random.uniform(10, 50)
        return {
            "event_type": "transaction",
            "user_id": user_id,
            "amount": round(amount, 2),
            "merchant": random.choice(MERCHANTS),
            "location": user_profile["normal_location"],
            "raw_data": json.dumps({"anomaly": "amount_spike"})
        }
    
    elif anomaly_type == "location_impossible":
        # Transaction from a location that's impossible (user was just in NY, now in Tokyo)
        return {
            "event_type": "transaction",
            "user_id": user_id,
            "amount": round(user_profile["avg_amount"] * random.uniform(0.5, 2.0), 2),
            "merchant": random.choice(MERCHANTS),
            "location": "Tokyo, Japan",  # Impossible if user is normally in US
            "raw_data": json.dumps({"anomaly": "location_impossible"})
        }
    
    elif anomaly_type == "velocity_spike":
        # Normal amount, but this will be one of many in a short time
        # (we'll generate multiple events quickly)
        return {
            "event_type": "transaction",
            "user_id": user_id,
            "amount": round(user_profile["avg_amount"] * random.uniform(0.5, 1.5), 2),
            "merchant": random.choice(MERCHANTS),
            "location": user_profile["normal_location"],
            "raw_data": json.dumps({"anomaly": "velocity_spike"})
        }
    
    else:
        # Unknown anomaly type, just make it weird
        return generate_normal_event(user_id, user_profile)


def save_event(db: Session, event_data: Dict[str, Any]) -> Event:
    """Save an event to the database"""
    event = Event(**event_data)
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def generate_events(
    num_events: int = 100,
    anomaly_rate: float = 0.1,  # 10% of events are suspicious
    interval_seconds: float = 1.0,
    use_kinesis: bool = False
):
    """
    Generate a stream of events.
    
    Args:
        num_events: How many events to generate
        anomaly_rate: What fraction should be suspicious (0.0 to 1.0)
        interval_seconds: Time between events (for realistic streaming)
        use_kinesis: If True, send to Kinesis; if False, save to database
    """
    if use_kinesis:
        from kinesis_producer import KinesisProducer
        producer = KinesisProducer()
        db = None
    else:
        db = SessionLocal()
        producer = None
    
    anomaly_types = ["amount_spike", "location_impossible", "velocity_spike"]
    num_anomalies = int(num_events * anomaly_rate)
    
    mode = "Kinesis" if use_kinesis else "Database"
    print(f"🚀 Generating {num_events} events ({num_anomalies} suspicious) → {mode}...")
    
    try:
        for i in range(num_events):
            user_id = random.choice(list(USERS.keys()))
            user_profile = USERS[user_id]
            
            # Decide if this should be suspicious
            is_anomaly = i < num_anomalies or random.random() < anomaly_rate
            
            if is_anomaly:
                anomaly_type = random.choice(anomaly_types)
                event_data = generate_suspicious_event(user_id, user_profile, anomaly_type)
                print(f"⚠️  [Event {i+1}] Suspicious: {anomaly_type} - User {user_id}, Amount ${event_data['amount']}")
            else:
                event_data = generate_normal_event(user_id, user_profile)
                print(f"✅ [Event {i+1}] Normal - User {user_id}, Amount ${event_data['amount']}")
            
            # Send to Kinesis or save to database
            if use_kinesis:
                producer.send_event(event_data)
            else:
                save_event(db, event_data)
            
            # For velocity spike, generate multiple events quickly
            if is_anomaly and anomaly_type == "velocity_spike":
                for j in range(5):  # 5 rapid transactions
                    rapid_event = generate_suspicious_event(user_id, user_profile, "velocity_spike")
                    if use_kinesis:
                        producer.send_event(rapid_event)
                    else:
                        save_event(db, rapid_event)
                    print(f"  ⚡ Rapid transaction {j+1}/5 - Amount ${rapid_event['amount']}")
            
            time.sleep(interval_seconds)
        
        print(f"\n✅ Generated {num_events} events successfully!")
        if use_kinesis:
            print(f"   Events sent to Kinesis stream.")
        else:
            print(f"   Events saved to database. Check the API to see them.")
        
    except Exception as e:
        print(f"❌ Error generating events: {e}")
        if db:
            db.rollback()
    finally:
        if db:
            db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate fake transaction events")
    parser.add_argument("--num-events", type=int, default=50, help="Number of events to generate")
    parser.add_argument("--anomaly-rate", type=float, default=0.1, help="Fraction of events that are suspicious (0.0-1.0)")
    parser.add_argument("--interval", type=float, default=0.5, help="Seconds between events")
    parser.add_argument("--kinesis", action="store_true", help="Send to Kinesis instead of database")
    
    args = parser.parse_args()
    
    generate_events(
        num_events=args.num_events,
        anomaly_rate=args.anomaly_rate,
        interval_seconds=args.interval,
        use_kinesis=args.kinesis
    )

