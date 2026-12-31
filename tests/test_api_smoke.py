"""Verify local API routes without initializing or invoking live providers."""

import os
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from fastapi.testclient import TestClient


class APISmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.dict(os.environ, {
            "OPENROUTER_API_KEY": "synthetic-test-key",
            "OPENROUTER_MODEL": "synthetic/test-model",
        }), patch("langchain_openai.ChatOpenAI"):
            from api import app
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()

    def test_health(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "service": "SkillGap AI"})

    def test_unknown_session_rejected_without_graph(self):
        with patch("api.graph.invoke") as invoke:
            response = self.client.post("/api/select-job", json={"thread_id": "unknown", "selected_job_index": 1})
            self.assertEqual(response.status_code, 404)
            invoke.assert_not_called()
            self.assertEqual(response.headers["cache-control"], "no-store")

    def test_requires_consent_without_provider_calls(self):
        with patch("api.graph.invoke") as invoke:
            response = self.client.post("/api/start",
                data={"target_role": "AI Engineer", "location": "Riyadh"},
                files={"cv": ("sample.pdf", b"%PDF-fake", "application/pdf")})
            self.assertEqual(response.status_code, 400)
            invoke.assert_not_called()

    def test_mocked_interrupt_resume_and_checkpoint_cleanup(self):
        paused = {"__interrupt__": [SimpleNamespace(value={"jobs": [{"title": "Fictional role"}]})]}
        completed = {"final_report": "Synthetic result", "cv_text": "PRIVATE_NOT_RETURNED"}
        with patch("api.extract_pdf_text", return_value="Synthetic test input"), \
             patch("api.graph.invoke", side_effect=[paused, completed]) as invoke, \
             patch("api.graph.checkpointer.delete_thread") as delete:
            response = self.client.post("/api/start",
                data={"target_role": "AI Engineer", "location": "Riyadh", "provider_consent": "true"},
                files={"cv": ("sample.pdf", b"%PDF-fake", "application/pdf")})
            self.assertEqual(response.status_code, 200)
            thread = response.json()["thread_id"]
            payload = {"thread_id": thread, "selected_job_index": 1}
            result = self.client.post("/api/select-job", json=payload)
            self.assertEqual(result.status_code, 200)
            self.assertNotIn("PRIVATE_NOT_RETURNED", result.text)
            delete.assert_called_once_with(thread)
            self.assertEqual(self.client.post("/api/select-job", json=payload).status_code, 404)
            self.assertEqual(invoke.call_count, 2)

    def test_frontend_and_openapi(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/docs").status_code, 200)

    def test_reject_non_pdf_without_provider_calls(self):
        response = self.client.post(
            "/api/start",
            data={"target_role": "AI Engineer", "location": "Riyadh"},
            files={"cv": ("synthetic.txt", b"Python", "text/plain")},
        )
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
