# Setup Guide - Fraud Detection System

This guide walks you through setting up and running the fraud detection system.

## Prerequisites

- Python 3.11+
- Docker and Docker Compose
- AWS CLI configured (for AWS deployment)
- AWS account with permissions for Kinesis, SQS, ECS, RDS

## Step 1: Local Development Setup

### 1.1 Start Postgres Database

```bash
docker-compose up -d
```

This starts a Postgres container on port 5432.

### 1.2 Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 1.3 Set Up Environment Variables

Create a `.env` file:

```bash
cp .env.example .env
```

Edit `.env` with your settings:

```env
DATABASE_URL=postgresql://fraud_user:fraud_password@localhost:5432/fraud_detection
AWS_REGION=us-east-1
KINESIS_STREAM_NAME=fraud-events-stream
SQS_QUEUE_URL=
SLACK_WEBHOOK_URL=
```

### 1.4 Initialize Database

```bash
python init_db.py
```

This creates the `events` and `anomaly_scores` tables.

### 1.5 Start the API Server

```bash
uvicorn main:app --reload
```

The API will be available at:
- API: http://localhost:8000
- Docs: http://localhost:8000/docs

## Step 2: Generate Test Data

### Local Mode (saves to database)

```bash
python data_generator.py --num-events 100 --anomaly-rate 0.1
```

### Kinesis Mode (sends to AWS Kinesis)

```bash
python data_generator.py --num-events 100 --kinesis
```

## Step 3: Run the Detector

### Process all unscored events once

```bash
python detector.py
```

### Run continuously (processes new events as they arrive)

```bash
python -c "from detector import run_detector_loop; run_detector_loop()"
```

## Step 4: View the Dashboard

```bash
streamlit run dashboard.py
```

Open http://localhost:8501 in your browser.

## Step 5: AWS Setup (Production)

### 5.1 Create Kinesis Stream

```bash
aws kinesis create-stream \
  --stream-name fraud-events-stream \
  --shard-count 1 \
  --region us-east-1
```

### 5.2 Create SQS Queue for Replay Jobs

```bash
aws sqs create-queue \
  --queue-name fraud-replay-queue \
  --region us-east-1
```

Get the queue URL and add it to `.env`:

```bash
aws sqs get-queue-url --queue-name fraud-replay-queue --region us-east-1
```

### 5.3 Set Up RDS Postgres

Create an RDS Postgres instance and update `DATABASE_URL` in your `.env`:

```env
DATABASE_URL=postgresql://user:password@your-rds-endpoint:5432/fraud_detection
```

### 5.4 Configure Slack Webhook (Optional)

1. Create a Slack app and webhook
2. Add the webhook URL to `.env`:

```env
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
```

### 5.5 Build and Push Docker Images

```bash
# Build images
docker build -f Dockerfile.api -t fraud-detection-api .
docker build -f Dockerfile.worker -t fraud-detection-worker .
docker build -f Dockerfile.dashboard -t fraud-detection-dashboard .

# Tag for ECR
docker tag fraud-detection-api:latest YOUR_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com/fraud-detection-api:latest
docker tag fraud-detection-worker:latest YOUR_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com/fraud-detection-worker:latest
docker tag fraud-detection-dashboard:latest YOUR_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com/fraud-detection-dashboard:latest

# Push to ECR
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin YOUR_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com
docker push YOUR_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com/fraud-detection-api:latest
docker push YOUR_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com/fraud-detection-worker:latest
docker push YOUR_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com/fraud-detection-dashboard:latest
```

### 5.6 Deploy to ECS

1. Create ECS cluster
2. Create task definitions (see `ecs-task-definition.json` as a template)
3. Create services for API, worker, and dashboard
4. Configure load balancer for API and dashboard

## Step 6: Run Workers

### Kinesis Worker (reads from Kinesis)

```bash
python kinesis_worker.py
```

### Replay Worker (processes SQS replay jobs)

```bash
python replay_worker.py
```

## Testing the System

### 1. Generate Events

```bash
python data_generator.py --num-events 50
```

### 2. Process Events

```bash
python detector.py
```

### 3. Check Anomalies via API

```bash
curl http://localhost:8000/anomalies/latest?limit=10
```

### 4. Trigger a Replay

```bash
curl -X POST "http://localhost:8000/replay" \
  -H "Content-Type: application/json" \
  -d '{
    "start_time": "2024-01-01T00:00:00",
    "end_time": "2024-01-01T23:59:59"
  }'
```

## Architecture Overview

```
┌─────────────────┐
│ Data Generator  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Kinesis Stream │
└────────┬────────┘
         │
         ▼
┌─────────────────┐      ┌──────────────┐
│ Kinesis Worker  │─────▶│ RDS Postgres │
└─────────────────┘      └──────┬───────┘
                                 │
         ┌───────────────────────┘
         │
         ▼
┌─────────────────┐      ┌──────────────┐
│  FastAPI (ECS)  │◀─────│  Dashboard   │
└────────┬────────┘      └──────────────┘
         │
         ▼
┌─────────────────┐
│  SQS (Replay)   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Replay Worker   │
└─────────────────┘
```

## Troubleshooting

### Database Connection Issues

- Check that Postgres is running: `docker ps`
- Verify `DATABASE_URL` in `.env`
- Check Postgres logs: `docker-compose logs postgres`

### Kinesis Issues

- Verify AWS credentials: `aws sts get-caller-identity`
- Check stream exists: `aws kinesis describe-stream --stream-name fraud-events-stream`
- Verify IAM permissions for Kinesis

### API Not Responding

- Check API logs
- Verify database connection
- Check port 8000 is not in use

## Next Steps

- Train ML model on historical data
- Add more anomaly detection rules
- Set up CloudWatch alarms
- Add authentication to API
- Implement rate limiting
- Add more alert channels (email, SMS)

