import unittest
from fastapi.testclient import TestClient

from app.main import app
from app.services.incident_ai import detect_safety_flags


class IncidentModuleTests(unittest.TestCase):
    def test_safety_keyword_guardrails(self) -> None:
        flags = detect_safety_flags("Operator had skin rash and eye irritation; spill reached river.")
        self.assertIn("human_health", flags)
        self.assertIn("environmental_safety", flags)

    def test_complete_complaint_to_resolution_workflow(self) -> None:
        c = TestClient(app)
        login = c.post(
            "/api/v1/auth/login",
            json={"email": "admin@agroai.io", "password": "AgroAdmin!2026"},
        )
        self.assertEqual(login.status_code, 200)
        headers = {"Authorization": "Bearer " + login.json()["access_token"]}

        # 1. Overview
        ov = c.get("/api/v1/incidents", headers=headers)
        self.assertEqual(ov.status_code, 200, ov.text)
        self.assertGreaterEqual(ov.json()["total"], 3)

        # 2. Register complaint with safety trigger + attachment to Supabase Storage
        reg = c.post(
            "/api/v1/incidents",
            headers=headers,
            data={
                "customer_name": "Test Farm Co",
                "customer_contact": "test@example.invalid",
                "product_name": "Azoxystrobin 250 SC",
                "batch_lot_number": "LOT-TEST-99",
                "crop": "Wheat",
                "region": "EU Central",
                "incident_date": "2026-04-10",
                "description": "Sprayer operator reported skin irritation and minor drift near stream.",
                "category": "auto",
                "run_ai_classification": "false",
            },
            files={"file": ("evidence.txt", b"Complaint photo/note placeholder", "text/plain")},
        )
        self.assertEqual(reg.status_code, 200, reg.text)
        case_id = reg.json()["id"]
        self.assertTrue(reg.json()["urgent_review_required"])
        self.assertEqual(reg.json()["severity"], "critical")

        # 3. Add investigation note
        ev = c.post(
            f"/api/v1/incidents/{case_id}/events",
            headers=headers,
            data={"note": "Contacted farm manager; PPE audit initiated.", "event_type": "investigation_note"},
        )
        self.assertEqual(ev.status_code, 200, ev.text)

        # 4. Resolve case with root cause & CAPA
        upd = c.patch(
            f"/api/v1/incidents/{case_id}",
            headers=headers,
            json={
                "status": "resolved",
                "assigned_to": "Dr. Elena Vance",
                "root_cause": "Damaged sprayer hose gasket.",
                "capa_actions": "Replaced hose and issued PPE refresher.",
                "resolution_details": "Case closed with customer confirmation.",
                "customer_communication": "Follow-up call completed.",
            },
        )
        self.assertEqual(upd.status_code, 200, upd.text)
        self.assertEqual(upd.json()["status"], "resolved")

        # 5. Download PDF case report
        pdf = c.get(f"/api/v1/incidents/{case_id}/report/pdf", headers=headers)
        self.assertEqual(pdf.status_code, 200, pdf.text)
        self.assertTrue(pdf.content.startswith(b"%PDF-"))


if __name__ == "__main__":
    unittest.main()
