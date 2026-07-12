from pathlib import Path
import unittest

from recallgraph_ai.cli import build_demo_workflow
from recallgraph_ai.evaluation.faithfulness import (
    FAITHFULNESS_SCHEMA_VERSION,
    evaluate_brief_faithfulness,
    run_faithfulness_suite,
)
from recallgraph_ai.evaluation.harness import load_eval_cases
from recallgraph_ai.models import AgentTraceStep, Citation, RiskBrief
from scripts.validate_faithfulness_report import validate_faithfulness_report


ROOT = Path(__file__).resolve().parents[1]


class FaithfulnessTests(unittest.TestCase):
    def test_sample_faithfulness_suite_passes(self) -> None:
        workflow = build_demo_workflow(ROOT / "data" / "sample" / "recalls.json")
        cases = load_eval_cases(ROOT / "data" / "sample" / "eval_cases.json")
        report = run_faithfulness_suite(workflow, cases)

        self.assertEqual(report["schema_version"], FAITHFULNESS_SCHEMA_VERSION)
        self.assertEqual(report["gate_status"], "pass")
        self.assertEqual(report["case_count"], 3)
        self.assertEqual(report["failed"], 0)
        self.assertEqual(report["metrics"]["unsupported_risk_term_count"], 0)
        self.assertEqual(report["metrics"]["mean_trace_coverage"], 1.0)

    def test_faithfulness_detects_unsupported_risk_terms(self) -> None:
        brief = RiskBrief(
            question="Which records show fire risk?",
            answer="The cpsc record REC-1 shows fire and shock risk.",
            severity="high",
            confidence=0.7,
            citations=[
                Citation(
                    source="cpsc",
                    record_id="REC-1",
                    title="Portable heater fire recall",
                    url="https://example.local/rec-1",
                    text="The portable heater can overheat and cause fire.",
                )
            ],
            trace=[AgentTraceStep(agent="report_writer", decision="wrote", evidence_ids=["REC-1"])],
        )

        result = evaluate_brief_faithfulness("unsupported-risk", brief)

        self.assertFalse(result.passed)
        self.assertEqual(result.unsupported_risk_terms, ["shock"])
        self.assertEqual(result.trace_coverage, 1.0)

    def test_faithfulness_detects_unlinked_source_mentions(self) -> None:
        brief = RiskBrief(
            question="Which records show fire risk?",
            answer="The nhtsa record REC-1 shows fire risk.",
            severity="high",
            confidence=0.7,
            citations=[
                Citation(
                    source="cpsc",
                    record_id="REC-1",
                    title="Portable heater fire recall",
                    url="https://example.local/rec-1",
                    text="The portable heater can overheat and cause fire.",
                )
            ],
            trace=[AgentTraceStep(agent="report_writer", decision="wrote", evidence_ids=["REC-1"])],
        )

        result = evaluate_brief_faithfulness("unlinked-source", brief)

        self.assertFalse(result.passed)
        self.assertEqual(result.unlinked_source_mentions, ["nhtsa"])

    def test_faithfulness_validator_passes_current_repo(self) -> None:
        self.assertEqual(validate_faithfulness_report(ROOT), [])


if __name__ == "__main__":
    unittest.main()
