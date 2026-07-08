"""Health check endpoint."""

from fastapi import APIRouter

from ..config import settings

router = APIRouter()


@router.get("/api/health")
async def health_check() -> dict:
    """Liveness check endpoint.

    Returns server status and whether the mock pipeline is active.
    """
    return {
        "status": "healthy",
        "mock_mode": settings.use_mock,
        "version": "1.0.0",
    }
