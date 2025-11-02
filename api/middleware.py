"""Custom middleware for FastAPI."""
from fastapi import Request
from fastapi.responses import JSONResponse
import logging

logger = logging.getLogger(__name__)


async def catch_exceptions_middleware(request: Request, call_next):
    """Catch all exceptions and return proper JSON responses."""
    try:
        response = await call_next(request)
        return response
    except Exception as e:
        logger.error(f"Unhandled exception: {e}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={
                "error": "Internal server error",
                "detail": str(e),
                "path": str(request.url)
            }
        )


