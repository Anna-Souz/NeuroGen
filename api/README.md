# NeuroGen AI Research System - FastAPI API

Clean FastAPI implementation of the NeuroGen AI Research System.

## Architecture

```
api/
├── main.py              # FastAPI application entry point
├── schemas.py           # Pydantic models for request/response
├── dependencies.py      # Dependency injection (orchestrator)
├── routers/            # API route handlers
│   └── research.py     # Research endpoints
└── services/           # Service layer wrapping orchestrator
    └── research_service.py
```

## Clean Code Principles

1. **Separation of Concerns**: Routers handle HTTP, services handle business logic
2. **Dependency Injection**: Orchestrator injected via FastAPI dependencies
3. **Type Safety**: Pydantic schemas for all request/response models
4. **No Logic Changes**: Service layer wraps orchestrator without modifying existing logic
5. **Error Handling**: Proper HTTP status codes and error responses
6. **API Documentation**: Auto-generated OpenAPI/Swagger docs

## Running the API

```bash
# Install dependencies
pip install -r requirements.txt

# Run with uvicorn
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000

# Or use the main file directly
python -m api.main
```

## API Endpoints

### POST `/api/v1/query`
Process a research query through the complete pipeline.

**Request:**
```json
{
  "query": "What is artificial intelligence?",
  "verbose": false
}
```

**Response:**
Complete research results including:
- Retrieved papers from all sources
- Synthesized mini-paper
- Reflection and improvements
- Ranking scores
- Evaluation metrics
- Top ranked papers

### GET `/api/v1/health`
Health check endpoint to verify system status.

## API Documentation

Once running, access:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Environment Variables

Required environment variables (same as CLI):
- `GROQ_API_KEY`: Groq API key for LLM
- `SERPAPI_API_KEY`: SerpAPI key for Google Scholar (optional)

## Notes

- All existing orchestrator logic remains unchanged
- Service layer provides clean abstraction
- Type-safe with Pydantic models
- Full OpenAPI documentation
- CORS enabled (configure for production)

