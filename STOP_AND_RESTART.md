# How to Stop and Restart the System

## Stopping Services

### 1. Stop the API Server

If the API server is running in a terminal:
- Press `Ctrl+C` in that terminal window

Or find and kill the process:
```bash
pkill -f "uvicorn main:app"
```

### 2. Stop the Dashboard

If the dashboard is running in a terminal:
- Press `Ctrl+C` in that terminal window

Or find and kill the process:
```bash
pkill -f "streamlit run dashboard"
```

### 3. Stop the Database (Optional)

Only stop if you want to completely shut down:
```bash
docker-compose down
```

To stop but keep data:
```bash
docker-compose stop
```

To start it again:
```bash
docker-compose start
# or
docker-compose up -d
```

## Generating More Data

### Generate New Events

```bash
# Activate virtual environment first
source venv/bin/activate

# Generate 100 events with 15% anomaly rate
python data_generator.py --num-events 100 --anomaly-rate 0.15

# Or generate 200 events with default 10% anomaly rate
python data_generator.py --num-events 200
```

### Options:
- `--num-events`: Number of events to generate (default: 50)
- `--anomaly-rate`: Fraction that are suspicious, 0.0 to 1.0 (default: 0.1)
- `--interval`: Seconds between events (default: 0.5)
- `--kinesis`: Send to AWS Kinesis instead of database (for production)

## Running the Detector

### Process All Unscored Events

```bash
# Activate virtual environment
source venv/bin/activate

# Run detector once (processes all unscored events)
python detector.py
```

### Run Detector Continuously

To continuously process new events as they arrive:
```bash
python -c "from detector import run_detector_loop; run_detector_loop()"
```

Press `Ctrl+C` to stop.

## Complete Restart Workflow

1. **Stop services:**
   ```bash
   pkill -f "uvicorn main:app"
   pkill -f "streamlit run dashboard"
   ```

2. **Generate new data:**
   ```bash
   source venv/bin/activate
   python data_generator.py --num-events 100
   ```

3. **Run detector:**
   ```bash
   python detector.py
   ```

4. **Restart API (if needed):**
   ```bash
   uvicorn main:app --reload
   ```

5. **Restart dashboard (if needed):**
   ```bash
   streamlit run dashboard.py
   ```

## Quick Commands Reference

```bash
# Stop everything
pkill -f uvicorn
pkill -f streamlit

# Generate data
source venv/bin/activate
python data_generator.py --num-events 100

# Score events
python detector.py

# Start API
uvicorn main:app --reload

# Start dashboard
streamlit run dashboard.py
```

