from typing import List
from pydantic import BaseModel


class KpiSummary(BaseModel):
    documents_processed: int
    active_products: int
    forecasts_generated: int
    field_trials_analyzed: int
    open_incident_cases: int


class ModuleOverview(BaseModel):
    id: str
    slug: str
    title: str
    short_label: str
    description: str
    status: str  # "foundation_ready" | "active"
    primary_metric_label: str
    primary_metric_value: str
    secondary_metric_label: str
    secondary_metric_value: str
    route: str


class MonthlyAnalyticsPoint(BaseModel):
    month: str
    documents: int
    forecasts: int
    trials: int
    incidents: int


class CategoryBreakdownPoint(BaseModel):
    category: str
    records: int
    share_pct: int


class ActivityItem(BaseModel):
    id: str
    module: str
    action: str
    target: str
    actor: str
    timestamp: str
    severity: str  # "info" | "success" | "warning"


class DashboardOverviewResponse(BaseModel):
    is_demo_data: bool
    data_notice: str
    kpis: KpiSummary
    modules: List[ModuleOverview]
    monthly_analytics: List[MonthlyAnalyticsPoint]
    category_breakdown: List[CategoryBreakdownPoint]
    recent_activity: List[ActivityItem]
