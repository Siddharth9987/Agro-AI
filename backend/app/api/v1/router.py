from fastapi import APIRouter

from app.api.v1 import auth, dashboard, field_trials, forecasting, health, incidents, regulatory

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(dashboard.router)
api_router.include_router(regulatory.router)
api_router.include_router(forecasting.router)
api_router.include_router(field_trials.router)
api_router.include_router(incidents.router)
