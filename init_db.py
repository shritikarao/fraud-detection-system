"""
Simple script to initialize the database tables.
Run this once after starting Postgres.
"""
from database import init_db

if __name__ == "__main__":
    print("Creating database tables...")
    init_db()
    print("✅ Database tables created successfully!")

