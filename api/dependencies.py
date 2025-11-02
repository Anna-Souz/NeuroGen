"""Dependency injection for FastAPI."""
import os
from functools import lru_cache
from typing import Optional
from dotenv import load_dotenv
from orchestrator import Orchestrator

# Load environment variables
load_dotenv()


@lru_cache()
def get_orchestrator(
    serpapi_key: Optional[str] = None,
    groq_key: Optional[str] = None,
    config_path: Optional[str] = None,
    db_path: Optional[str] = None
) -> Orchestrator:
    """
    Create and cache orchestrator instance.
    Uses environment variables if keys not provided.
    """
    # Use function parameters if provided, otherwise fall back to environment variables
    serpapi = serpapi_key if serpapi_key is not None else os.getenv("SERPAPI_API_KEY", "")
    groq = groq_key if groq_key is not None else os.getenv("GROQ_API_KEY", "")
    
    # Use environment variables or defaults for paths
    config = config_path if config_path is not None else os.getenv("CONFIG_PATH", "config.json")
    db = db_path if db_path is not None else os.getenv("DB_PATH", "neurogen.db")
    
    return Orchestrator(
        serpapi_key=serpapi,
        groq_key=groq,
        config_path=config,
        db_path=db
    )


def get_orchestrator_from_env() -> Orchestrator:
    """Get orchestrator instance using environment variables."""
    return get_orchestrator()

