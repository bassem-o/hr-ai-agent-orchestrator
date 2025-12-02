import os
import json
from typing import List, Optional, Dict, Any, TypedDict, Annotated
import operator

from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field
from langchain_google_genai import ChatGoogleGenerativeAI
# from langchain_openai import ChatOpenAI # Not installed
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# --- Configuration ---
def get_llm():
    google_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    if google_key:
        os.environ["GOOGLE_API_KEY"] = google_key # Ensure langchain finds it
        # Note: gemini-3-pro-preview requires paid tier. Using gemini-2.5-flash for free tier.
        return ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0)
    # elif os.getenv("OPENAI_API_KEY"):
    #     return ChatOpenAI(model="gpt-4o", temperature=0)
    else:
        raise ValueError("No API key found for Google (GEMINI_API_KEY).")

# --- Data Structures (Pydantic) ---

class InterviewQASchema(BaseModel):
    QuestionOrder: int
    Question: str
    Answer: str

class FullInterviewState(TypedDict):
    session_id: str
    candidate_name: str
    job_title: str
    interview: Annotated[List[InterviewQASchema], operator.add]
    is_complete: bool
    # Internal state for passing data between nodes
    scoring_output: Optional[Dict[str, Any]]
    final_report: Optional[str]
    final_status: Optional[str]

class PerQuestionResult(BaseModel):
    questionNumber: int
    score: int = Field(..., ge=1, le=5)
    reason: str
    impact: str
    summary_notes: str

class ScoringOutputSchema(BaseModel):
    perQuestionResults: List[PerQuestionResult]
    cumulativeScore: int = Field(..., ge=0, le=100)
    status: str # "Accept", "Reject", "Needs Review"
    status_reason: str
    skills: List[str]
    summary_notes: List[str]
    report_text: str

# --- Prompts ---

SCORING_PROMPT_TEXT = """You are an AI Interview Evaluation Engine.
You will receive a full interview timeline: a list of questions and candidate answers.
You must generate a consistent, objective evaluation.

Your output MUST be valid JSON with the following structure:

{
"perQuestionResults": [
{
"questionNumber": <int>,
"score": <1-5>,
"reason": "<why this score>",
"impact": "<how this affects final recommendation>",
"summary_notes": "<strengths & weaknesses>"
}
],
"cumulativeScore": <0-100>,
"status": "<Accept | Needs Review | Reject>",
"status_reason": "<concise reason>",
"skills": ["list of extracted skills"],
"summary_notes": ["global strengths", "global weaknesses"],
"report_text": "<formatted readable report>"
}

Scoring Rules:

1 = very weak or off-topic

3 = average

5 = excellent, complete, specific

Penalize vague or generic answers

Reward concrete examples, tools, and real experience

Make the evaluation strict and highly consistent."""

REPORT_PROMPT_TEXT = """Generate a clean, structured, readable report based on the interview scoring.
The tone must be professional and concise.

Format:

===============================
Candidate Report

Name: {candidate_name}
Job Title: {job_title}
Fit Score: {cumulativeScore}%
Status: {status}
Reason: {status_reason}

Key Skills Identified

{skills}

Overall Summary Notes

{summary_notes}

Question-by-Question Analysis

For each question:
Q{n}:
Score: X/5
Reason: …
Impact: …
Notes: …

===============================
End of Report
"""

# --- Tools ---

def write_to_google_sheet(payload: Dict[str, Any]):
    """
    Simulates writing to Google Sheets via MCP.
    In a real scenario, this would call the actual MCP tool.
    """
    print(f"\n[MCP Tool Call] Writing to Google Sheet:\n{json.dumps(payload, indent=2)}")
    # Here you would integrate with the actual MCP client if available
    return "Success"

# --- Nodes ---

def collect_answers_node(state: FullInterviewState):
    """
    Appends new Q&A to the interview list.
    Note: The 'interview' field is annotated with operator.add, so returning a list appends it.
    However, since we receive the full state, we need to be careful.
    If the input to the graph is just the *new* Q&A, we return just that.
    But LangGraph state updates are usually partial.
    Let's assume the input to the graph provides the *new* item to be added.
    Wait, the user spec says: "Append {question, answer, order} to memory store".
    
    If we are calling this node, we expect the input state to contain the *latest* Q&A
    that needs to be added. But `FullInterviewState` has the full list.
    
    Actually, for the graph execution, we will pass the *delta* or the *new* info.
    But `FullInterviewState` is the *accumulated* state.
    
    Let's adjust: The input to the graph run will be a dict with keys matching FullInterviewState.
    If 'interview' is passed, it will be appended.
    
    So this node might just be a pass-through or simple acknowledgement if the state update happens automatically via the reducer.
    But to be explicit and follow the spec "Return simple acknowledgment", we can return a value.
    However, nodes in LangGraph return state updates.
    
    If the user sends:
    inputs = {"interview": [new_qa], "is_complete": False, ...}
    The reducer adds `new_qa` to `state["interview"]`.
    
    So this node effectively just confirms.
    """
    # The state is already updated by the reducer before entering the node (if inputs were passed to graph)
    # Or we return the update here.
    # Let's assume the input to the graph *is* the update.
    # So we don't need to do much here other than maybe logging or validation.
    
    # We return an empty dict to signal no *further* state change from this node itself,
    # assuming the input was merged.
    # OR, if we want to be safe, we can assume the input might be in a separate key and we move it.
    # But sticking to the standard pattern:
    return {} 

def scoring_node(state: FullInterviewState):
    """
    Triggered when is_complete = True.
    Scoring all answers.
    """
    print("--- Scoring Node ---")
    llm = get_llm()
    
    # Prepare the transcript
    transcript = ""
    for qa in state["interview"]:
        transcript += f"Q{qa.QuestionOrder}: {qa.Question}\nA: {qa.Answer}\n\n"
        
    # Call LLM
    messages = [
        SystemMessage(content=SCORING_PROMPT_TEXT),
        HumanMessage(content=f"Candidate: {state['candidate_name']}\nJob: {state['job_title']}\n\nTranscript:\n{transcript}")
    ]
    
    # We want structured output.
    structured_llm = llm.with_structured_output(ScoringOutputSchema)
    response = structured_llm.invoke(messages)
    
    return {"scoring_output": response.dict()}

def report_node(state: FullInterviewState):
    """
    Generates a clean, readable formatted report string.
    """
    print("--- Report Node ---")
    scoring_data = state["scoring_output"]
    
    # We can use the LLM to generate the report as per the prompt, 
    # OR we can just format it using python f-strings since the prompt is a template.
    # The prompt says "Use this to transform scoring + Q/A into a professional report".
    # And it gives a format.
    # The ScoringNode *already* produces "report_text" as part of its schema!
    # "report_text": "<formatted readable report>"
    
    # However, the user spec says:
    # "3. ReportNode: Takes scoring output and Q/A timeline. Generates a clean, readable formatted report string."
    # AND "Use this [REPORT_GENERATION_PROMPT] to transform scoring + Q/A into a professional report"
    
    # It seems redundant if the ScoringNode already produces `report_text`.
    # But let's follow the instructions. Maybe the ScoringNode's `report_text` is raw or we want to enforce the specific format in a separate step.
    # actually, the Scoring Prompt *includes* "report_text" in the JSON.
    # But the Report Node has a specific prompt.
    # Let's use the LLM again to ensure high quality formatting if requested, 
    # OR just format the data if the ScoringNode output is sufficient.
    
    # Let's use the LLM to strictly follow the "REPORT GENERATION PROMPT".
    llm = get_llm()
    
    # Construct the prompt with variables filled
    # Note: The prompt has {{candidate_name}} etc.
    
    # We need to pass the scoring details to the LLM so it can fill the "Question-by-Question Analysis".
    
    scoring_json = json.dumps(scoring_data, indent=2)
    
    prompt = REPORT_PROMPT_TEXT.format(
        candidate_name=state["candidate_name"],
        job_title=state["job_title"],
        cumulativeScore=scoring_data["cumulativeScore"],
        status=scoring_data["status"],
        status_reason=scoring_data["status_reason"],
        skills=", ".join(scoring_data["skills"]),
        summary_notes="\n".join(scoring_data["summary_notes"]),
        n="{n}" # Keep literal for the LLM to fill? No, the prompt is for the LLM.
    )
    
    # Actually, the prompt provided is a *template* for the LLM to follow, or a prompt *to* the LLM?
    # "Use this to transform scoring + Q/A into a professional report... Format: ..."
    
    # Let's send the data and the instructions to the LLM.
    messages = [
        SystemMessage(content="You are a report generator. " + REPORT_PROMPT_TEXT.replace("{", "{{").replace("}", "}}").replace("{{candidate_name}}", "{candidate_name}")), # Escape braces for python format, then unescape for LLM
        HumanMessage(content=f"Candidate Details:\nName: {state['candidate_name']}\nJob: {state['job_title']}\n\nScoring Data:\n{scoring_json}\n\nPlease generate the report.")
    ]
    
    # Wait, the prompt has placeholders like {{candidate_name}}. 
    # I should probably just fill them in Python if I have the data, but the "Question-by-Question Analysis" needs iteration.
    # Let's let the LLM do the heavy lifting of formatting the Q-by-Q analysis from the JSON.
    
    final_prompt = REPORT_PROMPT_TEXT # We pass the raw template as instruction
    
    messages = [
        SystemMessage(content=f"Generate a report following this format strictly:\n\n{final_prompt}"),
        HumanMessage(content=f"Data:\n{scoring_json}")
    ]
    
    response = llm.invoke(messages)
    report_text = response.content
    
    return {"final_report": report_text, "final_status": scoring_data["status"]}

def sheet_writer_node(state: FullInterviewState):
    """
    Formats the data and calls the Google Sheets tool.
    """
    print("--- Sheet Writer Node ---")
    scoring_data = state["scoring_output"]
    report = state["final_report"]
    
    payload = {
        "Name": state["candidate_name"],
        "Score": f"{scoring_data['cumulativeScore']}%",
        "Status": scoring_data["status"],
        "Reason": scoring_data["status_reason"],
        "Report": report,
        "Note": "; ".join(scoring_data["summary_notes"])
    }
    
    write_to_google_sheet(payload)
    return {}

def output_node(state: FullInterviewState):
    """
    Returns a simple text message back to Layer 1.
    """
    print("--- Output Node ---")
    # This node doesn't update state, but in a real API it would yield the response.
    # For the graph, we can just print or return a value that can be accessed.
    
    message = f"New Candidate\nName: {state['candidate_name']}\nStatus: {state['final_status']}"
    print(message)
    return {}

# --- Graph Definition ---

def route_step(state: FullInterviewState):
    if state["is_complete"]:
        return "scoring_node"
    return END

workflow = StateGraph(FullInterviewState)

workflow.add_node("collect_answers_node", collect_answers_node)
workflow.add_node("scoring_node", scoring_node)
workflow.add_node("report_node", report_node)
workflow.add_node("sheet_writer_node", sheet_writer_node)
workflow.add_node("output_node", output_node)

# Entry point
workflow.set_entry_point("collect_answers_node")

# Conditional edge from collect_answers
workflow.add_conditional_edges(
    "collect_answers_node",
    route_step,
    {
        "scoring_node": "scoring_node",
        END: END
    }
)

# Linear flow after scoring
workflow.add_edge("scoring_node", "report_node")
workflow.add_edge("report_node", "sheet_writer_node")
workflow.add_edge("sheet_writer_node", "output_node")
workflow.add_edge("output_node", END)

# Persistence
from langgraph.checkpoint.postgres import PostgresSaver
from psycopg_pool import ConnectionPool

db_uri = os.getenv("DB_CONNECTION_STRING")
if db_uri:
    # Use Postgres
    connection_kwargs = {
        "autocommit": True,
        "prepare_threshold": 0,
    }
    pool = ConnectionPool(
        conninfo=db_uri,
        max_size=20,
        kwargs=connection_kwargs,
    )
    checkpointer = PostgresSaver(pool)
    # Note: For async graph, we should use AsyncPostgresSaver, but this is a sync graph definition.
    # If we want async, we need to change everything to async def.
    # Given the current sync implementation, we use sync PostgresSaver.
    checkpointer.setup()
else:
    checkpointer = MemorySaver()

app = workflow.compile(checkpointer=checkpointer)

if __name__ == "__main__":
    # Simple local test if run directly
    print("Graph compiled successfully.")
