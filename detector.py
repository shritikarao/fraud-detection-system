"""
Anomaly detector - scores events to find suspicious ones.
Uses two layers:
1. Rule-based (fast, explainable): "amount > 3x user's normal"
2. ML-based (stronger): Isolation Forest model
"""
import json
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from database import SessionLocal
from models import Event, AnomalyScore, SeverityLevel


class AnomalyDetector:
    """
    The detector that scores events for weirdness.
    Combines simple rules with ML to catch different types of fraud.
    """
    
    def __init__(self):
        # ML model for detecting anomalies
        self.model = IsolationForest(
            contamination=0.1,  # Expect ~10% anomalies
            random_state=42,
            n_estimators=100
        )
        self.scaler = StandardScaler()
        self.is_trained = False
    
    def get_user_history(self, db: Session, user_id: str, lookback_hours: int = 24) -> List[Event]:
        """Get recent events for a user to understand their normal behavior"""
        cutoff_time = datetime.utcnow() - timedelta(hours=lookback_hours)
        return db.query(Event).filter(
            and_(
                Event.user_id == user_id,
                Event.timestamp >= cutoff_time
            )
        ).all()
    
    def compute_user_stats(self, events: List[Event]) -> Dict[str, float]:
        """Calculate normal behavior stats for a user"""
        if not events:
            return {"avg_amount": 50.0, "max_amount": 100.0, "count": 0}
        
        amounts = [e.amount for e in events if e.amount is not None]
        if not amounts:
            return {"avg_amount": 50.0, "max_amount": 100.0, "count": len(events)}
        
        return {
            "avg_amount": np.mean(amounts),
            "max_amount": np.max(amounts),
            "std_amount": np.std(amounts) if len(amounts) > 1 else 0.0,
            "count": len(events)
        }
    
    def rule_based_score(self, event: Event, user_stats: Dict[str, float]) -> tuple[float, List[str]]:
        """
        Rule-based scoring - fast and explainable.
        Returns: (score 0.0-1.0, list of reasons)
        """
        score = 0.0
        reasons = []
        
        # Rule 1: Amount spike
        if event.amount and user_stats.get("avg_amount"):
            if event.amount > user_stats["avg_amount"] * 3:
                amount_ratio = event.amount / user_stats["avg_amount"]
                rule_score = min(0.8, (amount_ratio - 3) / 10)  # Cap at 0.8
                score = max(score, rule_score)
                reasons.append(f"amount_spike_{amount_ratio:.1f}x")
        
        # Rule 2: Impossible location (simplified - just check if location is unusual)
        if event.location:
            # In a real system, you'd check if user was in a different location recently
            # For now, we'll check if the raw_data mentions "location_impossible"
            if event.raw_data and "location_impossible" in event.raw_data:
                score = max(score, 0.7)
                reasons.append("location_impossible")
        
        # Rule 3: Velocity spike (many transactions in short time)
        # This is checked at the batch level, not per event
        if event.raw_data and "velocity_spike" in event.raw_data:
            score = max(score, 0.6)
            reasons.append("velocity_spike")
        
        return min(score, 1.0), reasons
    
    def ml_based_score(self, event: Event, user_stats: Dict[str, float]) -> float:
        """
        ML-based scoring using Isolation Forest.
        Returns: score 0.0-1.0 (higher = more anomalous)
        """
        if not self.is_trained:
            # For now, return a simple heuristic
            # In production, you'd train on historical data
            if event.amount and user_stats.get("avg_amount"):
                if event.amount > user_stats["avg_amount"] * 5:
                    return 0.9
            return 0.3
        
        # Extract features for the model
        features = np.array([[
            event.amount or 0.0,
            user_stats.get("avg_amount", 50.0),
            user_stats.get("count", 0),
            len(event.location) if event.location else 0,
        ]])
        
        # Predict anomaly score
        # IsolationForest returns -1 (anomaly) or 1 (normal)
        # We convert to 0.0-1.0 scale
        prediction = self.model.predict(features)[0]
        anomaly_score = self.model.score_samples(features)[0]
        
        # Convert to 0-1 scale (higher = more anomalous)
        # IsolationForest scores are negative for anomalies
        normalized_score = 1.0 / (1.0 + np.exp(anomaly_score))  # Sigmoid transform
        
        return float(normalized_score)
    
    def combine_scores(self, rule_score: float, ml_score: float) -> float:
        """Combine rule-based and ML scores into final score"""
        # Weighted average: rules are explainable, ML catches complex patterns
        return (rule_score * 0.4) + (ml_score * 0.6)
    
    def determine_severity(self, score: float) -> SeverityLevel:
        """Convert numeric score to severity level"""
        if score >= 0.7:
            return SeverityLevel.HIGH
        elif score >= 0.4:
            return SeverityLevel.MEDIUM
        else:
            return SeverityLevel.LOW
    
    def score_event(self, db: Session, event: Event) -> AnomalyScore:
        """
        Score a single event and save the result.
        This is the main function that gets called for each event.
        """
        # Get user's recent history to understand normal behavior
        user_history = self.get_user_history(db, event.user_id)
        user_stats = self.compute_user_stats(user_history)
        
        # Compute scores
        rule_score, reasons = self.rule_based_score(event, user_stats)
        ml_score = self.ml_based_score(event, user_stats)
        
        # Combine scores
        final_score = self.combine_scores(rule_score, ml_score)
        
        # Determine severity
        severity = self.determine_severity(final_score)
        
        # Save anomaly score (convert numpy types to Python native types)
        anomaly = AnomalyScore(
            event_id=event.id,
            score=float(final_score),
            severity=severity,
            reasons=json.dumps(reasons),
            model_score=float(ml_score) if ml_score is not None else None,
            rule_score=float(rule_score) if rule_score is not None else None
        )
        
        db.add(anomaly)
        db.commit()
        db.refresh(anomaly)
        
        return anomaly
    
    def process_unscored_events(self, db: Session, limit: int = 100):
        """
        Process events that haven't been scored yet.
        In production, this would read from Kinesis stream.
        """
        # Find events without anomaly scores
        scored_event_ids = db.query(AnomalyScore.event_id).subquery()
        unscored_events = db.query(Event).filter(
            ~Event.id.in_(scored_event_ids)
        ).limit(limit).all()
        
        print(f"📊 Processing {len(unscored_events)} unscored events...")
        
        for event in unscored_events:
            anomaly = self.score_event(db, event)
            
            if anomaly.severity == SeverityLevel.HIGH:
                print(f"🚨 HIGH anomaly detected! Event {event.id}, Score: {anomaly.score:.2f}, Reasons: {anomaly.reasons}")
            elif anomaly.severity == SeverityLevel.MEDIUM:
                print(f"⚠️  MEDIUM anomaly: Event {event.id}, Score: {anomaly.score:.2f}")
            else:
                print(f"✅ Normal: Event {event.id}, Score: {anomaly.score:.2f}")
        
        return len(unscored_events)


def run_detector_loop(interval_seconds: int = 5):
    """
    Continuously process new events.
    In production, this would be a long-running service reading from Kinesis.
    """
    import time
    
    detector = AnomalyDetector()
    db = SessionLocal()
    
    print("🔍 Anomaly detector started. Processing events...")
    print("   (Press Ctrl+C to stop)\n")
    
    try:
        while True:
            processed = detector.process_unscored_events(db, limit=50)
            if processed == 0:
                print("⏳ No new events to process. Waiting...")
            time.sleep(interval_seconds)
    except KeyboardInterrupt:
        print("\n👋 Detector stopped.")
    finally:
        db.close()


if __name__ == "__main__":
    
    # For testing: process all unscored events once
    detector = AnomalyDetector()
    db = SessionLocal()
    
    print("🔍 Running anomaly detector on unscored events...\n")
    detector.process_unscored_events(db, limit=1000)
    
    db.close()
    print("\n✅ Done!")

