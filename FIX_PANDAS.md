# Fixing Pandas Installation Issue

## The Problem

You're getting a compilation error when installing `pandas==2.1.3` because it's not compatible with Python 3.13.

## The Solution

I've updated `requirements.txt` to use `pandas>=2.2.3` which supports Python 3.13.

## Steps to Fix

1. **Clear any failed installation cache:**
   ```bash
   pip cache purge
   ```

2. **Try installing again:**
   ```bash
   pip install -r requirements.txt
   ```

3. **If it still fails, install pandas separately first:**
   ```bash
   pip install pandas>=2.2.3
   pip install -r requirements.txt
   ```

4. **Alternative: Install without pandas first, then add it:**
   ```bash
   # Install everything except pandas
   pip install fastapi uvicorn[standard] sqlalchemy psycopg2-binary pydantic python-dotenv scikit-learn numpy streamlit plotly requests boto3 slack-sdk
   
   # Then install pandas
   pip install "pandas>=2.2.3"
   ```

The newer version of pandas has pre-built wheels for Python 3.13, so it won't need to compile from source.

