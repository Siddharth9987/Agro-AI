import unittest
from fastapi.testclient import TestClient

from app.main import app
from app.services.forecasting_engine import (
    compute_inventory_plan,
    forecast_seasonal_series,
)


class ForecastingModuleTests(unittest.TestCase):
    def test_seasonal_forecast_produces_horizon_and_intervals(self) -> None:
        history = [
            ("2026-01", 100.0),
            ("2026-02", 110.0),
            ("2026-03", 125.0),
            ("2026-04", 140.0),
            ("2026-05", 150.0),
            ("2026-06", 170.0),
        ]
        forecasts, sigma, conf = forecast_seasonal_series(history, horizon_months=4)
        self.assertEqual(len(forecasts), 4)
        self.assertEqual(forecasts[0]["forecast_month"], "2026-07")
        self.assertGreater(conf, 60.0)
        for pt in forecasts:
            self.assertLessEqual(pt["lower_bound_mt"], pt["predicted_volume_mt"])
            self.assertGreaterEqual(pt["upper_bound_mt"], pt["predicted_volume_mt"])

    def test_inventory_risk_classification(self) -> None:
        stockout = compute_inventory_plan(
            next_3m_forecast_mt=300.0,
            current_inventory_mt=80.0,
            lead_time_days=25,
            sigma=20.0,
        )
        self.assertEqual(stockout["risk_status"], "stockout_risk")
        self.assertGreater(stockout["recommended_order_mt"], 0.0)

        excess = compute_inventory_plan(
            next_3m_forecast_mt=300.0,
            current_inventory_mt=900.0,
            lead_time_days=21,
            sigma=20.0,
        )
        self.assertEqual(excess["risk_status"], "excess_inventory")
        self.assertEqual(excess["recommended_order_mt"], 0.0)

    def test_forecasting_api_endpoints_and_csv_validation(self) -> None:
        c = TestClient(app)
        login = c.post(
            "/api/v1/auth/login",
            json={"email": "admin@agroai.io", "password": "AgroAdmin!2026"},
        )
        self.assertEqual(login.status_code, 200)
        headers = {"Authorization": "Bearer " + login.json()["access_token"]}

        ov = c.get("/api/v1/forecasting/overview", headers=headers)
        self.assertEqual(ov.status_code, 200, ov.text)
        data = ov.json()
        self.assertGreater(len(data["time_series"]), 0)
        self.assertGreater(len(data["inventory_alerts"]), 0)

        gen = c.post(
            "/api/v1/forecasting/generate",
            headers=headers,
            json={"horizon_months": 6, "include_ai_explanation": False},
        )
        self.assertEqual(gen.status_code, 200, gen.text)
        self.assertGreater(gen.json()["generated_count"], 0)

        bad_csv = c.post(
            "/api/v1/forecasting/import",
            headers=headers,
            files={"file": ("bad.csv", b"col1,col2\n1,2\n", "text/csv")},
        )
        self.assertEqual(bad_csv.status_code, 400)

        rep = c.get("/api/v1/forecasting/report", headers=headers)
        self.assertEqual(rep.status_code, 200)
        self.assertIn("TimeSeries", rep.text)
        self.assertIn("InventoryPlan", rep.text)


if __name__ == "__main__":
    unittest.main()
