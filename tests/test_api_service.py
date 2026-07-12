import json
from pathlib import Path
import unittest

from recallgraph_ai.api.service import RecallGraphApiService
from recallgraph_ai.cli import build_demo_workflow


ROOT = Path(__file__).resolve().parents[1]


class ApiServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        workflow = build_demo_workflow(ROOT / "data" / "sample" / "recalls.json")
        self.service = RecallGraphApiService(workflow)

    def test_health(self) -> None:
        response = self.service.handle("GET", "/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.body["status"], "ok")
        self.assertIn(response.body["readiness"], {"ok", "degraded", "down"})
        self.assertIn("source_summary", response.body)

    def test_workbench(self) -> None:
        response = self.service.handle("GET", "/workbench")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["content-type"], "text/html; charset=utf-8")
        self.assertIsInstance(response.body, str)
        self.assertIn("RecallGraph AI Workbench", response.body)
        self.assertIn('requestJson("/query"', response.body)

    def test_favicon_is_quiet_no_content(self) -> None:
        response = self.service.handle("GET", "/favicon.ico")
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.headers["content-type"], "image/x-icon")
        self.assertEqual(response.body, "")

    def test_sources(self) -> None:
        response = self.service.handle("GET", "/sources")
        self.assertEqual(response.status_code, 200)
        self.assertIn(response.body["status"], {"ok", "degraded", "down"})
        self.assertEqual(response.body["sources"][0]["name"], "cpsc")
        self.assertIn("records_indexed", response.body["sources"][0])

    def test_query(self) -> None:
        body = json.dumps({"question": "Which products have fire or burn risk?", "top_k": 5})
        response = self.service.handle("POST", "/query", body)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.body["severity"], "high")
        self.assertEqual(response.body["citations"][0]["source"], "cpsc")

    def test_query_validates_source_filter(self) -> None:
        body = json.dumps({"question": "fire risk", "source_filters": ["missing"]})
        response = self.service.handle("POST", "/query", body)
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.body["error"]["code"], "invalid_source_filter")

    def test_latest_eval(self) -> None:
        response = self.service.handle("GET", "/evals/latest")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.body["failed"], 0)


if __name__ == "__main__":
    unittest.main()
