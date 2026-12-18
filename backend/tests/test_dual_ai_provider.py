import json
import unittest
from unittest.mock import MagicMock, patch
import httpx
from fastapi.testclient import TestClient

from app.main import app
from app.services import qwen_client


class DualAiProviderTests(unittest.TestCase):
    def _mock_cloud_response(self, status_code: int, payload: dict) -> MagicMock:
        resp = MagicMock()
        resp.status_code = status_code
        resp.json.return_value = payload
        resp.text = json.dumps(payload)
        return resp

    def test_groq_health_check_states(self) -> None:
        with patch.object(qwen_client.settings, "AI_PROVIDER", "groq"), \
             patch.object(qwen_client.settings, "GROQ_API_BASE_URL", "https://api.groq.com/openai/v1"), \
             patch.object(qwen_client.settings, "GROQ_MODEL", "openai/gpt-oss-120b"):

            # Missing key
            with patch.object(qwen_client.settings, "GROQ_API_KEY", ""):
                res = qwen_client.check_ai_health()
                self.assertFalse(res["connected"])
                self.assertEqual(res["provider"], "groq")
                self.assertEqual(res["label"], "Groq AI Not Configured")

            # Valid key + 200 /models
            with patch.object(qwen_client.settings, "GROQ_API_KEY", "gsk_test_secret_do_not_leak"):
                mock_client = MagicMock()
                mock_client.__enter__.return_value.get.return_value = self._mock_cloud_response(200, {"data": []})
                with patch("app.services.qwen_client.httpx.Client", return_value=mock_client):
                    ok = qwen_client.check_ai_health()
                    self.assertTrue(ok["connected"])
                    self.assertEqual(ok["status"], "live_cloud_ai")
                    self.assertEqual(ok["label"], "LIVE CLOUD AI")
                    self.assertEqual(ok["model"], "openai/gpt-oss-120b")

                # 401 Auth failure must NOT leak key
                mock_client.__enter__.return_value.get.return_value = self._mock_cloud_response(401, {"error": "unauthorized"})
                with patch("app.services.qwen_client.httpx.Client", return_value=mock_client):
                    auth_err = qwen_client.check_ai_health()
                    self.assertFalse(auth_err["connected"])
                    self.assertEqual(auth_err["label"], "Groq AI Auth Failed")
                    self.assertNotIn("gsk_test_secret_do_not_leak", json.dumps(auth_err))

                # 429 Rate limit
                mock_client.__enter__.return_value.get.return_value = self._mock_cloud_response(429, {"error": "rate_limit"})
                with patch("app.services.qwen_client.httpx.Client", return_value=mock_client):
                    rate_err = qwen_client.check_ai_health()
                    self.assertFalse(rate_err["connected"])
                    self.assertEqual(rate_err["label"], "Groq AI Rate Limited")

    def test_groq_error_handling_timeout_and_secret_safety(self) -> None:
        with patch.object(qwen_client.settings, "AI_PROVIDER", "groq"), \
             patch.object(qwen_client.settings, "GROQ_API_BASE_URL", "https://api.groq.com/openai/v1"), \
             patch.object(qwen_client.settings, "GROQ_API_KEY", "gsk_secret_xyz"):
            mock_client = MagicMock()
            mock_client.__enter__.return_value.post.side_effect = httpx.TimeoutException("timeout")
            with patch("app.services.qwen_client.httpx.Client", return_value=mock_client):
                with self.assertRaises(RuntimeError) as ctx:
                    qwen_client._call_active_llm([{"role": "user", "content": "hi"}])
                self.assertIn("timed out", str(ctx.exception))
                self.assertNotIn("gsk_secret_xyz", str(ctx.exception))

    def test_all_four_modules_route_through_groq_when_selected(self) -> None:
        c = TestClient(app)
        tok = c.post("/api/v1/auth/login", json={"email": "admin@agroai.io", "password": "AgroAdmin!2026"}).json()["access_token"]
        headers = {"Authorization": f"Bearer {tok}"}

        def fake_post(url, headers=None, json=None):
            self.assertEqual(url, "https://api.groq.com/openai/v1/chat/completions")
            self.assertEqual(json["model"], "openai/gpt-oss-120b")
            content = "Explicitly Found Information:\n- MRL 0.5 mg/kg.\nMissing Information:\n- None.\nAI Interpretation:\n- Verified."
            if json and "Allowed categories" in json.get("messages", [{}])[0].get("content", ""):
                import json as _json
                content = _json.dumps({
                    "category": "product_quality",
                    "suggested_severity": "medium",
                    "summary": "Groq classified nozzle clogging.",
                    "extracted_entities": {"product": "Azoxystrobin 250 SC"},
                    "symptoms": ["clogging"],
                    "missing_information": [],
                    "reasoning": "GroqCloud triage.",
                })
            return self._mock_cloud_response(200, {"choices": [{"message": {"content": content}}]})

        mock_client = MagicMock()
        mock_client.__enter__.return_value.post.side_effect = fake_post
        mock_client.__enter__.return_value.get.return_value = self._mock_cloud_response(200, {"data": []})

        with patch.object(qwen_client.settings, "AI_PROVIDER", "groq"), \
             patch.object(qwen_client.settings, "GROQ_API_BASE_URL", "https://api.groq.com/openai/v1"), \
             patch.object(qwen_client.settings, "GROQ_API_KEY", "gsk_cloud_test"), \
             patch.object(qwen_client.settings, "GROQ_MODEL", "openai/gpt-oss-120b"), \
             patch("app.services.qwen_client.httpx.Client", return_value=mock_client):

            # Module 1
            m1 = c.post("/api/v1/regulatory/qa", headers=headers, json={"question": "MRL?", "document_id": "demo-reg-001"})
            self.assertEqual(m1.status_code, 200)
            self.assertEqual(m1.json()["ai_mode"], "live_cloud_ai")
            self.assertEqual(m1.json()["ai_provider"], "groq")
            self.assertEqual(m1.json()["ai_model"], "openai/gpt-oss-120b")

            # Module 2
            m2 = c.post("/api/v1/forecasting/generate", headers=headers, json={"horizon_months": 3, "include_ai_explanation": True})
            self.assertEqual(m2.status_code, 200)
            self.assertEqual(m2.json()["ai_mode"], "live_cloud_ai")
            self.assertEqual(m2.json()["ai_provider"], "groq")
            self.assertEqual(m2.json()["ai_model"], "openai/gpt-oss-120b")

            # Module 3
            m3 = c.post("/api/v1/field-trials/demo-ft-001/ai-evidence", headers=headers)
            self.assertEqual(m3.status_code, 200)
            self.assertEqual(m3.json()["ai_mode"], "live_cloud_ai")
            self.assertEqual(m3.json()["ai_provider"], "groq")

            # Module 4
            m4 = c.post("/api/v1/incidents", headers=headers, data={
                "customer_name": "Groq Test Farm",
                "product_name": "Azoxystrobin 250 SC",
                "region": "EU Central",
                "incident_date": "2026-04-16",
                "description": "Nozzle clogging in cold weather.",
                "category": "auto",
                "run_ai_classification": "true",
            })
            self.assertEqual(m4.status_code, 200)
            self.assertEqual(m4.json()["ai_classification"]["ai_mode"], "live_cloud_ai")

            m4_ev = c.post(f"/api/v1/incidents/{m4.json()['id']}/ai-evidence", headers=headers)
            self.assertEqual(m4_ev.status_code, 200)
            self.assertEqual(m4_ev.json()["ai_mode"], "live_cloud_ai")
            self.assertEqual(m4_ev.json()["ai_provider"], "groq")
            self.assertEqual(m4_ev.json()["ai_model"], "openai/gpt-oss-120b")


if __name__ == "__main__":
    unittest.main()
