import requests
import time

BASE_URL = "http://localhost:8000"

def test_health():
    """Test health check endpoint"""
    print("Testing health check...")
    response = requests.get(f"{BASE_URL}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}\n")

def test_interview_flow():
    """Test complete interview flow"""
    session_id = f"test-{int(time.time())}"
    
    print(f"Starting interview with session_id: {session_id}\n")
    
    # Q1
    print("Submitting Q1...")
    response = requests.post(f"{BASE_URL}/interview", json={
        "session_id": session_id,
        "candidate_name": "John Doe",
        "job_title": "Python Developer",
        "question": "Tell me about yourself.",
        "answer": "I am a software engineer with 5 years of experience in Python and AI.",
        "question_order": 1,
        "end": False
    })
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}\n")
    
    # Q2
    print("Submitting Q2...")
    response = requests.post(f"{BASE_URL}/interview", json={
        "session_id": session_id,
        "candidate_name": "John Doe",
        "job_title": "Python Developer",
        "question": "What is your experience with LangGraph?",
        "answer": "I have built several stateful agents using LangGraph and understand its node-edge architecture.",
        "question_order": 2,
        "end": False
    })
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}\n")
    
    # End interview
    print("Ending interview...")
    response = requests.post(f"{BASE_URL}/interview", json={
        "session_id": session_id,
        "candidate_name": "John Doe",
        "job_title": "Python Developer",
        "end": True
    })
    print(f"Status: {response.status_code}")
    result = response.json()
    print(f"Response: {result}\n")
    
    if result.get("final_status"):
        print(f"✅ Interview completed successfully!")
        print(f"Final Status: {result['final_status']}")
        print(f"Report Preview: {result.get('report', 'N/A')[:200]}...")
    else:
        print("❌ Interview did not complete properly")

if __name__ == "__main__":
    print("=" * 60)
    print("FastAPI Interview Orchestrator - Test Script")
    print("=" * 60 + "\n")
    
    try:
        test_health()
        test_interview_flow()
    except requests.exceptions.ConnectionError:
        print("❌ Error: Could not connect to the API server.")
        print("Make sure the server is running: python execution/api.py")
    except Exception as e:
        print(f"❌ Error: {e}")
