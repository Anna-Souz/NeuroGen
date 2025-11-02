"""Service layer for research operations - wraps orchestrator without changing logic."""
from typing import Dict, Any
from orchestrator import Orchestrator
from api.schemas import QueryRequest, QueryResponse


class ResearchService:
    """Service layer that wraps orchestrator logic."""
    
    def __init__(self, orchestrator: Orchestrator):
        """
        Initialize service with orchestrator.
        
        Args:
            orchestrator: Orchestrator instance
        """
        self.orchestrator = orchestrator
    
    def process_query(self, request: QueryRequest) -> Dict[str, Any]:
        """
        Process a research query using the orchestrator.
        
        Args:
            request: Query request with query text and verbose flag
            
        Returns:
            Complete query result from orchestrator
        """
        # Use orchestrator's existing logic - no changes
        result = self.orchestrator.run_query(
            query=request.query,
            verbose=request.verbose
        )
        return result
    
    def get_health_status(self) -> Dict[str, Any]:
        """
        Get health status of the system.
        
        Returns:
            Health status dictionary
        """
        return {
            "status": "healthy",
            "agents_initialized": True,
            "orchestrator": "initialized"
        }

