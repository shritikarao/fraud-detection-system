# Getting Started - Complete Beginner's Guide

This guide assumes you're starting from scratch. We'll check for prerequisites and install everything needed.

## Quick Start: Check Prerequisites

Run this script to check if you have everything:

```bash
python3 check_prerequisites.py
```

This will tell you what's installed and what's missing.

---

## Step 1: Check Your System

First, let's see what you have installed.

### Check Python

Open your terminal and run:

```bash
python3 --version
```

**If you see something like `Python 3.11.x` or higher:**
✅ You have Python! Skip to Step 2.

**If you see `command not found` or an error:**
❌ You need to install Python.

**To install Python:**
- **Mac:** `brew install python3` (if you have Homebrew) or download from [python.org](https://www.python.org/downloads/)
- **Windows:** Download from [python.org](https://www.python.org/downloads/)
- **Linux:** `sudo apt-get install python3 python3-pip` (Ubuntu/Debian) or `sudo yum install python3 python3-pip` (CentOS/RHEL)

### Check pip (Python package installer)

```bash
python3 -m pip --version
```

**If you see a version number:**
✅ You have pip! Skip to Step 2.

**If you see an error:**
❌ Install pip:
```bash
python3 -m ensurepip --upgrade
```

### Check Docker

```bash
docker --version
```

**If you see a version number:**
✅ You have Docker! Skip to Step 2.

**If you see `command not found`:**
❌ You need to install Docker.

**To install Docker:**
- **Mac:** Download [Docker Desktop for Mac](https://www.docker.com/products/docker-desktop)
- **Windows:** Download [Docker Desktop for Windows](https://www.docker.com/products/docker-desktop)
- **Linux:** Follow [Docker installation guide](https://docs.docker.com/engine/install/)

**After installing Docker, make sure it's running:**

**On Mac:**
1. Open **Spotlight** (press `Cmd + Space`) or go to **Applications**
2. Search for and open **Docker Desktop**
3. Wait for Docker to start (you'll see a whale icon in your menu bar)
4. The icon should be steady (not animated) when Docker is ready
5. Verify it's running by running: `docker ps` (should not give an error)

**On Windows:**
- Open Docker Desktop from the Start menu
- Wait for it to start (whale icon in system tray)

**On Linux:**
- `sudo systemctl start docker`

### Check Docker Compose

```bash
docker-compose --version
```

**If you see a version number:**
✅ You have Docker Compose!

**If you see an error:**
- Docker Desktop (Mac/Windows) includes docker-compose automatically
- Linux: `sudo apt-get install docker-compose` or `sudo pip3 install docker-compose`

---

## Step 2: Navigate to Project Directory

Open your terminal and go to the project folder:

```bash
cd "/Users/shritikarao/December Projects/Week 1"
```

Verify you're in the right place:

```bash
ls
```

You should see files like `main.py`, `requirements.txt`, `docker-compose.yml`, etc.

---

## Step 3: Create a Python Virtual Environment (Recommended)

This keeps the project's dependencies separate from your system Python.

```bash
python3 -m venv venv
```

This creates a folder called `venv` with a clean Python environment.

**Activate the virtual environment:**

- **Mac/Linux:**
  ```bash
  source venv/bin/activate
  ```
  You should see `(venv)` at the start of your terminal prompt.

- **Windows:**
  ```bash
  venv\Scripts\activate
  ```
  You should see `(venv)` at the start of your terminal prompt.

**Note:** From now on, all commands should be run with the virtual environment activated.

---

## Step 4: Install Python Dependencies

Install all the Python packages this project needs:

```bash
pip install -r requirements.txt
```

This will take a minute or two. You'll see packages being downloaded and installed.

**If you get an error:**
- Make sure your virtual environment is activated (you should see `(venv)` in your prompt)
- Try: `pip install --upgrade pip` first, then `pip install -r requirements.txt` again

---

## Step 5: Start the Database

The project uses PostgreSQL to store data. We'll run it in a Docker container.

**Start the database:**

```bash
docker-compose up -d
```

The `-d` flag runs it in the background (detached mode).

**Check if it's running:**

```bash
docker ps
```

You should see a container named `fraud_detection_db` running.

**If you see an error:**
- Make sure Docker is running (check Docker Desktop if on Mac/Windows)
- Try: `docker-compose down` then `docker-compose up -d` again

**Wait a few seconds** for the database to fully start, then verify:

```bash
docker-compose ps
```

You should see the postgres service is "Up" and healthy.

---

## Step 6: Set Up Environment Variables

Create a `.env` file with database configuration.

**Easy way (Mac/Linux):**
```bash
cp .env.example .env
```

**Or manually create a file named `.env` with this content:**

```
DATABASE_URL=postgresql://fraud_user:fraud_password@localhost:5432/fraud_detection
AWS_REGION=us-east-1
KINESIS_STREAM_NAME=fraud-events-stream
SQS_QUEUE_URL=
SLACK_WEBHOOK_URL=
```

---

## Step 7: Initialize the Database

Create the database tables:

```bash
python init_db.py
```

You should see:
```
Creating database tables...
✅ Database tables created successfully!
```

**If you get a connection error:**
- Make sure the database is running: `docker ps`
- Wait a few more seconds and try again (database might still be starting)

---

## Step 8: Start the API Server

Open a **new terminal window** (keep the first one open). Navigate to the project and activate the virtual environment again:

```bash
cd "/Users/shritikarao/December Projects/Week 1"
source venv/bin/activate  # Mac/Linux
# OR
venv\Scripts\activate  # Windows
```

**Start the API server:**

```bash
uvicorn main:app --reload
```

You should see:
```
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Application startup complete.
```

**Keep this terminal open!** The server is now running.

**Test it:** Open your browser and go to:
- http://localhost:8000
- http://localhost:8000/docs (interactive API documentation)

---

## Step 9: Generate Test Data

Open a **third terminal window**. Navigate and activate venv again:

```bash
cd "/Users/shritikarao/December Projects/Week 1"
source venv/bin/activate  # Mac/Linux
# OR
venv\Scripts\activate  # Windows
```

**Generate 50 test events:**

```bash
python data_generator.py --num-events 50
```

You'll see events being created:
```
🚀 Generating 50 events (5 suspicious) → Database...
✅ [Event 1] Normal - User user_001, Amount $45.23
⚠️  [Event 2] Suspicious: amount_spike - User user_002, Amount $1250.00
...
✅ Generated 50 events successfully!
```

---

## Step 10: Run the Detector

In the **same terminal** (or a new one), run the detector:

```bash
python detector.py
```

You'll see it processing events and scoring them:
```
🔍 Running anomaly detector on unscored events...

📊 Processing 50 unscored events...
✅ Normal: Event 1, Score: 0.15
⚠️  MEDIUM anomaly: Event 2, Score: 0.65
🚨 HIGH anomaly detected! Event 5, Score: 0.85, Reasons: ["amount_spike_25.0x"]
...
✅ Done!
```

---

## Step 11: View the Dashboard

Open a **fourth terminal window** (or use an existing one):

```bash
cd "/Users/shritikarao/December Projects/Week 1"
source venv/bin/activate  # Mac/Linux
# OR
venv\Scripts\activate  # Windows
```

**Start the dashboard:**

```bash
streamlit run dashboard.py
```

You should see:
```
You can now view your Streamlit app in your browser.

Local URL: http://localhost:8501
```

**Open your browser** and go to http://localhost:8501

You'll see:
- Stats cards showing total anomalies
- A table of latest anomalies
- Tabs for Overview, Details, and Trends

---

## Step 12: Test the API

While the API server is running (Step 8), you can test it:

**In a new terminal or using curl:**

```bash
# Get latest anomalies
curl http://localhost:8000/anomalies/latest?limit=10

# Get all events
curl http://localhost:8000/events?limit=10

# Get events for a specific user
curl http://localhost:8000/events?user_id=user_001
```

**Or use the interactive docs:**
Go to http://localhost:8000/docs and try the endpoints there!

---

## Troubleshooting

### "Port already in use" error

If port 8000 or 8501 is already in use:

**For API (port 8000):**
```bash
uvicorn main:app --reload --port 8001
```

**For Dashboard (port 8501):**
```bash
streamlit run dashboard.py --server.port 8502
```

### Database connection errors

1. Check if database is running:
   ```bash
   docker ps
   ```

2. Check database logs:
   ```bash
   docker-compose logs postgres
   ```

3. Restart the database:
   ```bash
   docker-compose restart
   ```

### "Module not found" errors

Make sure:
1. Virtual environment is activated (you see `(venv)`)
2. You installed requirements: `pip install -r requirements.txt`

### Docker not running

- **Mac/Windows:** Open Docker Desktop app
- **Linux:** `sudo systemctl start docker`

---

## What's Running Now?

You should have **4 things running**:

1. **Database** (Terminal 1 or background): `docker-compose up -d`
2. **API Server** (Terminal 2): `uvicorn main:app --reload`
3. **Dashboard** (Terminal 3): `streamlit run dashboard.py`
4. (Optional) **Detector** (Terminal 4): `python detector.py` (runs once, then exits)

---

## Next Steps

1. **Generate more data:**
   ```bash
   python data_generator.py --num-events 200 --anomaly-rate 0.15
   ```

2. **Run detector again:**
   ```bash
   python detector.py
   ```

3. **Refresh the dashboard** to see new anomalies

4. **Explore the API docs:** http://localhost:8000/docs

5. **Read the full documentation:**
   - `README.md` - Overview
   - `SETUP.md` - Detailed setup and AWS deployment
   - `PROJECT_WALKTHROUGH.md` - Explanation of what everything does

---

## Stopping Everything

When you're done:

1. **Stop the API server:** Press `Ctrl+C` in that terminal
2. **Stop the dashboard:** Press `Ctrl+C` in that terminal
3. **Stop the database:**
   ```bash
   docker-compose down
   ```

4. **Deactivate virtual environment:**
   ```bash
   deactivate
   ```

---

## Summary

You've successfully:
✅ Installed all prerequisites
✅ Set up the database
✅ Started the API server
✅ Generated test data
✅ Scored events for anomalies
✅ Viewed results on the dashboard

The system is now running and ready to use!

