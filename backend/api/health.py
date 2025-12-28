"""Health check endpoints."""

from datetime import datetime

from fastapi import APIRouter

from core.logging import get_logger
from core.schemas import HealthResponse
from rag.vector_store import get_vector_store

logger = get_logger(__name__)
router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """
    Check the health of the service and its dependencies.

    Returns:
    - Service status
    - Version information
    - Timestamp
    - Dependency health status
    """
    dependencies = {}

    # Check vector store
    try:
        vector_store = get_vector_store()
        is_healthy = await vector_store.health_check()
        dependencies["vector_store"] = "healthy" if is_healthy else "unhealthy"
    except Exception as e:
        logger.error("Vector store health check failed", error=str(e))
        dependencies["vector_store"] = "unhealthy"

    # Determine overall status
    overall_status = "healthy" if all(
        status == "healthy" for status in dependencies.values()
    ) else "unhealthy"

    return HealthResponse(
        status=overall_status,
        version="0.1.0",
        timestamp=datetime.utcnow(),
        dependencies=dependencies,
    )


@router.get("/health/ready")
async def readiness_check() -> dict[str, str]:
    """
    Readiness check for Kubernetes/orchestration platforms.

    Returns a simple status indicating if the service is ready to accept requests.
    """
    try:
        vector_store = get_vector_store()
        is_ready = await vector_store.health_check()

        if is_ready:
            return {"status": "ready"}
        else:
            return {"status": "not_ready"}

    except Exception as e:
        logger.error("Readiness check failed", error=str(e))
        return {"status": "not_ready"}


@router.get("/health/live")
async def liveness_check() -> dict[str, str]:
    """
    Liveness check for Kubernetes/orchestration platforms.

    Returns a simple status indicating if the service is alive.
    """
    return {"status": "alive"}
