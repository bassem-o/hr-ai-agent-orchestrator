# Deployment Guide

This guide covers deploying the Interview Orchestrator API to various platforms.

---

## Local Development

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Environment Variables

Create or update `.env`:
```bash
GEMINI_API_KEY=your_api_key_here
DB_CONNECTION_STRING=postgresql://user:pass@host:5432/dbname  # Optional, for Supabase persistence
PORT=8000
```

### 3. Run the Server

```bash
python execution/api.py
```

Or using uvicorn directly:
```bash
uvicorn execution.api:api --reload --host 0.0.0.0 --port 8000
```

### 4. Test the API

Visit `http://localhost:8000/docs` for interactive API documentation.

---

## Deploy to Railway (Recommended)

Railway is the easiest platform for deploying Python apps with automatic HTTPS and environment management.

### Step 1: Create Railway Account
1. Go to [railway.app](https://railway.app)
2. Sign up with GitHub

### Step 2: Create New Project
1. Click "New Project"
2. Select "Deploy from GitHub repo"
3. Connect your GitHub account and select your repository

### Step 3: Configure Environment Variables
1. Go to your project → Variables
2. Add the following:
   ```
   GEMINI_API_KEY=your_api_key_here
   DB_CONNECTION_STRING=your_supabase_connection_string  # Optional
   ```

### Step 4: Add Procfile

Create `Procfile` in the root directory:
```
web: uvicorn execution.api:api --host 0.0.0.0 --port $PORT
```

### Step 5: Deploy
Railway will automatically detect your Python app and deploy it.

### Step 6: Get Your URL
Once deployed, Railway will provide a URL like:
```
https://your-app-name.up.railway.app
```

---

## Deploy to Render

### Step 1: Create Render Account
1. Go to [render.com](https://render.com)
2. Sign up with GitHub

### Step 2: Create New Web Service
1. Click "New +" → "Web Service"
2. Connect your GitHub repository
3. Configure:
   - **Name**: `interview-orchestrator`
   - **Environment**: `Python 3`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn execution.api:api --host 0.0.0.0 --port $PORT`

### Step 3: Add Environment Variables
In the "Environment" section, add:
```
GEMINI_API_KEY=your_api_key_here
DB_CONNECTION_STRING=your_supabase_connection_string  # Optional
```

### Step 4: Deploy
Click "Create Web Service" and Render will deploy your app.

### Step 5: Get Your URL
Render will provide a URL like:
```
https://interview-orchestrator.onrender.com
```

---

## Deploy to Google Cloud Run

### Step 1: Install Google Cloud SDK
```bash
gcloud init
```

### Step 2: Create Dockerfile

Create `Dockerfile` in the root directory:
```dockerfile
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD uvicorn execution.api:api --host 0.0.0.0 --port $PORT
```

### Step 3: Build and Push Image
```bash
gcloud builds submit --tag gcr.io/YOUR_PROJECT_ID/interview-orchestrator
```

### Step 4: Deploy to Cloud Run
```bash
gcloud run deploy interview-orchestrator \
  --image gcr.io/YOUR_PROJECT_ID/interview-orchestrator \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars GEMINI_API_KEY=your_api_key_here
```

### Step 5: Get Your URL
Cloud Run will provide a URL like:
```
https://interview-orchestrator-xxxxx-uc.a.run.app
```

---

## Supabase Database Setup

If using Supabase for persistence:

### 1. Create Supabase Project
1. Go to [supabase.com](https://supabase.com)
2. Create a new project

### 2. Run SQL Schema
In the Supabase SQL Editor, run the contents of `supabase_schema.sql`:
```sql
-- Copy and paste the contents of supabase_schema.sql
```

### 3. Get Connection String
1. Go to Project Settings → Database
2. Copy the "Connection string" (URI format)
3. Replace `[YOUR-PASSWORD]` with your database password

### 4. Add to Environment Variables
```
DB_CONNECTION_STRING=postgresql://postgres:[YOUR-PASSWORD]@db.xxxxx.supabase.co:5432/postgres
```

---

## Testing Deployment

### 1. Health Check
```bash
curl https://your-deployment-url.com/health
```

Expected response:
```json
{
  "status": "healthy",
  "service": "Interview Orchestrator API"
}
```

### 2. Test Interview Flow
```bash
# Submit Q&A
curl -X POST https://your-deployment-url.com/interview \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "test-123",
    "candidate_name": "John Doe",
    "job_title": "Python Developer",
    "question": "Tell me about yourself.",
    "answer": "I am a software engineer.",
    "question_order": 1,
    "end": false
  }'

# End interview
curl -X POST https://your-deployment-url.com/interview \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "test-123",
    "candidate_name": "John Doe",
    "job_title": "Python Developer",
    "end": true
  }'
```

---

## Troubleshooting

### Issue: "Module not found" errors
**Solution**: Ensure all dependencies are in `requirements.txt` and rebuild.

### Issue: Timeout errors
**Solution**: 
- Increase timeout settings in your platform (Railway/Render allow up to 60s)
- Consider using async processing for long-running tasks

### Issue: Database connection errors
**Solution**: 
- Verify `DB_CONNECTION_STRING` is correct
- Check Supabase firewall settings (allow connections from your deployment platform)
- Ensure `psycopg-binary` is installed

### Issue: CORS errors
**Solution**: 
- Update `allow_origins` in `execution/api.py` to include your Layer 1 domain
- For development, `["*"]` allows all origins

---

## Production Checklist

- [ ] Environment variables are set correctly
- [ ] Database schema is deployed to Supabase
- [ ] API is accessible via HTTPS
- [ ] Health check endpoint returns 200
- [ ] Test interview flow works end-to-end
- [ ] CORS is configured for your Layer 1 domain
- [ ] Logging and monitoring are set up
- [ ] Error handling is tested
