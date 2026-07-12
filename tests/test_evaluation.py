from pathlib import Path
import unittest

from recallgraph_ai.cli import build_demo_workflow
from recallgraph_ai.evaluation.harness import load_eval_cases, run_eval_suite


ROOT = Path(__file__).resolve().parents[1]


class EvaluationTests(unittest.TestCase):
    def test_sample_eval_suite_passes(self) -> None:
        workflow = build_demo_workflow(ROOT / "data" / "sample" / "recalls.json")
        cases = load_eval_cases(ROOT / "data" / "sample" / "eval_cases.json")
        summary = run_eval_suite(workflow, cases)
        self.assertEqual(summary.case_count, 3)
        self.assertEqual(summary.failed, 0)
        self.assertGreaterEqual(summary.mean_expected_term_coverage, 0.6)


if __name__ == "__main__":
    unittest.main()

