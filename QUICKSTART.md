# Quick Start Guide

Get the system running in 5 minutes!

## 1. Start Database

```bash
docker-compose up -d
```

## 2. Install Dependencies

```bash
pip install -r requirements.txt
```

## 3. Initialize Database

```bash
python init_db.py
```

## 4. Start API (in one terminal)

```bash
uvicorn main:app --reload
```

## 5. Generate Test Data (in another terminal)

```bash
python data_generator.py --num-events 50
```

## 6. Run Detector (in another terminal)

```bash
python detector.py
```

## 7. View Dashboard (in another terminal)

```bash
streamlit run dashboard.py
```

## 8. Check Results

- API: http://localhost:8000/docs
- Dashboard: http://localhost:8501
- Latest anomalies: http://localhost:8000/anomalies/latest

That's it! You now have a working fraud detection system.

## What's Happening?

1. **Data Generator** creates fake transactions (some suspicious)
2. **Detector** scores each event for weirdness
3. **API** lets you query the results
4. **Dashboard** shows a visual view of anomalies

## Next Steps

- Read `SETUP.md` for detailed configuration
- Set up AWS services for production
- Configure Slack alerts
- Train the ML model on real data

