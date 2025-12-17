# Project Walkthrough - What We Built

This document explains what we built, step by step, in simple terms.

## The Big Picture

We built a **fraud detection system** that watches a stream of events (like credit card transactions) and flags suspicious ones. Think of it like a security guard that never sleeps, watching every transaction and alerting you when something looks weird.

## Step 1: Local Foundation ✅

**What we did:** Set up the basic building blocks to run everything on your computer first.

**Files created:**
- `docker-compose.yml` - Runs Postgres database in a container
- `database.py` - Connects our code to the database
- `models.py` - Defines two tables:
  - `events` - Stores every transaction/event
  - `anomaly_scores` - Stores how "weird" each event is
- `schemas.py` - Defines what data looks like when it goes in/out of the API
- `main.py` - The FastAPI server that lets you query data

**Why:** Before building the fancy AWS stuff, we need to make sure everything works locally. This is like building a house - you start with the foundation.

## Step 2: Fake Data Generator ✅

**What we did:** Created a script that generates realistic-looking transactions. Most are normal, but some are suspicious (huge amounts, impossible locations, too many in a short time).

**File:** `data_generator.py`

**How it works:**
- Creates 5 fake users with "normal" spending patterns
- Generates transactions that match each user's behavior
- Occasionally injects suspicious ones:
  - **Amount spike**: User who normally spends $50 suddenly spends $2,000
  - **Impossible location**: User in New York makes a transaction in Tokyo 5 minutes later
  - **Velocity spike**: 50 transactions in 1 minute

**Why:** We need test data to see if our detector actually works. This gives us "ground truth" - we know which events are suspicious, so we can measure if our detector catches them.

## Step 3: Anomaly Detector ✅

**What we did:** Built the "brain" that decides if an event is suspicious.

**File:** `detector.py`

**How it works (two layers):**

1. **Rule-based detection** (fast, explainable):
   - "If amount > 3x user's normal → suspicious"
   - "If location is impossible → suspicious"
   - "If too many transactions in short time → suspicious"
   - Returns a score 0.0-1.0 and explains WHY

2. **ML-based detection** (catches complex patterns):
   - Uses Isolation Forest (a machine learning algorithm)
   - Learns what "normal" looks like
   - Flags things that don't fit the pattern
   - Returns a score 0.0-1.0

3. **Combines both scores:**
   - Takes weighted average (40% rules, 60% ML)
   - Converts to severity: LOW, MEDIUM, or HIGH
   - Saves everything to database

**Why:** Rules are fast and explainable ("we flagged this because amount is 10x normal"), but ML catches weird patterns humans might miss. Together they're stronger.

## Step 4: AWS Integration ✅

**What we did:** Added the "plumbing" to make this work in the cloud with real streaming data.

**Files created:**
- `kinesis_producer.py` - Sends events to AWS Kinesis (like a conveyor belt)
- `kinesis_worker.py` - Reads from Kinesis, processes events, saves to database
- `Dockerfile.*` - Instructions to package our code into containers
- `ecs-task-definition.json` - Configuration for running on AWS ECS

**How it works:**
- **Kinesis** = A streaming service. Events flow through it like a river.
- **Worker** = A service that continuously reads from Kinesis, scores events, saves to RDS (AWS Postgres)
- **ECS** = AWS service that runs our containers (API, worker, dashboard)

**Why:** In production, you can't just save directly to a database. You need a streaming system that can handle millions of events per second. Kinesis is that system.

## Step 5: Replay + Alerts ✅

**What we did:** Added two important features:
1. **Replay** - Re-score old events when you update your detection logic
2. **Alerts** - Send Slack notifications when high-severity anomalies are found

**Files created:**
- `replay_worker.py` - Processes replay jobs from SQS
- `alerts.py` - Sends Slack notifications

**How it works:**

**Replay:**
- You update your detection rules
- You want to re-check events from yesterday
- API endpoint `/replay` sends a job to SQS (a job queue)
- Replay worker picks up the job
- Finds all events in that time window
- Deletes old scores and re-scores everything
- Now you can see if your new rules catch more fraud

**Alerts:**
- When detector finds a HIGH severity anomaly
- Alert manager sends a formatted message to Slack
- Shows event details, score, reasons
- Humans can investigate immediately

**Why:** 
- **Replay** = You can't just ignore old data. If you improve your detector, you want to re-check the past.
- **Alerts** = High-severity fraud needs immediate attention. Slack is faster than checking a dashboard.

## Step 6: Dashboard ✅

**What we did:** Built a visual interface so humans can see what's happening.

**File:** `dashboard.py` (Streamlit app)

**Features:**
- **Overview tab**: Table of latest anomalies, color-coded by severity
- **Details tab**: Click an anomaly to see full analysis, score breakdown
- **Trends tab**: Charts showing anomalies over time, severity distribution
- **Filters**: Filter by severity, limit results

**Why:** Raw data in a database is hard to understand. A dashboard makes it visual and interactive. You can quickly see patterns, drill into suspicious events, and understand trends.

## How It All Fits Together

### Local Development Flow:
```
1. data_generator.py → Creates events → Saves to Postgres
2. detector.py → Reads events → Scores them → Saves scores
3. main.py (API) → Queries database → Returns JSON
4. dashboard.py → Calls API → Shows visualizations
```

### Production Flow (AWS):
```
1. data_generator.py → Sends to Kinesis
2. kinesis_worker.py → Reads from Kinesis → Scores → Saves to RDS
3. FastAPI (ECS) → Queries RDS → Returns JSON
4. Dashboard (ECS) → Calls API → Shows visualizations
5. Replay → API sends job to SQS → replay_worker.py processes it
6. Alerts → detector finds HIGH anomaly → alerts.py sends Slack message
```

## What You Can Do Now

1. **Run locally:**
   - Start Postgres: `docker-compose up -d`
   - Generate data: `python data_generator.py`
   - Score events: `python detector.py`
   - View dashboard: `streamlit run dashboard.py`

2. **Deploy to AWS:**
   - Create Kinesis stream
   - Set up RDS Postgres
   - Deploy containers to ECS
   - Configure SQS for replay
   - Set up Slack webhook

3. **Extend it:**
   - Add more detection rules
   - Train ML model on real data
   - Add more alert channels
   - Support more event types

## Key Concepts Explained Simply

- **Kinesis** = A conveyor belt for events. Events flow through it continuously.
- **Worker** = A program that reads from the conveyor belt, processes each event, saves results.
- **Anomaly Score** = A number 0.0-1.0 saying how weird an event is. Higher = weirder.
- **Severity** = LOW/MEDIUM/HIGH. HIGH means "investigate this now!"
- **Replay** = "Go back in time and re-check old events with new rules"
- **SQS** = A job queue. You put jobs in, workers take them out and process them.

## The End Result

You now have a complete fraud detection system that:
- ✅ Collects events in real-time
- ✅ Scores them for anomalies
- ✅ Stores everything for analysis
- ✅ Alerts on suspicious activity
- ✅ Visualizes results on a dashboard
- ✅ Can re-check historical data

This is a production-ready foundation that you can extend and customize for your specific needs!

