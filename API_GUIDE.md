# NeuroGen AI Research System - FastAPI API Guide

## 🚀 Quick Start

### Installation

```bash
# Install dependencies
pip install -r requirements.txt
```

### Running the API

```bash
# Option 1: Using the convenience script
python run_api.py

# Option 2: Using uvicorn directly
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000

# Option 3: Using Python module
python -m api.main
```

The API will be available at: **http://localhost:8000**

## 📚 API Documentation

Once running, access interactive documentation:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🔌 API Endpoints

### POST `/api/v1/query`

Process a research query through the complete NeuroGen AI pipeline.

**Request:**
```json
{
  "query": "What is artificial intelligence?",
  "verbose": false
}
```

**Response:**
Returns complete research results including:
- `query`: Original query text
- `query_id`: Database query ID
- `proximity`: Context from similar past queries
- `generation`: Retrieved papers and synthesized paper
- `reflection`: Review and improvements
- `ranking`: Relevance scores for papers
- `evaluation`: Performance metrics
- `top_papers`: Top 10 ranked papers

**Example using curl:**
```bash
curl -X POST "http://localhost:8000/api/v1/query" \
  -H "Content-Type: application/json" \
  -d '{"query": "What is machine learning?", "verbose": false}'
```

**Example using Python:**
```python
import requests

response = requests.post(
    "http://localhost:8000/api/v1/query",
    json={
        "query": "What is machine learning?",
        "verbose": False
    }
)

result = response.json()
print(result["generation"]["synthesized_paper"]["title"])
```

### GET `/api/v1/health`

Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "agents_initialized": true,
  "timestamp": "2024-01-01T12:00:00"
}
```

## 🏗️ Architecture

The FastAPI implementation follows clean code principles:

```
api/
├── main.py                    # FastAPI app entry point
├── schemas.py                 # Pydantic models (request/response)
├── dependencies.py            # Dependency injection
├── routers/                   # API route handlers
│   └── research.py           # Research endpoints
├── services/                  # Service layer
│   └── research_service.py  # Wraps orchestrator logic
└── README.md                  # API documentation
```

### Key Principles

1. **No Logic Changes**: All existing orchestrator logic remains unchanged
2. **Separation of Concerns**: 
   - Routers handle HTTP
   - Services handle business logic
   - Schemas define data models
3. **Dependency Injection**: Orchestrator injected via FastAPI dependencies
4. **Type Safety**: Pydantic schemas for validation
5. **Error Handling**: Proper HTTP status codes

## 🔐 Environment Variables

Required (same as CLI):
- `GROQ_API_KEY`: Groq API key for LLM (required)
- `SERPAPI_API_KEY`: SerpAPI key for Google Scholar (optional)

Set in `.env` file or environment:
```bash
export GROQ_API_KEY="your-key-here"
export SERPAPI_API_KEY="your-key-here"
```

## 📝 Notes

- **All existing logic preserved**: The service layer wraps the orchestrator without modifications
- **Flexible response format**: Returns orchestrator dict as-is for maximum compatibility
- **CORS enabled**: Configure `allow_origins` in `api/main.py` for production
- **Auto-documentation**: OpenAPI/Swagger docs auto-generated from code
- **Production ready**: Use a production ASGI server like Gunicorn with uvicorn workers

## 🐛 Troubleshooting

### Import Errors
```bash
# Make sure you're in the project root
cd /path/to/neurogen
python -m api.main
```

### Missing API Keys
```bash
# Check environment variables
echo $GROQ_API_KEY
# If empty, set in .env file or export
```

### Port Already in Use
```bash
# Use different port
uvicorn api.main:app --port 8001
```

## 🔄 Comparison with CLI

The API provides the same functionality as the CLI (`main.py`):

| Feature | CLI | API |
|---------|-----|-----|
| Process query | ✅ | ✅ |
| Get papers | ✅ | ✅ |
| Synthesize paper | ✅ | ✅ |
| Ranking & evaluation | ✅ | ✅ |
| Interactive mode | ✅ | ❌ (use API calls) |
| Health check | ❌ | ✅ |


