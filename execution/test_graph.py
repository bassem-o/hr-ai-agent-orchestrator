import uuid
from execution.interview_graph import app, InterviewQASchema

def run_test():
    session_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": session_id}}
    
    print(f"Starting test session: {session_id}")
    
    # 1. Send Q1
    print("\n--- Sending Q1 ---")
    q1 = InterviewQASchema(QuestionOrder=1, Question="Tell me about yourself.", Answer="I am a software engineer with 5 years of experience in Python and AI.")
    input_1 = {
        "session_id": session_id,
        "candidate_name": "John Doe",
        "job_title": "Python Developer",
        "interview": [q1],
        "is_complete": False
    }
    app.invoke(input_1, config=config)
    
    # 2. Send Q2
    print("\n--- Sending Q2 ---")
    q2 = InterviewQASchema(QuestionOrder=2, Question="What is your experience with LangGraph?", Answer="I have built several stateful agents using LangGraph and understand its node-edge architecture.")
    input_2 = {
        "interview": [q2],
        "is_complete": False
    }
    app.invoke(input_2, config=config)
    
    # 3. End Interview
    print("\n--- Ending Interview ---")
    input_end = {
        "is_complete": True
    }
    # We pass empty interview list or just the flag. The state reducer handles the list.
    # But wait, our reducer is `operator.add` for the list. If we pass nothing, it adds nothing.
    # We need to make sure we don't overwrite other keys.
    # LangGraph updates are merges for dicts usually, but let's check the state definition.
    # TypedDict state in LangGraph: keys are overwritten unless annotated with Reducer.
    # In `FullInterviewState`:
    # `interview` is annotated with `operator.add`.
    # Others are NOT annotated, so they are overwritten.
    # So we must be careful not to wipe out `candidate_name` etc if we don't pass them.
    # However, `MemorySaver` persists the state.
    # When we invoke, we provide *updates*.
    # If we don't provide `candidate_name`, and it's not annotated, does it stay?
    # In standard LangGraph StateGraph (not MessageGraph), unannotated keys are overwritten by the *update* if the update contains the key.
    # If the update does NOT contain the key, it retains the old value (if using a checkpointer).
    # So we should be fine just passing `is_complete: True`.
    
    result = app.invoke(input_end, config=config)
    
    print("\n--- Final Result ---")
    print(result)

if __name__ == "__main__":
    run_test()
