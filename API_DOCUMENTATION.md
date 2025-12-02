# Interview Orchestrator API Documentation

## Overview
This API provides HTTP endpoints for the AI Interview System Layer 2 (LangGraph Orchestrator). It allows Layer 1 (Voice Agent) to submit interview Q&A and retrieve evaluation results.

## Base URL
- **Local**: `http://localhost:8000`
- **Production**: `https://your-deployment-url.com`

---

## Endpoints

### 1. Health Check
**GET** `/health`

Check if the API is running.

**Response:**
```json
{
  "status": "healthy",
  "service": "Interview Orchestrator API"
}
```

---

### 2. Unified Interview Endpoint (Recommended)
**POST** `/interview`

Single endpoint for the entire interview flow.

**Request Body:**
```json
{
  "session_id": "unique-session-id",
  "candidate_name": "John Doe",
  "job_title": "Python Developer",
  "question": "Tell me about yourself.",
  "answer": "I am a software engineer with 5 years of experience...",
  "question_order": 1,
  "end": false
}
```

**Parameters:**
- `session_id` (string, required): Unique identifier for this interview session
- `candidate_name` (string, required): Full name of the candidate
- `job_title` (string, required): Job title/position
- `question` (string, optional): Current question (omit when ending)
- `answer` (string, optional): Candidate's answer (omit when ending)
- `question_order` (integer, optional): Question number (omit when ending)
- `end` (boolean, required): Set to `true` to finalize the interview

**Response (during interview):**
```json
{
  "status": "ok",
  "message": "Answer 1 recorded",
  "session_id": "unique-session-id",
  "final_status": null,
  "report": null
}
```

**Response (when ending):**
```json
{
  "status": "completed",
  "message": "Interview completed for John Doe",
  "session_id": "unique-session-id",
  "final_status": "Suitable",
  "report": "Full evaluation report text..."
}
```

---

### Alternative: Separate Endpoints

#### 2a. Start Interview
**POST** `/interview/start`

Initialize a new interview session.

**Request Body:**
```json
{
  "candidate_name": "John Doe",
  "job_title": "Python Developer",
  "session_id": "optional-custom-id"
}
```

**Response:**
```json
{
  "session_id": "generated-or-provided-id",
  "message": "Interview session started for John Doe - Python Developer"
}
```

#### 2b. Submit Answer
**POST** `/interview/answer`

Submit a Q&A pair during the interview.

**Request Body:**
```json
{
  "session_id": "session-id-from-start",
  "question_order": 1,
  "question": "Tell me about yourself.",
  "answer": "I am a software engineer..."
}
```

**Response:**
```json
{
  "status": "ok",
  "message": "Answer 1 recorded successfully"
}
```

#### 2c. End Interview
**POST** `/interview/end`

Finalize the interview and get results.

**Request Body:**
```json
{
  "session_id": "session-id-from-start"
}
```

**Response:**
```json
{
  "session_id": "session-id",
  "candidate_name": "John Doe",
  "status": "Suitable",
  "message": "New Candidate\nName: John Doe\nStatus: Suitable",
  "report": "Full evaluation report..."
}
```

---

## Example Usage

### Using cURL

**1. Submit Q&A:**
```bash
curl -X POST http://localhost:8000/interview \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "test-session-123",
    "candidate_name": "John Doe",
    "job_title": "Python Developer",
    "question": "Tell me about yourself.",
    "answer": "I am a software engineer with 5 years of experience in Python.",
    "question_order": 1,
    "end": false
  }'
```

**2. End Interview:**
```bash
curl -X POST http://localhost:8000/interview \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "test-session-123",
    "candidate_name": "John Doe",
    "job_title": "Python Developer",
    "end": true
  }'
```

### Using Python (requests)

```python
import requests

BASE_URL = "http://localhost:8000"
session_id = "test-session-123"

# Submit Q&A
response = requests.post(f"{BASE_URL}/interview", json={
    "session_id": session_id,
    "candidate_name": "John Doe",
    "job_title": "Python Developer",
    "question": "Tell me about yourself.",
    "answer": "I am a software engineer with 5 years of experience.",
    "question_order": 1,
    "end": False
})
print(response.json())

# End interview
response = requests.post(f"{BASE_URL}/interview", json={
    "session_id": session_id,
    "candidate_name": "John Doe",
    "job_title": "Python Developer",
    "end": True
})
print(response.json())
```

### Using JavaScript (fetch)

```javascript
const BASE_URL = "http://localhost:8000";
const sessionId = "test-session-123";

// Submit Q&A
fetch(`${BASE_URL}/interview`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({
    session_id: sessionId,
    candidate_name: "John Doe",
    job_title: "Python Developer",
    question: "Tell me about yourself.",
    answer: "I am a software engineer with 5 years of experience.",
    question_order: 1,
    end: false
  })
})
.then(res => res.json())
.then(data => console.log(data));

// End interview
fetch(`${BASE_URL}/interview`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({
    session_id: sessionId,
    candidate_name: "John Doe",
    job_title: "Python Developer",
    end: true
  })
})
.then(res => res.json())
.then(data => console.log(data));
```

---

## Error Responses

All errors return a JSON response with a `detail` field:

```json
{
  "detail": "Error message here"
}
```

**Common HTTP Status Codes:**
- `200`: Success
- `400`: Bad Request (missing required fields)
- `500`: Internal Server Error (LLM or database issues)

---

## Integration Guide for Layer 1 (Voice Agent)

### Workflow

1. **Generate a unique `session_id`** for each interview (e.g., UUID)
2. **For each Q&A exchange:**
   - Send POST request to `/interview` with `end=false`
   - Include `question`, `answer`, and `question_order`
3. **When interview is complete:**
   - Send POST request to `/interview` with `end=true`
   - Retrieve `final_status` and `report` from response

### Best Practices

- **Session IDs**: Use UUIDs or timestamp-based IDs to ensure uniqueness
- **Error Handling**: Implement retry logic for 500 errors
- **Timeouts**: Set reasonable timeouts (30-60 seconds) for the end request, as LLM processing can take time
- **Logging**: Log all requests and responses for debugging

---

## Interactive API Documentation

Once the server is running, visit:
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

These provide interactive API documentation where you can test endpoints directly.
