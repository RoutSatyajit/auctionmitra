"""Health check endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.core.config import get_settings

router = APIRouter(prefix="/health", tags=["health"])
settings = get_settings()


@router.get("", summary="Health check")
async def health_check() -> dict:
    """Basic health check endpoint."""
    return {
        "status": "healthy",
        "service": "auctionmitra-backend",
        "environment": settings.ENVIRONMENT,
        "version": "0.1.0",
    }


@router.get("/db", summary="Database health check")
async def health_check_db(db: AsyncSession = Depends(get_db)) -> dict:
    """Database connectivity health check."""
    try:
        result = await db.execute(text("SELECT 1"))
        result.scalar()
        return {
            "status": "healthy",
            "database": "connected",
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "database": "disconnected",
            "error": str(e),
        }


@router.get("/ready", summary="Readiness check")
async def readiness_check(db: AsyncSession = Depends(get_db)) -> dict:
    """Readiness check for Kubernetes/load balancers."""
    try:
        await db.execute(text("SELECT 1"))
        return {
            "status": "ready",
            "checks": {
                "database": "ok",
            },
        }
    except Exception as e:
        return {
            "status": "not ready",
            "checks": {
                "database": f"failed: {e}",
            },
        }