import os
import sys
import uuid
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from execution.interview_graph import app as graph_app, InterviewQASchema

# Initialize FastAPI
api = FastAPI(
    title="Interview Orchestrator API",
    description="Layer 2 API for AI Interview System",
    version="1.0.0"
)

# CORS middleware
api.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your Layer 1 domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Request/Response Models ---

class InterviewStartRequest(BaseModel):
    candidate_name: str = Field(..., description="Full name of the candidate")
    job_title: str = Field(..., description="Job title/position being interviewed for")
    session_id: Optional[str] = Field(None, description="Optional session ID, will be generated if not provided")

class InterviewStartResponse(BaseModel):
    session_id: str
    message: str

class InterviewAnswerRequest(BaseModel):
    session_id: str = Field(..., description="Session ID from start endpoint")
    question_order: int = Field(..., description="Order/number of the question (1-indexed)")
    question: str = Field(..., description="The question asked")
    answer: str = Field(..., description="The candidate's answer")

class InterviewAnswerResponse(BaseModel):
    status: str
    message: str

class InterviewEndRequest(BaseModel):
    session_id: str = Field(..., description="Session ID from start endpoint")

class InterviewEndResponse(BaseModel):
    session_id: str
    candidate_name: str
    status: str
    message: str
    report: Optional[str] = None

# --- API Endpoints ---

@api.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "Interview Orchestrator API"}

@api.post("/interview/start", response_model=InterviewStartResponse)
async def start_interview(request: InterviewStartRequest):
    """
    Initialize a new interview session.
    Returns a session_id that must be used for all subsequent requests.
    """
    try:
        session_id = request.session_id or str(uuid.uuid4())
        
        # Initialize the session in the graph
        config = {"configurable": {"thread_id": session_id}}
        
        # We don't actually invoke the graph yet, just return the session ID
        # The graph will be invoked when the first answer is submitted
        
        return InterviewStartResponse(
            session_id=session_id,
            message=f"Interview session started for {request.candidate_name} - {request.job_title}"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start interview: {str(e)}")

@api.post("/interview/answer", response_model=InterviewAnswerResponse)
async def submit_answer(request: InterviewAnswerRequest):
    """
    Submit a question and answer during the interview.
    This endpoint should be called for each Q&A pair.
    """
    try:
        config = {"configurable": {"thread_id": request.session_id}}
        
        # Create Q&A schema
        qa = InterviewQASchema(
            QuestionOrder=request.question_order,
            Question=request.question,
            Answer=request.answer
        )
        
        # Get the current state to extract candidate info if this is the first call
        # For simplicity, we'll require the candidate info to be stored separately
        # or passed with each request. For now, we'll use placeholder values.
        # In production, you might want to store this in the session state.
        
        # Invoke the graph
        graph_app.invoke({
            "interview": [qa],
            "is_complete": False
        }, config=config)
        
        return InterviewAnswerResponse(
            status="ok",
            message=f"Answer {request.question_order} recorded successfully"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to submit answer: {str(e)}")

@api.post("/interview/end", response_model=InterviewEndResponse)
async def end_interview(request: InterviewEndRequest):
    """
    Finalize the interview and get the evaluation results.
    This triggers the scoring, report generation, and sheet writing.
    """
    try:
        config = {"configurable": {"thread_id": request.session_id}}
        
        # Invoke the graph with end flag
        result = graph_app.invoke({
            "is_complete": True
        }, config=config)
        
        return InterviewEndResponse(
            session_id=request.session_id,
            candidate_name=result.get("candidate_name", "Unknown"),
            status=result.get("final_status", "Unknown"),
            message=f"New Candidate\nName: {result.get('candidate_name', 'Unknown')}\nStatus: {result.get('final_status', 'Unknown')}",
            report=result.get("final_report")
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to end interview: {str(e)}")

# --- Alternative: Single Endpoint for Simplified Integration ---

class InterviewRequest(BaseModel):
    session_id: str = Field(..., description="Session ID for this interview")
    candidate_name: str = Field(..., description="Full name of the candidate")
    job_title: str = Field(..., description="Job title/position")
    question: Optional[str] = Field(None, description="Current question (omit if ending)")
    answer: Optional[str] = Field(None, description="Current answer (omit if ending)")
    question_order: Optional[int] = Field(None, description="Question number (omit if ending)")
    end: bool = Field(False, description="Set to true to finalize the interview")

class InterviewResponse(BaseModel):
    status: str
    message: str
    session_id: str
    final_status: Optional[str] = None
    report: Optional[str] = None

@api.post("/interview", response_model=InterviewResponse)
async def process_interview(request: InterviewRequest):
    """
    Unified endpoint for the entire interview flow.
    - Send Q&A with end=false to submit answers
    - Send with end=true to finalize and get results
    """
    try:
        config = {"configurable": {"thread_id": request.session_id}}
        
        if not request.end:
            # Submit Q&A
            if not request.question or not request.answer or request.question_order is None:
                raise HTTPException(status_code=400, detail="question, answer, and question_order are required when end=false")
            
            qa = InterviewQASchema(
                QuestionOrder=request.question_order,
                Question=request.question,
                Answer=request.answer
            )
            
            graph_app.invoke({
                "session_id": request.session_id,
                "candidate_name": request.candidate_name,
                "job_title": request.job_title,
                "interview": [qa],
                "is_complete": False
            }, config=config)
            
            return InterviewResponse(
                status="ok",
                message=f"Answer {request.question_order} recorded",
                session_id=request.session_id
            )
        else:
            # End interview
            result = graph_app.invoke({
                "is_complete": True
            }, config=config)
            
            return InterviewResponse(
                status="completed",
                message=f"Interview completed for {request.candidate_name}",
                session_id=request.session_id,
                final_status=result.get("final_status", "Unknown"),
                report=result.get("final_report")
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process interview: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(api, host="0.0.0.0", port=port)

# Vercel serverless handler
app = api
