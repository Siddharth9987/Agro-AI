from typing import List, Optional
from pydantic import BaseModel, Field


class ForecastSeriesPoint(BaseModel):
    period: str  # YYYY-MM
    season: str
    data_type: str  # "actual" | "predicted"
    actual_volume_mt: Optional[float] = None
    predicted_volume_mt: Optional[float] = None
    lower_bound_mt: Optional[float] = None
    upper_bound_mt: Optional[float] = None


class InventoryAlertItem(BaseModel):
    product_sku: str
    product_name: str
    crop: str
    region: str
    season: str
    next_3m_forecast_mt: float
    current_inventory_mt: float
    safety_stock_mt: float
    recommended_order_mt: float
    coverage_days: int
    risk_status: str  # "stockout_risk" | "optimal" | "excess_inventory"
    confidence_score: float


class ForecastingSummaryMetrics(BaseModel):
    total_historical_mt: float
    next_3m_predicted_mt: float
    stockout_risk_count: int
    excess_inventory_count: int
    optimal_sku_count: int
    forecast_method: str


class ForecastingOverviewResponse(BaseModel):
    is_demo_data: bool
    data_notice: str
    filters: dict
    available_skus: List[str]
    available_regions: List[str]
    available_crops: List[str]
    metrics: ForecastingSummaryMetrics
    time_series: List[ForecastSeriesPoint]
    inventory_alerts: List[InventoryAlertItem]


class ForecastGenerateRequest(BaseModel):
    product_sku: Optional[str] = None
    region: Optional[str] = None
    crop: Optional[str] = None
    horizon_months: int = Field(default=6, ge=1, le=12)
    include_ai_explanation: bool = False


class ForecastGenerateResponse(BaseModel):
    generated_count: int
    horizon_months: int
    method: str
    is_demo_data: bool
    ai_explanation: Optional[str] = None
    ai_mode: str = "statistical_only"
    ai_provider: Optional[str] = None
    ai_model: Optional[str] = None
    overview: ForecastingOverviewResponse


class ImportSalesResponse(BaseModel):
    imported_rows: int
    skipped_rows: int
    validation_warnings: List[str]
    message: str
