from pathlib import Path
import unittest

from recallgraph_ai.ops.readiness import (
    READINESS_SCHEMA_VERSION,
    ReadinessGate,
    build_release_readiness_report,
    summarize_readiness_gates,
)
from scripts.validate_readiness_report import validate_readiness_report


ROOT = Path(__file__).resolve().parents[1]


class ReadinessTests(unittest.TestCase):
    def test_release_readiness_passes_for_local_demo(self) -> None:
        report = build_release_readiness_report(
            project_root=ROOT,
            performance_iterations=1,
        )

        self.assertEqual(report["schema_version"], READINESS_SCHEMA_VERSION)
        self.assertTrue(report["local_demo_ready"])
        self.assertFalse(report["production_ready"])
        self.assertEqual(report["summary"]["required_failed"], 0)
        self.assertEqual(report["summary"]["advisory_warnings"], 0)
        self.assertEqual(report["component_metrics"]["source_health"]["ready_source_count"], 4)
        self.assertIn("retrieval_quality", {gate["name"] for gate in report["gates"]})
        self.assertIn("hosted_security_controls", {gate["name"] for gate in report["gates"]})

    def test_required_gate_failure_blocks_readiness_summary(self) -> None:
        gates = [
            ReadinessGate(
                name="passing_required",
                category="test",
                severity="required",
                status="pass",
                evidence="ok",
                risk_if_failed="none",
                source="unit",
            ),
            ReadinessGate(
                name="failing_required",
                category="test",
                severity="required",
                status="fail",
                evidence="bad",
                risk_if_failed="blocks release",
                source="unit",
            ),
            ReadinessGate(
                name="warning_advisory",
                category="test",
                severity="advisory",
                status="warn",
                evidence="degraded",
                risk_if_failed="limited coverage",
                source="unit",
            ),
        ]

        summary = summarize_readiness_gates(gates)

        self.assertEqual(summary["required_count"], 2)
        self.assertEqual(summary["required_failed"], 1)
        self.assertEqual(summary["failed_required_gates"], ["failing_required"])
        self.assertEqual(summary["advisory_warnings"], 1)

    def test_readiness_validator_passes_current_repo(self) -> None:
        self.assertEqual(validate_readiness_report(ROOT), [])


if __name__ == "__main__":
    unittest.main()
