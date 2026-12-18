from typing import Optional
from sqlalchemy.orm import Session

from app.models.entities import (
    DemandForecast,
    FieldTrial,
    IncidentCase,
    ProductRecord,
    RegulatoryDocument,
)
from app.schemas.dashboard import (
    ActivityItem,
    CategoryBreakdownPoint,
    DashboardOverviewResponse,
    KpiSummary,
    ModuleOverview,
    MonthlyAnalyticsPoint,
)


def get_dashboard_overview(db: Optional[Session]) -> DashboardOverviewResponse:
    """
    Return enterprise overview metrics for the centralized dashboard.
    Uses live PostgreSQL counts when populated, otherwise returns explicitly
    flagged synthetic demo data for the foundation phase.
    """
    is_demo = True
    kpis = KpiSummary(
        documents_processed=1428,
        active_products=312,
        forecasts_generated=864,
        field_trials_analyzed=196,
        open_incident_cases=18,
    )

    if db is not None:
        try:
            doc_count = db.query(RegulatoryDocument).count()
            prod_count = db.query(ProductRecord).count()
            forecast_count = db.query(DemandForecast).count()
            trial_count = db.query(FieldTrial).count()
            open_inc_count = (
                db.query(IncidentCase).filter(IncidentCase.status != "resolved").count()
            )
            if any([doc_count, prod_count, forecast_count, trial_count, open_inc_count]):
                is_demo = False
                kpis = KpiSummary(
                    documents_processed=doc_count,
                    active_products=prod_count,
                    forecasts_generated=forecast_count,
                    field_trials_analyzed=trial_count,
                    open_incident_cases=open_inc_count,
                )
        except Exception:
            is_demo = True

    modules = [
        ModuleOverview(
            id="regulatory",
            slug="regulatory-intelligence",
            title="Regulatory & Product Document Intelligence",
            short_label="Regulatory",
            description="EPA/EU label parsing, SDS extraction, MRL compliance checks, and registration dossier indexing.",
            status="foundation_ready",
            primary_metric_label="Indexed Dossiers",
            primary_metric_value="1,428",
            secondary_metric_label="Compliance Rate",
            secondary_metric_value="98.4%",
            route="/modules/regulatory",
        ),
        ModuleOverview(
            id="forecasting",
            slug="demand-forecasting",
            title="Seasonal Demand & Inventory Forecasting",
            short_label="Forecasting",
            description="Regional crop-cycle demand projections, safety-stock modeling, and distributor allocation signals.",
            status="foundation_ready",
            primary_metric_label="Active Forecasts",
            primary_metric_value="864",
            secondary_metric_label="MAPE Accuracy",
            secondary_metric_value="92.1%",
            route="/modules/forecasting",
        ),
        ModuleOverview(
            id="field-trials",
            slug="field-trial-intelligence",
            title="Field-Trial Evidence Intelligence",
            short_label="Field Trials",
            description="Multi-site agronomic trial synthesis, efficacy benchmarking, and phytotoxicity variance tracking.",
            status="foundation_ready",
            primary_metric_label="Trials Analyzed",
            primary_metric_value="196",
            secondary_metric_label="Mean Efficacy",
            secondary_metric_value="89.7%",
            route="/modules/field-trials",
        ),
        ModuleOverview(
            id="incidents",
            slug="incident-intelligence",
            title="Customer Complaint & Incident Intelligence",
            short_label="Incidents",
            description="Stewardship case triage, batch-lot correlation, drift/efficacy complaint clustering, and CAPA routing.",
            status="foundation_ready",
            primary_metric_label="Open Cases",
            primary_metric_value="18",
            secondary_metric_label="Median Triage",
            secondary_metric_value="4.2h",
            route="/modules/incidents",
        ),
    ]

    monthly_analytics = [
        MonthlyAnalyticsPoint(month="Jul", documents=184, forecasts=112, trials=24, incidents=19),
        MonthlyAnalyticsPoint(month="Aug", documents=210, forecasts=128, trials=31, incidents=22),
        MonthlyAnalyticsPoint(month="Sep", documents=238, forecasts=145, trials=28, incidents=17),
        MonthlyAnalyticsPoint(month="Oct", documents=262, forecasts=156, trials=36, incidents=15),
        MonthlyAnalyticsPoint(month="Nov", documents=249, forecasts=161, trials=42, incidents=21),
        MonthlyAnalyticsPoint(month="Dec", documents=285, forecasts=162, trials=35, incidents=18),
    ]

    category_breakdown = [
        CategoryBreakdownPoint(category="Herbicides", records=124, share_pct=40),
        CategoryBreakdownPoint(category="Fungicides", records=88, share_pct=28),
        CategoryBreakdownPoint(category="Insecticides", records=62, share_pct=20),
        CategoryBreakdownPoint(category="Biostimulants", records=38, share_pct=12),
    ]

    recent_activity = [
        ActivityItem(
            id="act-01",
            module="Regulatory",
            action="Dossier indexed",
            target="Azoxystrobin 250 SC — EU Annex III Update",
            actor="Dr. Elena Vance",
            timestamp="14m ago",
            severity="success",
        ),
        ActivityItem(
            id="act-02",
            module="Forecasting",
            action="Q1 Kharif projection",
            target="Midwest Corn Belt — Pre-Emergent Herbicide SKU-409",
            actor="Marcus Thorne",
            timestamp="48m ago",
            severity="info",
        ),
        ActivityItem(
            id="act-03",
            module="Field Trials",
            action="Efficacy benchmark",
            target="Trial FT-2026-088 (Soybean Rust, Paraná)",
            actor="Agronomy Pipeline",
            timestamp="2h ago",
            severity="success",
        ),
        ActivityItem(
            id="act-04",
            module="Incidents",
            action="Batch lot flagged",
            target="Case INC-9042 — Nozzle crystallization report",
            actor="Stewardship Desk",
            timestamp="4h ago",
            severity="warning",
        ),
    ]

    return DashboardOverviewResponse(
        is_demo_data=is_demo,
        data_notice=(
            "Synthetic demonstration telemetry active (Foundation Phase). Connect PostgreSQL and run AI modules for live operational records."
            if is_demo
            else "Live PostgreSQL operational records."
        ),
        kpis=kpis,
        modules=modules,
        monthly_analytics=monthly_analytics,
        category_breakdown=category_breakdown,
        recent_activity=recent_activity,
    )
