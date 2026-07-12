import json
from pathlib import Path
import tempfile
import unittest

from recallgraph_ai.ops.portfolio_bundle import (
    BUNDLE_SCHEMA_VERSION,
    build_portfolio_bundle,
)


ROOT = Path(__file__).resolve().parents[1]


class PortfolioBundleTests(unittest.TestCase):
    def test_bundle_writes_expected_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            output_dir = Path(tmpdir) / "bundle"
            manifest = build_portfolio_bundle(
                output_dir=output_dir,
                sample_path=ROOT / "data" / "sample" / "recalls.json",
                eval_path=ROOT / "data" / "sample" / "eval_cases.json",
            )

            self.assertEqual(manifest["schema_version"], BUNDLE_SCHEMA_VERSION)
            self.assertTrue(manifest["quality"]["local_demo_ready"])
            self.assertFalse(manifest["quality"]["production_ready"])
            self.assertEqual(manifest["quality"]["retrieval_gate_status"], "pass")
            self.assertEqual(manifest["quality"]["eval_gate_status"], "pass")
            self.assertEqual(manifest["quality"]["faithfulness_gate_status"], "pass")
            self.assertEqual(manifest["quality"]["citation_count"], 1)
            self.assertGreaterEqual(manifest["quality"]["trace_span_count"], 6)

            expected_files = {
                "manifest.json",
                "risk_brief.json",
                "readiness_report.json",
                "eval_summary.json",
                "eval_report.json",
                "faithfulness_report.json",
                "retrieval_report.json",
                "trace_envelope.json",
                "trace_spans.jsonl",
                "agent_graph.json",
                "sources.json",
                "portfolio_summary.md",
                "workbench.html",
            }
            self.assertEqual({path.name for path in output_dir.iterdir()}, expected_files)

            risk_brief = json.loads((output_dir / "risk_brief.json").read_text(encoding="utf-8"))
            self.assertEqual(risk_brief["severity"], "high")
            self.assertEqual(risk_brief["citations"][0]["source"], "cpsc")

            summary = (output_dir / "portfolio_summary.md").read_text(encoding="utf-8")
            self.assertIn("RecallGraph AI Portfolio Bundle", summary)
            self.assertIn("Release Readiness", summary)
            self.assertIn("Retrieval Gates", summary)
            self.assertIn("Faithfulness Gates", summary)
            self.assertIn("Interview Talk Track", summary)

            workbench = (output_dir / "workbench.html").read_text(encoding="utf-8")
            self.assertIn("RecallGraph AI Workbench", workbench)
            self.assertIn("bundle-data", workbench)
            self.assertIn("Risk Brief", workbench)
            self.assertIn("Release Readiness", workbench)
            self.assertIn("Retrieval Quality", workbench)
            self.assertIn("Citation Faithfulness", workbench)


if __name__ == "__main__":
    unittest.main()
