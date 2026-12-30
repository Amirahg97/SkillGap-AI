"""Verify local API routes without initializing or invoking live providers."""

import os
import unittest
from unittest.mock import patch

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
