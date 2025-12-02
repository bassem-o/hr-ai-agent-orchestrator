# Interview Orchestrator API

AI-powered interview system built with LangGraph and FastAPI. This is Layer 2 of a 3-layer architecture that processes interview Q&A, evaluates candidates, and generates structured reports.

## Features

- 🤖 **LangGraph State Machine**: Stateful interview workflow with persistent sessions
- 🚀 **FastAPI REST API**: HTTP endpoints for easy integration with voice agents
- 📊 **Automated Evaluation**: AI-powered candidate scoring and analysis
- 📝 **Report Generation**: Structured evaluation reports with recommendations
- 💾 **Supabase Integration**: PostgreSQL persistence for interview sessions
- 🔄 **Real-time Processing**: Streaming Q&A submission and final evaluation

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Environment Variables

Create `.env` file:
```bash
GEMINI_API_KEY=your_api_key_here
DB_CONNECTION_STRING=postgresql://user:pass@host:5432/dbname  # Optional
```

### 3. Run the API

```bash
python execution/api.py
```

API will be available at `http://localhost:8000`

### 4. Test the API

```bash
python test_api.py
```

## Documentation

- **API Documentation**: See [API_DOCUMENTATION.md](API_DOCUMENTATION.md)
- **Deployment Guide**: See [DEPLOYMENT.md](DEPLOYMENT.md)
- **Architecture**: 3-layer system (Voice Agent → LangGraph Orchestrator → Supabase)

## API Endpoints

- `GET /health` - Health check
- `POST /interview` - Submit Q&A and finalize interview
- `GET /docs` - Interactive API documentation (Swagger UI)

## Deployment

Deploy to Railway, Render, or Google Cloud Run. See [DEPLOYMENT.md](DEPLOYMENT.md) for detailed instructions.

## Tech Stack

- **LangChain/LangGraph**: Stateful agent orchestration
- **FastAPI**: Modern Python web framework
- **Gemini 2.5 Flash**: LLM for evaluation
- **Supabase/PostgreSQL**: Database and persistence
- **Pydantic**: Data validation

## License

MIT
