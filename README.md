# Fraud Detection System

A real-time anomaly detection system for streaming events (transactions, logins, etc.).

## 🎯 What This Does

This system monitors a continuous stream of events and flags suspicious activity:

1. **Collects** events in real-time (via AWS Kinesis or direct database)
2. **Stores** them in Postgres for historical analysis
3. **Scores** each event for anomalies using:
   - Rule-based detection (fast, explainable)
   - ML-based detection (catches complex patterns)
4. **Alerts** on high-severity anomalies (Slack webhooks)
5. **Visualizes** anomalies on an interactive dashboard (Streamlit)
6. **Replays** historical data to re-score with updated detection logic

## 🏗️ Architecture

```
┌─────────────────┐
│ Data Generator  │ (Creates fake transactions)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Kinesis Stream │ (AWS streaming service)
└────────┬────────┘
         │
         ▼
┌─────────────────┐      ┌──────────────┐
│ Kinesis Worker  │─────▶│ RDS Postgres │ (Stores events + scores)
└─────────────────┘      └──────┬───────┘
         │                      │
         │                      ▼
         │              ┌──────────────┐
         │              │ Anomaly Scores│
         │              └──────┬───────┘
         │                     │
         ▼                     ▼
┌─────────────────┐      ┌──────────────┐
│  FastAPI (ECS)  │◀─────│  Dashboard   │ (Streamlit visualization)
└────────┬────────┘      └──────────────┘
         │
         ▼
┌─────────────────┐
│  SQS (Replay)   │ (Job queue for re-scoring)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Replay Worker   │ (Re-processes historical events)
└─────────────────┘
```

## 🚀 Quick Start

**New to this project?** Start here:
- **[GETTING_STARTED.md](GETTING_STARTED.md)** - Complete beginner's guide (checks prerequisites, installs everything)
- **[QUICKSTART.md](QUICKSTART.md)** - 5-minute setup (if you already have prerequisites)

```bash
# 1. Start database
docker-compose up -d

# 2. Install dependencies
pip install -r requirements.txt

# 3. Initialize database
python init_db.py

# 4. Start API
uvicorn main:app --reload

# 5. Generate test data
python data_generator.py --num-events 50

# 6. Run detector
python detector.py

# 7. View dashboard
streamlit run dashboard.py
```

## 📁 Project Structure

```
.
├── main.py                 # FastAPI application
├── database.py            # Database connection
├── models.py              # Database models (Event, AnomalyScore)
├── schemas.py             # Pydantic schemas for API
├── detector.py            # Anomaly detection logic
├── data_generator.py      # Fake data generator
├── kinesis_producer.py    # Send events to Kinesis
├── kinesis_worker.py      # Read from Kinesis and process
├── replay_worker.py       # Process replay jobs from SQS
├── alerts.py              # Slack alert manager
├── dashboard.py           # Streamlit dashboard
├── docker-compose.yml     # Local Postgres setup
├── Dockerfile.*           # Docker images for ECS
├── requirements.txt       # Python dependencies
├── SETUP.md              # Detailed setup guide
└── QUICKSTART.md         # Quick start guide
```

## ✨ Features

### Detection Methods

- **Rule-based**: Fast, explainable rules (e.g., "amount > 3x user's normal")
- **ML-based**: Isolation Forest model for complex pattern detection
- **Combined scoring**: Weighted average of both methods

### Anomaly Types Detected

- **Amount spikes**: Unusually large transactions
- **Velocity spikes**: Too many transactions in short time
- **Impossible locations**: Transactions from impossible locations

### Severity Levels

- **LOW**: Minor anomaly, worth monitoring
- **MEDIUM**: Suspicious, needs review
- **HIGH**: Critical, triggers alerts

## 📡 API Endpoints

- `GET /` - Health check
- `GET /events` - List events (filter by `user_id`)
- `GET /events/{id}` - Get single event
- `GET /anomalies` - List anomalies (filter by `severity`, `min_score`)
- `GET /anomalies/latest` - Latest anomalies with events (for dashboard)
- `POST /replay` - Trigger replay job (sends to SQS)

See http://localhost:8000/docs for interactive API documentation.

## 🎨 Dashboard Features

- **Overview**: Latest anomalies with severity color coding
- **Details**: Individual anomaly analysis with score breakdown
- **Trends**: Time series charts and severity distribution
- **Filters**: Filter by severity and result count

## 🔧 Configuration

Create a `.env` file:

```env
DATABASE_URL=postgresql://fraud_user:fraud_password@localhost:5432/fraud_detection
AWS_REGION=us-east-1
KINESIS_STREAM_NAME=fraud-events-stream
SQS_QUEUE_URL=https://sqs.us-east-1.amazonaws.com/.../fraud-replay-queue
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/...
```

## 📚 Documentation

- [QUICKSTART.md](QUICKSTART.md) - Get running in 5 minutes
- [SETUP.md](SETUP.md) - Detailed setup and AWS deployment guide

## 🏗️ Deployment

The system is designed to run on AWS:

- **Kinesis**: Event streaming
- **ECS Fargate**: Containerized services (API, workers, dashboard)
- **RDS Postgres**: Database
- **SQS**: Replay job queue

See `SETUP.md` for deployment instructions.

## ✅ Project Status

- [x] Step 1: Local setup (Postgres, FastAPI, database tables)
- [x] Step 2: Fake data generator
- [x] Step 3: Anomaly detector (rule-based + ML)
- [x] Step 4: AWS integration (Kinesis, ECS, RDS)
- [x] Step 5: Replay + alerts (SQS, Slack)
- [x] Step 6: Streamlit dashboard

## 🔮 Future Enhancements

- Train ML model on real historical data
- Add more anomaly detection rules
- Support multiple event types (logins, sensor readings, etc.)
- Real-time streaming dashboard updates
- Multi-channel alerts (email, SMS, PagerDuty)
- User behavior profiling
- Graph-based anomaly detection
- Auto-tuning of detection thresholds

