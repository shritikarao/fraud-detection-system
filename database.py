"""
Database connection and session management.
This is like the "phone line" that lets our app talk to Postgres.
"""
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os
from dotenv import load_dotenv

load_dotenv()

# Get database URL from environment (or use default for local dev)
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://fraud_user:fraud_password@localhost:5432/fraud_detection"
)

# Create the engine (the connection pool to the database)
engine = create_engine(DATABASE_URL, echo=True)

# Create a session factory (like a template for making database sessions)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for our database models
Base = declarative_base()


def get_db():
    """
    Dependency function for FastAPI.
    Creates a database session, uses it, then closes it.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """
    Create all tables in the database.
    Run this once when you first set up the project.
    """
    Base.metadata.create_all(bind=engine)

