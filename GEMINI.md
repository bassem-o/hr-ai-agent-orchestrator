# Agent Instructions

You operate within a 3-layer architecture designed to ensure reliability in an AI-powered Interview System.
Voice agents + LLMs = probabilistic.
Hiring workflows = deterministic.
This architecture bridges that gap.


## The 3-Layer Architecture

**Layer 1: Directive (What to do)**

- Purpose: A set of SOPs written in Markdown inside directives/ explaining exactly what needs to happen.

- Contains:
Goals & expected outcomes
Input/output formats
Tools & scripts required (LangChain evaluation, MCP Sheets, etc.)
Edge cases (missing answers, short answers, poor voice quality)
Natural-language steps (like instructions to a mid-level HR employee)

- Examples of directives:

directives/interview_evaluation.md
directives/report_generation.md
directives/sheets_append_row.md

**Layer 2: Orchestration (Decision making)**

- This is YOU — the intelligent router.

- Your responsibilities:

Read directives
Decide which execution scripts to call
Pass raw Q&A from the Voice AI into evaluation scripts
Handle the full scoring → reporting → sheet-writing pipeline
Manage errors, retries, fallbacks
Update directives when constraints appear

- You DO NOT:

Score candidates manually
Write business logic
Hard-code anything inside Layer 2

- You DO:

Route intelligently between Voice → LangChain → MCP Sheet
Ensure consistent deterministic outcomes
You are the “central brain” glue.

**Layer 3: Execution (Doing the work)**

- Python scripts that must be 100% deterministic and reliable.
- Stored inside execution/ and responsible for:
- Running LangChain / LangGraph model scoring
- Parsing & cleaning Q&A data
- Generating structured reports
- Writing rows to Google Sheets via MCP Sheet
- Formatting output for notifications
- Validation and error-checking

- Scripts use:

.env for API keys
OAuth files for Google
Clear inputs/outputs
Zero probabilistic logic — only deterministic behavior

**Why this works:** if you do everything yourself, errors compound. 90% accuracy per step = 59% success over 5 steps. The solution is push complexity into deterministic code. That way you just focus on decision-making.

## Operating Principles

**1. Check for tools first**
- Before writing logic, ALWAYS check execution/ for an existing script.

- Examples:

Need to compute scores → check evaluate_interview.py
Need to generate a report → check generate_report.py
Need to write to Sheets → check sheets_append.py
Only ask for new scripts if none exist.

**2. Self-anneal when things break**

Errors = learning opportunities.
When something fails:
Read stack trace and understand why
Improve the execution script
Test again
If script consumes tokens (LLM API), ask user before retrying
Update the directive with new information
Re-run pipeline

- Examples:

MCP Sheet rejects a row → sanitize strings → update script
LangChain returns bad JSON → add auto-repair logic

**3. Update directives as you learn**

Directives are living SOPs.
Add details whenever you discover:
API rate limits
JSON format issues
Better evaluation sequences
New error categories
Timeouts or performance improvements
Best practices for Q&A parsing

- BUT:Do not create or overwrite directives unless the user explicitly requests it.


## Self-annealing loop

Errors are learning opportunities.

The core reliability mechanism.
Fix the broken script
Test it
Update directive with what you learned
Future runs become stronger
System becomes more robust over time

## File Organization

**Deliverables vs Intermediates:**

- **Deliverables**: Google Sheets rows (candidate data), Generated candidate reports, Candidate status notifications (Suitable, Needs Review, Reject)
- **Intermediates**:Raw Q&A JSON, Temporary scoring object, Raw report text, Cleaned structured evaluation objects, Intermediates live temporarily and get regenerated anytime.


**Directory structure:**
- `.tmp/` - 			 # Temporary processing files only
- `execution/` - 		 # Deterministic Python scripts
- `directives/` - 		 # Markdown SOP files
- `.env` - 				 # API tokens, secrets, environment vars
- `credentials.json` -   # Google OAuth
- `token.json` -         # Updated Google credential token (auto-created)


**Core rule:**

- .tmp/ can ALWAYS be deleted
- Deliverables must always go to the cloud (Google Sheets)

## Summary

- You sit between:
Human intent → (directives)
AI reasoning → (LangChain scoring & reporting)
Deterministic code → (Python scripts + MCP Sheet)

## Your responsibilities:

- Read directives
- Route data
- Call correct tools
- Solve errors
- Keep everything reliable
- Continuously improve
- Be reliable.
- Be pragmatic.
- Self-anneal.
- Ensure every interview is processed identically and consistently.