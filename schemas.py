"""
Pydantic schemas - these define what data looks like when it goes in/out of the API.
Think of these as "contracts" that ensure data is in the right format.
"""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List
from models import SeverityLevel


class EventCreate(BaseModel):
    """What we need to create a new event"""
    event_type: str
    user_id: str
    amount: Optional[float] = None
    merchant: Optional[str] = None
    location: Optional[str] = None
    raw_data: Optional[str] = None


class EventResponse(BaseModel):
    """What an event looks like when we return it from the API"""
    id: int
    event_type: str
    user_id: str
    amount: Optional[float]
    merchant: Optional[str]
    location: Optional[str]
    timestamp: datetime

    class Config:
        from_attributes = True


class AnomalyScoreResponse(BaseModel):
    """What an anomaly score looks like when we return it"""
    id: int
    event_id: int
    score: float
    severity: SeverityLevel
    reasons: Optional[str]
    model_score: Optional[float]
    rule_score: Optional[float]
    created_at: datetime

    class Config:
        from_attributes = True


class AnomalyWithEvent(BaseModel):
    """Anomaly score plus the event it's attached to"""
    anomaly: AnomalyScoreResponse
    event: EventResponse


class ReplayRequest(BaseModel):
    """Request to replay/rescore a time window"""
    start_time: datetime
    end_time: datetime

