import math
from datetime import datetime
from typing import Dict, List, Tuple


def month_to_season(month_num: int) -> str:
    """Map calendar month (1-12) to agronomic season."""
    if month_num in (6, 7, 8, 9):
        return "Kharif / Summer"
    if month_num in (10, 11, 12, 1):
        return "Rabi / Winter"
    return "Spring / Zaid"


def advance_month(period_yyyy_mm: str, steps: int) -> Tuple[str, int]:
    """Advance YYYY-MM by `steps` months, returning (new_yyyy_mm, month_int)."""
    dt = datetime.strptime(period_yyyy_mm, "%Y-%m")
    total_months = (dt.year * 12 + (dt.month - 1)) + steps
    year = total_months // 12
    month = (total_months % 12) + 1
    return f"{year:04d}-{month:02d}", month


def forecast_seasonal_series(
    history: List[Tuple[str, float]],
    horizon_months: int = 6,
) -> Tuple[List[dict], float, float]:
    """
    Pure-Python statistical seasonal trend + multiplicative seasonality forecaster.
    Returns (forecast_points, residual_sigma, confidence_score).
    """
    if not history:
        return [], 0.0, 0.0

    sorted_hist = sorted(history, key=lambda x: x[0])
    n = len(sorted_hist)
    values = [max(0.0, float(v)) for _, v in sorted_hist]
    mean_val = sum(values) / n if n else 0.0

    # 1. Ordinary Least Squares linear trend (dampened for stability)
    if n >= 3:
        x_mean = (n - 1) / 2.0
        num = sum((i - x_mean) * (values[i] - mean_val) for i in range(n))
        den = sum((i - x_mean) ** 2 for i in range(n))
        raw_slope = (num / den) if den > 0 else 0.0
        # Dampen extreme slopes so long horizons stay realistic
        max_slope = max(0.05 * mean_val, 1.0)
        slope = max(-max_slope, min(max_slope, raw_slope * 0.75))
        intercept = mean_val - slope * x_mean
    else:
        slope = 0.0
        intercept = mean_val

    # 2. Multiplicative seasonal factors by month (1..12)
    month_buckets: Dict[int, List[float]] = {}
    for idx, (period, val) in enumerate(sorted_hist):
        m = int(period.split("-")[1])
        trend_at_idx = max(1.0, intercept + slope * idx)
        month_buckets.setdefault(m, []).append(val / trend_at_idx)

    seasonal_factors: Dict[int, float] = {}
    for m in range(1, 13):
        ratios = month_buckets.get(m)
        if ratios:
            factor = sum(ratios) / len(ratios)
            seasonal_factors[m] = max(0.45, min(1.85, factor))
        else:
            seasonal_factors[m] = 1.0

    # 3. Residual standard deviation for prediction intervals
    residuals = []
    for idx, (period, val) in enumerate(sorted_hist):
        m = int(period.split("-")[1])
        fitted = max(0.0, (intercept + slope * idx) * seasonal_factors[m])
        residuals.append(val - fitted)

    if n > 1:
        variance = sum(r ** 2 for r in residuals) / (n - 1)
        sigma = math.sqrt(variance)
    else:
        sigma = max(0.12 * mean_val, 1.0)

    # Confidence score based on sample size & relative error
    cv = (sigma / mean_val) if mean_val > 0 else 0.35
    base_conf = 94.0 - min(28.0, cv * 45.0) + min(4.0, n * 0.25)
    confidence_score = round(max(62.0, min(97.5, base_conf)), 1)

    last_period = sorted_hist[-1][0]
    forecasts: List[dict] = []

    for h in range(1, horizon_months + 1):
        target_period, m_num = advance_month(last_period, h)
        trend_val = max(0.0, intercept + slope * (n - 1 + h))
        pred = round(max(0.0, trend_val * seasonal_factors[m_num]), 2)
        margin = round(1.44 * sigma * math.sqrt(1.0 + h / max(n, 4)), 2)
        forecasts.append(
            {
                "forecast_month": target_period,
                "season": month_to_season(m_num),
                "predicted_volume_mt": pred,
                "lower_bound_mt": round(max(0.0, pred - margin), 2),
                "upper_bound_mt": round(pred + margin, 2),
                "confidence_score": confidence_score,
            }
        )

    return forecasts, round(sigma, 2), confidence_score


def compute_inventory_plan(
    *,
    next_3m_forecast_mt: float,
    current_inventory_mt: float,
    lead_time_days: int,
    sigma: float,
) -> dict:
    """Calculate safety stock, coverage days, reorder quantity, and risk classification."""
    daily_demand = next_3m_forecast_mt / 90.0 if next_3m_forecast_mt > 0 else 0.0
    stat_safety = 1.65 * (sigma / 30.0) * math.sqrt(max(lead_time_days, 1)) * 30.0 * 0.35
    min_safety = next_3m_forecast_mt * 0.12
    safety_stock_mt = round(max(stat_safety, min_safety), 2)

    target_stock = next_3m_forecast_mt + safety_stock_mt
    recommended_order_mt = round(max(0.0, target_stock - current_inventory_mt), 2)
    coverage_days = int(round(current_inventory_mt / daily_demand)) if daily_demand > 0 else 999

    if current_inventory_mt < (next_3m_forecast_mt * 0.65 + safety_stock_mt) or coverage_days < (lead_time_days + 15):
        risk_status = "stockout_risk"
    elif current_inventory_mt > (next_3m_forecast_mt * 1.65 + safety_stock_mt):
        risk_status = "excess_inventory"
    else:
        risk_status = "optimal"

    return {
        "safety_stock_mt": safety_stock_mt,
        "recommended_order_mt": recommended_order_mt,
        "coverage_days": min(coverage_days, 999),
        "risk_status": risk_status,
    }
