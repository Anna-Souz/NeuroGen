"""Research API routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from typing import Dict, Any
from orchestrator import Orchestrator
from api.schemas import (
    QueryRequest,
    QueryResponse,
    ErrorResponse,
    HealthResponse
)
from api.dependencies import get_orchestrator_from_env
from api.services.research_service import ResearchService

router = APIRouter(prefix="/api/v1", tags=["research"])


@router.post(
    "/query",
    response_model=Dict[str, Any],
    status_code=status.HTTP_200_OK,
    summary="Process Research Query",
    description="Process a research query through the complete NeuroGen AI pipeline",
    responses={
        200: {"description": "Query processed successfully"},
        400: {"model": ErrorResponse, "description": "Invalid request"},
        500: {"model": ErrorResponse, "description": "Internal server error"}
    }
)
async def process_query(
    request: QueryRequest,
    orchestrator: Orchestrator = Depends(get_orchestrator_from_env)
) -> Dict[str, Any]:
    """
    Process a research query through all agents.
    
    - **query**: Research question or topic
    - **verbose**: Whether to include verbose output in response
    
    Returns complete research results including:
    - Retrieved papers from all sources
    - Synthesized mini-paper
    - Reflection and improvements
    - Ranking scores
    - Evaluation metrics
    - Top ranked papers
    """
    try:
        service = ResearchService(orchestrator)
        result = service.process_query(request)
        
        # Return result as-is (orchestrator returns dict)
        # FastAPI will serialize it automatically
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid request: {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing query: {str(e)}"
        )


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Health Check",
    description="Check system health and agent initialization status"
)
async def health_check(
    orchestrator: Orchestrator = Depends(get_orchestrator_from_env)
) -> HealthResponse:
    """
    Health check endpoint.
    
    Returns system status and agent initialization state.
    """
    try:
        service = ResearchService(orchestrator)
        status_data = service.get_health_status()
        
        return HealthResponse(**status_data)
    except Exception as e:
        # If orchestrator fails, system is not healthy
        return HealthResponse(
            status="unhealthy",
            agents_initialized=False
        )

