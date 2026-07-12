import json
from pathlib import Path
import unittest

from recallgraph_ai.cli import build_demo_workflow
from recallgraph_ai.evaluation.harness import load_eval_cases, run_eval_suite
from recallgraph_ai.ops.telemetry import (
    EVAL_SCHEMA_VERSION,
    TRACE_SCHEMA_VERSION,
    eval_summary_to_gate_report,
    risk_brief_to_trace_envelope,
    trace_envelope_to_jsonl,
)


ROOT = Path(__file__).resolve().parents[1]


class TelemetryTests(unittest.TestCase):
    def test_risk_brief_exports_trace_envelope(self) -> None:
        workflow = build_demo_workflow(ROOT / "data" / "sample" / "recalls.json")
        brief = workflow.ask("Which products show fire or burn risk?")
        envelope = risk_brief_to_trace_envelope(brief, request_id="req_test")

        self.assertEqual(envelope["schema_version"], TRACE_SCHEMA_VERSION)
        self.assertEqual(envelope["request_id"], "req_test")
        self.assertEqual(envelope["workflow"]["runtime"], "deterministic-local")
        self.assertEqual(envelope["quality"]["severity"], "high")
        self.assertEqual(envelope["quality"]["citation_count"], 1)
        self.assertEqual(envelope["spans"][0]["name"], "recallgraph.workflow")
        self.assertEqual(
            [span["name"] for span in envelope["spans"][1:]],
            [
                "agent.planner",
                "agent.retrieval_agent",
                "agent.evidence_verifier",
                "agent.risk_scorer",
                "agent.report_writer",
            ],
        )

    def test_trace_jsonl_contains_one_line_per_span(self) -> None:
        workflow = build_demo_workflow(ROOT / "data" / "sample" / "recalls.json")
        brief = workflow.ask("Which products show fire or burn risk?")
        envelope = risk_brief_to_trace_envelope(brief)
        lines = trace_envelope_to_jsonl(envelope).splitlines()

        self.assertEqual(len(lines), envelope["workflow"]["span_count"])
        first = json.loads(lines[0])
        self.assertEqual(first["schema_version"], TRACE_SCHEMA_VERSION)
        self.assertEqual(first["span"]["name"], "recallgraph.workflow")

    def test_eval_summary_exports_gate_report(self) -> None:
        workflow = build_demo_workflow(ROOT / "data" / "sample" / "recalls.json")
        cases = load_eval_cases(ROOT / "data" / "sample" / "eval_cases.json")
        summary = run_eval_suite(workflow, cases)
        report = eval_summary_to_gate_report(summary)

        self.assertEqual(report["schema_version"], EVAL_SCHEMA_VERSION)
        self.assertEqual(report["gate_status"], "pass")
        self.assertEqual(report["case_count"], 3)
        self.assertTrue(all(gate["passed"] for gate in report["gates"]))


if __name__ == "__main__":
    unittest.main()
