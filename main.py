"""
FastAPI main application - this is the API server.
It provides endpoints to query events and anomalies.
"""
from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import List, Optional
from datetime import datetime
import json

from database import get_db, init_db
from models import Event, AnomalyScore, SeverityLevel
from schemas import EventResponse, AnomalyScoreResponse, AnomalyWithEvent, EventCreate

app = FastAPI(
    title="Fraud Detection API",
    description="API for querying events and anomaly scores",
    version="1.0.0"
)


@app.on_event("startup")
async def startup_event():
    """When the server starts, create the database tables if they don't exist"""
    init_db()
    print("✅ Database tables initialized")


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "ok",
        "message": "Fraud Detection API is running",
        "endpoints": {
            "events": "/events",
            "anomalies": "/anomalies",
            "latest_anomalies": "/anomalies/latest"
        }
    }


@app.post("/events", response_model=EventResponse)
async def create_event(event: EventCreate, db: Session = Depends(get_db)):
    """
    Create a new event (for testing).
    In production, events come from Kinesis, not this endpoint.
    """
    db_event = Event(**event.dict())
    db.add(db_event)
    db.commit()
    db.refresh(db_event)
    return db_event


@app.get("/events", response_model=List[EventResponse])
async def get_events(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    user_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Get a list of events.
    Can filter by user_id if provided.
    """
    query = db.query(Event)
    
    if user_id:
        query = query.filter(Event.user_id == user_id)
    
    events = query.order_by(desc(Event.timestamp)).offset(skip).limit(limit).all()
    return events


@app.get("/events/{event_id}", response_model=EventResponse)
async def get_event(event_id: int, db: Session = Depends(get_db)):
    """Get a single event by ID"""
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return event


@app.get("/anomalies", response_model=List[AnomalyScoreResponse])
async def get_anomalies(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    severity: Optional[SeverityLevel] = None,
    min_score: Optional[float] = Query(None, ge=0.0, le=1.0),
    db: Session = Depends(get_db)
):
    """
    Get a list of anomaly scores.
    Can filter by severity (LOW/MEDIUM/HIGH) and minimum score.
    """
    query = db.query(AnomalyScore)
    
    if severity:
        query = query.filter(AnomalyScore.severity == severity)
    
    if min_score is not None:
        query = query.filter(AnomalyScore.score >= min_score)
    
    anomalies = query.order_by(desc(AnomalyScore.score)).offset(skip).limit(limit).all()
    return anomalies


@app.get("/anomalies/latest", response_model=List[AnomalyWithEvent])
async def get_latest_anomalies(
    limit: int = Query(50, ge=1, le=500),
    severity: Optional[SeverityLevel] = None,
    db: Session = Depends(get_db)
):
    """
    Get the most recent anomalies with their associated events.
    This is what the dashboard will use.
    """
    query = db.query(AnomalyScore)
    
    if severity:
        query = query.filter(AnomalyScore.severity == severity)
    
    anomalies = query.order_by(desc(AnomalyScore.created_at)).limit(limit).all()
    
    result = []
    for anomaly in anomalies:
        event = db.query(Event).filter(Event.id == anomaly.event_id).first()
        if event:
            result.append({
                "anomaly": anomaly,
                "event": event
            })
    
    return result


@app.get("/anomalies/{anomaly_id}", response_model=AnomalyWithEvent)
async def get_anomaly(anomaly_id: int, db: Session = Depends(get_db)):
    """Get a single anomaly with its event"""
    anomaly = db.query(AnomalyScore).filter(AnomalyScore.id == anomaly_id).first()
    if not anomaly:
        raise HTTPException(status_code=404, detail="Anomaly not found")
    
    event = db.query(Event).filter(Event.id == anomaly.event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found for this anomaly")
    
    return {"anomaly": anomaly, "event": event}


@app.post("/replay")
async def trigger_replay(
    start_time: datetime,
    end_time: datetime,
    db: Session = Depends(get_db)
):
    """
    Trigger a replay/rescore of events in a time window.
    Pushes a job to SQS for the replay worker to process.
    """
    import boto3
    import os
    from dotenv import load_dotenv
    
    load_dotenv()
    
    sqs_queue_url = os.getenv("SQS_QUEUE_URL")
    
    if not sqs_queue_url:
        raise HTTPException(
            status_code=500,
            detail="SQS_QUEUE_URL not configured"
        )
    
    # Create replay job
    job_data = {
        "start_time": start_time.isoformat(),
        "end_time": end_time.isoformat()
    }
    
    try:
        sqs = boto3.client('sqs', region_name=os.getenv("AWS_REGION", "us-east-1"))
        response = sqs.send_message(
            QueueUrl=sqs_queue_url,
            MessageBody=json.dumps(job_data)
        )
        
        return {
            "status": "queued",
            "message": f"Replay job queued for {start_time} to {end_time}",
            "start_time": start_time,
            "end_time": end_time,
            "message_id": response['MessageId']
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error queueing replay job: {str(e)}"
        )

