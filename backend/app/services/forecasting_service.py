import csv
import io
import re
from typing import Dict, List, Optional, Tuple
from fastapi import HTTPException
from openpyxl import load_workbook
from sqlalchemy.orm import Session

from app.models.entities import DemandForecast, HistoricalSalesRecord
from app.schemas.forecasting import (
    ForecastGenerateResponse,
    ForecastingOverviewResponse,
    ForecastingSummaryMetrics,
    ForecastSeriesPoint,
    ImportSalesResponse,
    InventoryAlertItem,
)
from app.services.audit_service import record_audit_event
from app.services.forecasting_engine import (
    compute_inventory_plan,
    forecast_seasonal_series,
)
from app.services.qwen_client import (
    _call_active_llm,
    get_active_provider_metadata,
    is_ollama_active,
    is_qwen_cloud_active,
)

FORECAST_METHOD = "seasonal_trend_decomposition_v1"

REQUIRED_IMPORT_COLS = {
    "product_sku",
    "product_name",
    "crop",
    "region",
    "season",
    "period_month",
    "actual_volume_mt",
}


def _ensure_demo_sales_seed(db: Session) -> None:
    """Seed realistic multi-season synthetic agrochemical sales data if table is empty."""
    if db.query(HistoricalSalesRecord).count() > 0:
        return

    # 12 months of realistic seasonal demand across 3 SKUs/regions
    months = [
        ("2026-01", "Rabi / Winter", [0.85, 1.15, 0.70]),
        ("2026-02", "Spring / Zaid", [0.95, 1.05, 0.75]),
        ("2026-03", "Spring / Zaid", [1.15, 0.90, 0.85]),
        ("2026-04", "Spring / Zaid", [1.30, 0.80, 1.05]),
        ("2026-05", "Spring / Zaid", [1.45, 0.75, 1.25]),
        ("2026-06", "Kharif / Summer", [1.60, 0.95, 1.50]),
        ("2026-07", "Kharif / Summer", [1.55, 1.10, 1.65]),
        ("2026-08", "Kharif / Summer", [1.35, 1.20, 1.55]),
        ("2026-09", "Kharif / Summer", [1.10, 1.25, 1.20]),
        ("2026-10", "Rabi / Winter", [0.90, 1.40, 0.95]),
        ("2026-11", "Rabi / Winter", [0.80, 1.50, 0.80]),
        ("2026-12", "Rabi / Winter", [0.85, 1.35, 0.75]),
    ]

    skus = [
        {
            "sku": "SKU-AZX-250",
            "name": "Azoxystrobin 250 SC",
            "crop": "Wheat & Soybeans",
            "region": "EU Central",
            "base": 120.0,
            "inv": 185.0,  # Intentionally tight -> stockout risk
            "lead": 28,
        },
        {
            "sku": "SKU-GLU-150",
            "name": "Glufosinate-Ammonium 150 SL",
            "crop": "Corn & Cotton",
            "region": "LATAM South",
            "base": 95.0,
            "inv": 710.0,  # Intentionally high -> excess inventory
            "lead": 21,
        },
        {
            "sku": "SKU-CHL-200",
            "name": "Chlorantraniliprole 200 SC",
            "crop": "Rice & Vegetables",
            "region": "South Asia",
            "base": 80.0,
            "inv": 295.0,  # Optimal
            "lead": 18,
        },
    ]

    for period, season, mults in months:
        for idx, s in enumerate(skus):
            vol = round(s["base"] * mults[idx], 2)
            db.add(
                HistoricalSalesRecord(
                    product_sku=s["sku"],
                    product_name=s["name"],
                    crop=s["crop"],
                    region=s["region"],
                    season=season,
                    period_month=period,
                    actual_volume_mt=vol,
                    current_inventory_mt=s["inv"],
                    lead_time_days=s["lead"],
                    is_demo_data=True,
                    uploaded_by="system_seed",
                )
            )
    db.commit()


def _build_overview_from_records(
    db: Session,
    *,
    product_sku: Optional[str] = None,
    region: Optional[str] = None,
    crop: Optional[str] = None,
    horizon_months: int = 6,
    persist_forecasts: bool = False,
) -> Tuple[ForecastingOverviewResponse, List[str]]:
    _ensure_demo_sales_seed(db)

    all_records = db.query(HistoricalSalesRecord).all()
    available_skus = sorted({r.product_sku for r in all_records})
    available_regions = sorted({r.region for r in all_records})
    available_crops = sorted({r.crop for r in all_records})

    filtered = [
        r
        for r in all_records
        if (not product_sku or product_sku == "All" or r.product_sku == product_sku)
        and (not region or region == "All" or r.region == region)
        and (not crop or crop == "All" or r.crop == crop)
    ]

    is_demo = all(r.is_demo_data for r in filtered) if filtered else True

    # Group by (sku, region) for inventory planning
    groups: Dict[Tuple[str, str], List[HistoricalSalesRecord]] = {}
    for r in filtered:
        groups.setdefault((r.product_sku, r.region), []).append(r)

    # Aggregate historical series by period_month
    hist_by_period: Dict[str, Tuple[str, float]] = {}
    for r in filtered:
        prev_season, prev_val = hist_by_period.get(r.period_month, (r.season, 0.0))
        hist_by_period[r.period_month] = (r.season or prev_season, prev_val + float(r.actual_volume_mt))

    agg_history = [(p, v) for p, (_, v) in sorted(hist_by_period.items())]
    agg_forecasts, _, _ = forecast_seasonal_series(agg_history, horizon_months=horizon_months)

    time_series: List[ForecastSeriesPoint] = []
    for p, (season, val) in sorted(hist_by_period.items()):
        time_series.append(
            ForecastSeriesPoint(
                period=p,
                season=season,
                data_type="actual",
                actual_volume_mt=round(val, 2),
            )
        )
    for fc in agg_forecasts:
        time_series.append(
            ForecastSeriesPoint(
                period=fc["forecast_month"],
                season=fc["season"],
                data_type="predicted",
                predicted_volume_mt=fc["predicted_volume_mt"],
                lower_bound_mt=fc["lower_bound_mt"],
                upper_bound_mt=fc["upper_bound_mt"],
            )
        )

    inventory_alerts: List[InventoryAlertItem] = []
    if persist_forecasts:
        # Clear previous forecasts for matching scope before writing fresh ones
        q = db.query(DemandForecast)
        if product_sku and product_sku != "All":
            q = q.filter(DemandForecast.product_sku == product_sku)
        if region and region != "All":
            q = q.filter(DemandForecast.region == region)
        q.delete(synchronize_session=False)

    for (sku, reg), recs in sorted(groups.items()):
        recs_sorted = sorted(recs, key=lambda x: x.period_month)
        latest = recs_sorted[-1]
        series = [(r.period_month, float(r.actual_volume_mt)) for r in recs_sorted]
        sku_forecasts, sigma, conf = forecast_seasonal_series(series, horizon_months=horizon_months)

        next_3m_mt = round(sum(f["predicted_volume_mt"] for f in sku_forecasts[:3]), 2)
        cur_inv = float(latest.current_inventory_mt or 0.0)
        lead_days = int(latest.lead_time_days or 21)

        plan = compute_inventory_plan(
            next_3m_forecast_mt=next_3m_mt,
            current_inventory_mt=cur_inv,
            lead_time_days=lead_days,
            sigma=sigma,
        )

        if persist_forecasts:
            for f in sku_forecasts:
                db.add(
                    DemandForecast(
                        product_sku=sku,
                        product_name=latest.product_name,
                        crop=latest.crop,
                        region=reg,
                        season=f["season"],
                        forecast_month=f["forecast_month"],
                        predicted_volume_mt=f["predicted_volume_mt"],
                        lower_bound_mt=f["lower_bound_mt"],
                        upper_bound_mt=f["upper_bound_mt"],
                        recommended_stock_mt=round(next_3m_mt + plan["safety_stock_mt"], 2),
                        current_inventory_mt=cur_inv,
                        risk_status=plan["risk_status"],
                        confidence_score=conf,
                        method=FORECAST_METHOD,
                        is_demo_data=latest.is_demo_data,
                    )
                )

        inventory_alerts.append(
            InventoryAlertItem(
                product_sku=sku,
                product_name=latest.product_name,
                crop=latest.crop,
                region=reg,
                season=sku_forecasts[0]["season"] if sku_forecasts else latest.season,
                next_3m_forecast_mt=next_3m_mt,
                current_inventory_mt=round(cur_inv, 2),
                safety_stock_mt=plan["safety_stock_mt"],
                recommended_order_mt=plan["recommended_order_mt"],
                coverage_days=plan["coverage_days"],
                risk_status=plan["risk_status"],
                confidence_score=conf,
            )
        )

    if persist_forecasts:
        db.commit()

    total_hist = round(sum(float(r.actual_volume_mt) for r in filtered), 2)
    next_3m_total = round(sum(a.next_3m_forecast_mt for a in inventory_alerts), 2)
    stockout_cnt = sum(1 for a in inventory_alerts if a.risk_status == "stockout_risk")
    excess_cnt = sum(1 for a in inventory_alerts if a.risk_status == "excess_inventory")
    optimal_cnt = sum(1 for a in inventory_alerts if a.risk_status == "optimal")

    metrics = ForecastingSummaryMetrics(
        total_historical_mt=total_hist,
        next_3m_predicted_mt=next_3m_total,
        stockout_risk_count=stockout_cnt,
        excess_inventory_count=excess_cnt,
        optimal_sku_count=optimal_cnt,
        forecast_method=FORECAST_METHOD,
    )

    overview = ForecastingOverviewResponse(
        is_demo_data=is_demo,
        data_notice=(
            "Synthetic demonstration sales data active. Import your CSV/Excel sales history to generate forecasts on live operational records."
            if is_demo
            else "Forecasts computed from imported operational sales records in Supabase PostgreSQL."
        ),
        filters={
            "product_sku": product_sku or "All",
            "region": region or "All",
            "crop": crop or "All",
            "horizon_months": horizon_months,
        },
        available_skus=available_skus,
        available_regions=available_regions,
        available_crops=available_crops,
        metrics=metrics,
        time_series=time_series,
        inventory_alerts=inventory_alerts,
    )
    return overview, available_skus


def get_forecasting_overview(
    db: Optional[Session],
    *,
    product_sku: Optional[str] = None,
    region: Optional[str] = None,
    crop: Optional[str] = None,
    horizon_months: int = 6,
) -> ForecastingOverviewResponse:
    if db is None:
        raise HTTPException(status_code=503, detail="PostgreSQL database unavailable.")
    overview, _ = _build_overview_from_records(
        db,
        product_sku=product_sku,
        region=region,
        crop=crop,
        horizon_months=horizon_months,
        persist_forecasts=False,
    )
    return overview


def generate_and_persist_forecasts(
    db: Optional[Session],
    *,
    product_sku: Optional[str],
    region: Optional[str],
    crop: Optional[str],
    horizon_months: int,
    include_ai_explanation: bool,
    user_id: Optional[str],
    user_email: Optional[str],
) -> ForecastGenerateResponse:
    if db is None:
        raise HTTPException(status_code=503, detail="PostgreSQL database unavailable.")

    overview, _ = _build_overview_from_records(
        db,
        product_sku=product_sku,
        region=region,
        crop=crop,
        horizon_months=horizon_months,
        persist_forecasts=True,
    )

    generated_count = len(overview.inventory_alerts) * horizon_months
    ai_explanation = None
    ai_mode = "statistical_only"

    if include_ai_explanation and (is_ollama_active() or is_qwen_cloud_active()):
        summary_lines = [
            f"- {a.product_name} ({a.region}): 3M Forecast={a.next_3m_forecast_mt} MT, "
            f"Inventory={a.current_inventory_mt} MT, Risk={a.risk_status}, Order={a.recommended_order_mt} MT"
            for a in overview.inventory_alerts[:6]
        ]
        prompt = (
            "Summarize these agrochemical seasonal demand forecasts and inventory alerts in 3 concise executive bullet points. "
            "Use ONLY the numbers provided:\n" + "\n".join(summary_lines)
        )
        try:
            ai_explanation, ai_mode = _call_active_llm(
                [
                    {"role": "system", "content": "You are an agrochemical supply-chain planning analyst. Be concise and factual."},
                    {"role": "user", "content": prompt},
                ]
            )
        except Exception:
            ai_explanation = None
            ai_mode = "statistical_only"

    record_audit_event(
        db,
        action="forecasting.generated",
        resource_type="demand_forecast",
        resource_id=product_sku or "all",
        user_id=user_id,
        user_email=user_email,
        details={"generated_count": generated_count, "horizon_months": horizon_months},
    )

    meta = get_active_provider_metadata()
    return ForecastGenerateResponse(
        generated_count=generated_count,
        horizon_months=horizon_months,
        method=FORECAST_METHOD,
        is_demo_data=overview.is_demo_data,
        ai_explanation=ai_explanation,
        ai_mode=ai_mode,
        ai_provider=meta["provider"] if ai_explanation else None,
        ai_model=meta["model"] if ai_explanation else None,
        overview=overview,
    )


def import_sales_file(
    db: Optional[Session],
    *,
    filename: str,
    file_bytes: bytes,
    user_id: Optional[str],
    user_email: Optional[str],
) -> ImportSalesResponse:
    if db is None:
        raise HTTPException(status_code=503, detail="PostgreSQL database unavailable.")

    lower = filename.lower()
    rows_dicts: List[dict] = []

    if lower.endswith(".csv"):
        try:
            text = file_bytes.decode("utf-8-sig")
            reader = csv.DictReader(io.StringIO(text))
            if not reader.fieldnames:
                raise HTTPException(status_code=400, detail="CSV file has no header row.")
            headers = {h.strip().lower() for h in reader.fieldnames if h}
            missing = REQUIRED_IMPORT_COLS - headers
            if missing:
                raise HTTPException(
                    status_code=400,
                    detail=f"Missing required columns: {', '.join(sorted(missing))}",
                )
            for row in reader:
                rows_dicts.append({k.strip().lower(): (v or "").strip() for k, v in row.items() if k})
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Invalid CSV file: {exc}")
    elif lower.endswith(".xlsx"):
        try:
            wb = load_workbook(io.BytesIO(file_bytes), read_only=True, data_only=True)
            ws = wb.active
            all_rows = list(ws.iter_rows(values_only=True))
            if len(all_rows) < 2:
                raise HTTPException(status_code=400, detail="Excel file must include header and data rows.")
            headers = [str(h or "").strip().lower() for h in all_rows[0]]
            missing = REQUIRED_IMPORT_COLS - set(headers)
            if missing:
                raise HTTPException(
                    status_code=400,
                    detail=f"Missing required columns: {', '.join(sorted(missing))}",
                )
            for raw in all_rows[1:]:
                row_map = {headers[i]: ("" if raw[i] is None else str(raw[i]).strip()) for i in range(len(headers)) if headers[i]}
                rows_dicts.append(row_map)
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Invalid Excel (.xlsx) file: {exc}")
    else:
        raise HTTPException(status_code=400, detail="Only .csv and .xlsx files are supported.")

    imported = 0
    skipped = 0
    warnings: List[str] = []

    for idx, row in enumerate(rows_dicts, start=2):
        sku = row.get("product_sku", "")
        name = row.get("product_name", "")
        crop = row.get("crop", "")
        region = row.get("region", "")
        season = row.get("season", "")
        period = row.get("period_month", "")
        vol_str = row.get("actual_volume_mt", "")

        if not (sku and name and crop and region and season):
            skipped += 1
            warnings.append(f"Row {idx}: missing required text fields.")
            continue
        if not re.match(r"^\d{4}-(0[1-9]|1[0-2])$", period):
            skipped += 1
            warnings.append(f"Row {idx}: period_month '{period}' must be YYYY-MM.")
            continue
        try:
            vol = float(vol_str)
            if vol < 0:
                raise ValueError("negative")
            inv = float(row.get("current_inventory_mt") or 0.0)
            lead = int(float(row.get("lead_time_days") or 21))
        except ValueError:
            skipped += 1
            warnings.append(f"Row {idx}: invalid numeric volume/inventory.")
            continue

        db.add(
            HistoricalSalesRecord(
                product_sku=sku,
                product_name=name,
                crop=crop,
                region=region,
                season=season,
                period_month=period,
                actual_volume_mt=vol,
                current_inventory_mt=inv,
                lead_time_days=max(1, lead),
                is_demo_data=False,
                uploaded_by=user_email,
            )
        )
        imported += 1

    if imported > 0:
        db.commit()

    record_audit_event(
        db,
        action="forecasting.sales_imported",
        resource_type="historical_sales",
        user_id=user_id,
        user_email=user_email,
        details={"filename": filename, "imported": imported, "skipped": skipped},
    )

    return ImportSalesResponse(
        imported_rows=imported,
        skipped_rows=skipped,
        validation_warnings=warnings[:15],
        message=f"Imported {imported} historical sales record(s) ({skipped} skipped).",
    )


def export_forecast_report_csv(
    db: Optional[Session],
    *,
    product_sku: Optional[str] = None,
    region: Optional[str] = None,
    crop: Optional[str] = None,
    horizon_months: int = 6,
) -> str:
    overview = get_forecasting_overview(
        db,
        product_sku=product_sku,
        region=region,
        crop=crop,
        horizon_months=horizon_months,
    )
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Section", "SKU / Period", "Product / Season", "Region", "Data Type", "Volume (MT)", "Lower Bound (MT)", "Upper Bound (MT)", "Risk Status / Order (MT)"])
    for pt in overview.time_series:
        vol = pt.actual_volume_mt if pt.data_type == "actual" else pt.predicted_volume_mt
        writer.writerow([
            "TimeSeries",
            pt.period,
            pt.season,
            overview.filters.get("region", "All"),
            pt.data_type,
            vol,
            pt.lower_bound_mt or "",
            pt.upper_bound_mt or "",
            "",
        ])
    for al in overview.inventory_alerts:
        writer.writerow([
            "InventoryPlan",
            al.product_sku,
            al.product_name,
            al.region,
            "predicted_plan",
            al.next_3m_forecast_mt,
            al.current_inventory_mt,
            al.safety_stock_mt,
            f"{al.risk_status} | Order {al.recommended_order_mt} MT",
        ])
    return buf.getvalue()
