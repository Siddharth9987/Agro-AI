from fastapi import APIRouter

from app.core.config import get_settings
from app.core.database import check_database_health, get_storage_health
from app.services.qwen_client import check_ai_health

router = APIRouter(tags=["Health"])
settings = get_settings()


@router.get("/health")
async def health_check() -> dict:
    db_status = check_database_health()
    storage_status = get_storage_health()
    ai_status = check_ai_health()
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "database": db_status,
        "storage": storage_status,
        "ai_inference": ai_status,
    }


@router.get("/health/ai")
async def ai_health_check() -> dict:
    return check_ai_health()
