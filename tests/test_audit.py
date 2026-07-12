import json
from pathlib import Path
import tempfile
import unittest

from recallgraph_ai.api.contracts import RequestContext
from recallgraph_ai.api.service import RecallGraphApiService
from recallgraph_ai.cli import build_demo_workflow
from recallgraph_ai.ops.audit import (
    AUDIT_SCHEMA_VERSION,
    LocalAuditTrail,
    build_audit_report,
    load_audit_events,
)


ROOT = Path(__file__).resolve().parents[1]


class AuditTests(unittest.TestCase):
    def test_local_audit_trail_sanitizes_prompt_like_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "audit.jsonl"
            trail = LocalAuditTrail(path)
            event = trail.record(
                "api.query_answered",
                "api_endpoint",
                "POST /query",
                actor="local_analyst",
                request_id="req_test",
                metadata={"question": "raw prompt text", "severity": "high"},
            )

            self.assertEqual(event.schema_version, AUDIT_SCHEMA_VERSION)
            events = load_audit_events(path)
            self.assertEqual(len(events), 1)
            self.assertNotIn("question", events[0].metadata)
            self.assertIn("question_sha256", events[0].metadata)

            report = build_audit_report(path, required_actions=("api.query_answered",))
            self.assertEqual(report["gate_status"], "pass")
            self.assertEqual(report["summary"]["actions"]["api.query_answered"], 1)

    def test_api_service_emits_query_audit_event_without_raw_answer(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "api_audit.jsonl"
            workflow = build_demo_workflow(ROOT / "data" / "sample" / "recalls.json")
            service = RecallGraphApiService(workflow, audit_trail=LocalAuditTrail(path))
            response = service.handle(
                "POST",
                "/query",
                json.dumps({"question": "Which products have fire or burn risk?", "top_k": 5}),
                context=RequestContext(client_id="local_analyst", request_id="req_query"),
            )

            self.assertEqual(response.status_code, 200)
            events = load_audit_events(path)
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0].action, "api.query_answered")
            self.assertEqual(events[0].actor, "local_analyst")
            self.assertEqual(events[0].request_id, "req_query")
            self.assertEqual(events[0].metadata["citation_count"], 1)
            self.assertNotIn("answer", events[0].metadata)
            self.assertNotIn("question", events[0].metadata)

    def test_api_service_audits_validation_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "api_audit.jsonl"
            workflow = build_demo_workflow(ROOT / "data" / "sample" / "recalls.json")
            service = RecallGraphApiService(workflow, audit_trail=LocalAuditTrail(path))
            response = service.handle(
                "POST",
                "/query",
                json.dumps({"question": "", "top_k": 5}),
                context=RequestContext(client_id="local_analyst", request_id="req_bad_query"),
            )

            self.assertEqual(response.status_code, 422)
            events = load_audit_events(path)
            self.assertEqual(events[0].action, "api.query_rejected")
            self.assertEqual(events[0].outcome, "validation_error")
            self.assertEqual(events[0].metadata["error_code"], "invalid_question")


if __name__ == "__main__":
    unittest.main()
