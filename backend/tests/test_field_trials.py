import unittest
from fastapi.testclient import TestClient

from app.main import app
from app.models.entities import FieldTrialObservation, FieldTrialPlot
from app.services.field_trial_analysis import analyze_trial_treatments


class FieldTrialModuleTests(unittest.TestCase):
    def test_abbotts_efficacy_only_when_baseline_valid(self) -> None:
        plots = [
            FieldTrialPlot(id="p1", trial_id="t1", plot_code="CTRL", group_type="control", treatment_name="Control"),
            FieldTrialPlot(id="p2", trial_id="t1", plot_code="TRT", group_type="treatment", treatment_name="Fungicide A"),
        ]
        obs_valid = [
            FieldTrialObservation(id="o1", trial_id="t1", plot_id="p1", observation_date="2026-04-01", disease_severity_pct=40.0, yield_kg_ha=3000.0),
            FieldTrialObservation(id="o2", trial_id="t1", plot_id="p2", observation_date="2026-04-01", disease_severity_pct=8.0, yield_kg_ha=3600.0),
        ]
        res = analyze_trial_treatments(plots, obs_valid)
        self.assertTrue(res.has_valid_baseline)
        trt_row = [r for r in res.comparisons if r.group_type == "treatment"][0]
        self.assertEqual(trt_row.abbotts_efficacy_pct, 80.0)
        self.assertEqual(trt_row.yield_gain_pct, 20.0)

        # Missing control observation -> efficacy must stay None
        obs_no_ctrl = [
            FieldTrialObservation(id="o3", trial_id="t1", plot_id="p2", observation_date="2026-04-01", disease_severity_pct=8.0),
        ]
        res_missing = analyze_trial_treatments(plots, obs_no_ctrl)
        self.assertFalse(res_missing.has_valid_baseline)
        trt_missing = [r for r in res_missing.comparisons if r.group_type == "treatment"][0]
        self.assertIsNone(trt_missing.abbotts_efficacy_pct)
        self.assertGreater(len(res_missing.missing_data_flags), 0)

    def test_field_trials_api_and_pdf_report_workflow(self) -> None:
        c = TestClient(app)
        login = c.post(
            "/api/v1/auth/login",
            json={"email": "admin@agroai.io", "password": "AgroAdmin!2026"},
        )
        self.assertEqual(login.status_code, 200)
        headers = {"Authorization": "Bearer " + login.json()["access_token"]}

        lst = c.get("/api/v1/field-trials", headers=headers)
        self.assertEqual(lst.status_code, 200, lst.text)
        self.assertGreaterEqual(lst.json()["total"], 2)

        detail = c.get("/api/v1/field-trials/demo-ft-001", headers=headers)
        self.assertEqual(detail.status_code, 200, detail.text)
        self.assertTrue(detail.json()["analysis"]["has_valid_baseline"])

        # Add observation with attachment to Supabase Storage on demo-ft-001
        obs_resp = c.post(
            "/api/v1/field-trials/demo-ft-001/observations",
            headers=headers,
            data={
                "plot_id": "demo-plot-02",
                "observation_date": "2026-03-01",
                "crop_growth_stage": "R5",
                "disease_severity_pct": "5.0",
                "yield_kg_ha": "3720",
                "researcher_notes": "Follow-up canopy check",
            },
            files={"file": ("canopy-note.txt", b"Field plot note sample", "text/plain")},
        )
        self.assertEqual(obs_resp.status_code, 200, obs_resp.text)
        obs_id = obs_resp.json()["id"]
        self.assertTrue(obs_resp.json()["has_attachment"])

        att = c.get(f"/api/v1/field-trials/demo-ft-001/observations/{obs_id}/attachment", headers=headers)
        self.assertEqual(att.status_code, 200)
        self.assertEqual(att.content, b"Field plot note sample")

        pdf = c.get("/api/v1/field-trials/demo-ft-001/report/pdf", headers=headers)
        self.assertEqual(pdf.status_code, 200, pdf.text)
        self.assertTrue(pdf.content.startswith(b"%PDF-"))


if __name__ == "__main__":
    unittest.main()
