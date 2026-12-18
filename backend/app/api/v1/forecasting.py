from typing import Optional
from fastapi import APIRouter, Depends, File, Query, Response, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.schemas.forecasting import (
    ForecastGenerateRequest,
    ForecastGenerateResponse,
    ForecastingOverviewResponse,
    ImportSalesResponse,
)
from app.services import forecasting_service

router = APIRouter(prefix="/forecasting", tags=["Module 2: Demand & Inventory Forecasting"])


@router.get("/overview", response_model=ForecastingOverviewResponse)
async def get_forecasting_overview(
    product_sku: Optional[str] = Query(default=None),
    region: Optional[str] = Query(default=None),
    crop: Optional[str] = Query(default=None),
    horizon_months: int = Query(default=6, ge=1, le=12),
    current_user: dict = Depends(get_current_user),
    db: Optional[Session] = Depends(get_db),
) -> ForecastingOverviewResponse:
    return forecasting_service.get_forecasting_overview(
        db,
        product_sku=product_sku,
        region=region,
        crop=crop,
        horizon_months=horizon_months,
    )


@router.post("/generate", response_model=ForecastGenerateResponse)
async def generate_forecasts(
    payload: ForecastGenerateRequest,
    current_user: dict = Depends(require_roles("admin", "analyst")),
    db: Optional[Session] = Depends(get_db),
) -> ForecastGenerateResponse:
    return forecasting_service.generate_and_persist_forecasts(
        db,
        product_sku=payload.product_sku,
        region=payload.region,
        crop=payload.crop,
        horizon_months=payload.horizon_months,
        include_ai_explanation=payload.include_ai_explanation,
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
    )


@router.post("/import", response_model=ImportSalesResponse)
async def import_sales_data(
    file: UploadFile = File(...),
    current_user: dict = Depends(require_roles("admin", "analyst")),
    db: Optional[Session] = Depends(get_db),
) -> ImportSalesResponse:
    file_bytes = await file.read()
    return forecasting_service.import_sales_file(
        db,
        filename=file.filename or "sales.csv",
        file_bytes=file_bytes,
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
    )


@router.get("/report")
async def download_forecast_report(
    product_sku: Optional[str] = Query(default=None),
    region: Optional[str] = Query(default=None),
    crop: Optional[str] = Query(default=None),
    horizon_months: int = Query(default=6, ge=1, le=12),
    current_user: dict = Depends(get_current_user),
    db: Optional[Session] = Depends(get_db),
) -> Response:
    csv_content = forecasting_service.export_forecast_report_csv(
        db,
        product_sku=product_sku,
        region=region,
        crop=crop,
        horizon_months=horizon_months,
    )
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="agroai-demand-forecast-report.csv"'},
    )
