from pathlib import Path
import unittest

from recallgraph_ai.cli import build_demo_workflow


ROOT = Path(__file__).resolve().parents[1]


class AgentWorkflowTests(unittest.TestCase):
    def test_workflow_returns_cited_fire_brief(self) -> None:
        workflow = build_demo_workflow(ROOT / "data" / "sample" / "recalls.json")
        brief = workflow.ask("Which products show fire or burn risk?", top_k=5)
        self.assertEqual(brief.severity, "high")
        self.assertGreaterEqual(len(brief.citations), 1)
        self.assertEqual(brief.citations[0].source, "cpsc")
        self.assertTrue(any(step.agent == "evidence_verifier" for step in brief.trace))

    def test_workflow_can_filter_sources(self) -> None:
        workflow = build_demo_workflow(ROOT / "data" / "sample" / "recalls.json")
        brief = workflow.ask("battery failure infusion pump", source_filters=["openfda_device"])
        self.assertGreaterEqual(len(brief.citations), 1)
        self.assertTrue(all(citation.source == "openfda_device" for citation in brief.citations))


if __name__ == "__main__":
    unittest.main()

