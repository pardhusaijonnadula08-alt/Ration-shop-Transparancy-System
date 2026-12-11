"""Health check endpoints for verifying API and MySQL readiness."""

from fastapi import APIRouter, HTTPException, status

from app.core.config import get_settings
from app.db.session import check_database_connection

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("", summary="Check API server health")
def api_health() -> dict[str, str]:
    """Return service metadata confirming the FastAPI server is running."""
    settings = get_settings()
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.APP_ENV,
    }


@router.get("/db", summary="Check live MySQL database connectivity")
def database_health() -> dict[str, str]:
    """Ping the configured MySQL database using SELECT 1."""
    settings = get_settings()
    connected, message = check_database_connection()
    if not connected:
        detail = message if settings.DEBUG else "Database connection failed"
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail,
        )

    return {
        "status": "ok",
        "database": "connected",
        "database_name": settings.DB_NAME,
    }
