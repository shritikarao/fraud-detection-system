"""
Database models - these define the "shapes" of our data tables.
Think of these as blueprints for how we store events and anomaly scores.
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Enum as SQLEnum
from sqlalchemy.sql import func
from database import Base
import enum


class SeverityLevel(str, enum.Enum):
    """How serious is this anomaly?"""
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class Event(Base):
    """
    Raw events table - stores every single event that comes in.
    Like a logbook of all transactions, logins, etc.
    """
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)
    event_type = Column(String, nullable=False)  # "transaction", "login", etc.
    user_id = Column(String, nullable=False)
    amount = Column(Float)  # For transactions
    merchant = Column(String)  # For transactions
    location = Column(String)  # Where did this happen?
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    raw_data = Column(Text)  # Store the full JSON in case we need it later


class AnomalyScore(Base):
    """
    Anomaly scores table - stores the "weirdness score" for each event.
    This is what the dashboard will show.
    """
    __tablename__ = "anomaly_scores"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, nullable=False)  # Which event is this score for?
    score = Column(Float, nullable=False)  # 0.0 to 1.0, higher = weirder
    severity = Column(SQLEnum(SeverityLevel), nullable=False)  # LOW, MEDIUM, HIGH
    reasons = Column(Text)  # JSON string explaining why it's weird: ["amount_spike", "velocity_spike"]
    model_score = Column(Float)  # ML model's score (0.0 to 1.0)
    rule_score = Column(Float)  # Rule-based score (0.0 to 1.0)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

