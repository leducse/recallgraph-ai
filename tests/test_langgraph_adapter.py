import importlib.util
import json
from pathlib import Path
import unittest

from recallgraph_ai.agents.langgraph_adapter import (
    LANGGRAPH_EDGES,
    MissingLangGraphDependency,
    create_langgraph_app,
    graph_contract_as_dict,
    graph_specs_as_dicts,
    initial_state,
    invoke_langgraph_workflow,
)
from recallgraph_ai.cli import build_demo_workflow


ROOT = Path(__file__).resolve().parents[1]


class LangGraphAdapterTests(unittest.TestCase):
    def test_graph_spec_matches_deterministic_workflow_sequence(self) -> None:
        specs = graph_specs_as_dicts()
        self.assertEqual(
            [spec["name"] for spec in specs],
            [
                "planner",
                "retrieval_agent",
                "evidence_verifier",
                "risk_scorer",
                "report_writer",
            ],
        )
        self.assertEqual(
            LANGGRAPH_EDGES,
            [
                ("planner", "retrieval_agent"),
                ("retrieval_agent", "evidence_verifier"),
                ("evidence_verifier", "risk_scorer"),
                ("risk_scorer", "report_writer"),
            ],
        )

    def test_graph_contract_is_json_serializable_and_dependency_gated(self) -> None:
        contract = graph_contract_as_dict()
        encoded = json.dumps(contract)
        self.assertIn("optional_langgraph", encoded)
        self.assertIn("python -m pip install -e '.[agents]'", encoded)
        self.assertEqual(contract["entrypoint"], "planner")
        self.assertEqual(contract["terminal_node"], "report_writer")

    def test_initial_state_is_explicit(self) -> None:
        state = initial_state("Which products have fire risk?", top_k=3, source_filters=["cpsc"])
        self.assertEqual(state["question"], "Which products have fire risk?")
        self.assertEqual(state["top_k"], 3)
        self.assertEqual(state["source_filters"], ["cpsc"])
        self.assertEqual(state["trace"], [])

    def test_missing_dependency_is_explicit_when_langgraph_unavailable(self) -> None:
        if importlib.util.find_spec("langgraph"):
            self.skipTest("LangGraph is installed in this environment")
        workflow = build_demo_workflow(ROOT / "data" / "sample" / "recalls.json")
        with self.assertRaises(MissingLangGraphDependency) as context:
            create_langgraph_app(workflow)
        self.assertIn("python -m pip install -e '.[agents]'", str(context.exception))

    def test_langgraph_runtime_when_dependency_is_available(self) -> None:
        if not importlib.util.find_spec("langgraph"):
            self.skipTest("LangGraph is not installed in this environment")
        workflow = build_demo_workflow(ROOT / "data" / "sample" / "recalls.json")
        brief = invoke_langgraph_workflow(workflow, "Which products show fire or burn risk?")
        self.assertEqual(brief.severity, "high")
        self.assertGreaterEqual(len(brief.citations), 1)


if __name__ == "__main__":
    unittest.main()
