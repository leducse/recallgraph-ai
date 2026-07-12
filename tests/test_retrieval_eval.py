from pathlib import Path
import unittest

from recallgraph_ai.cli import build_demo_index
from recallgraph_ai.evaluation.retrieval import (
    RETRIEVAL_SCHEMA_VERSION,
    RetrievalEvalCase,
    evaluate_retrieval_case,
    load_retrieval_eval_cases,
    run_retrieval_eval_suite,
)
from scripts.validate_retrieval_report import validate_retrieval_report


ROOT = Path(__file__).resolve().parents[1]


class RetrievalEvalTests(unittest.TestCase):
    def test_sample_retrieval_suite_passes(self) -> None:
        index = build_demo_index(ROOT / "data" / "sample" / "recalls.json")
        cases = load_retrieval_eval_cases(ROOT / "data" / "sample" / "retrieval_cases.json")
        report = run_retrieval_eval_suite(index, cases)

        self.assertEqual(report["schema_version"], RETRIEVAL_SCHEMA_VERSION)
        self.assertEqual(report["gate_status"], "pass")
        self.assertEqual(report["case_count"], 4)
        self.assertEqual(report["metrics"]["mean_recall_at_k"], 1.0)
        self.assertEqual(report["metrics"]["mean_reciprocal_rank"], 1.0)

    def test_retrieval_case_reports_missed_expected_record(self) -> None:
        index = build_demo_index(ROOT / "data" / "sample" / "recalls.json")
        case = RetrievalEvalCase(
            case_id="missing-record",
            query="portable battery fire burn overheat power bank",
            expected_record_ids=["cpsc:DOES-NOT-EXIST"],
            top_k=5,
        )

        result = evaluate_retrieval_case(index, case)

        self.assertFalse(result.passed)
        self.assertEqual(result.recall_at_k, 0.0)
        self.assertEqual(result.reciprocal_rank, 0.0)
        self.assertEqual(result.missed_record_ids, ["cpsc:DOES-NOT-EXIST"])

    def test_retrieval_validator_passes_current_repo(self) -> None:
        self.assertEqual(validate_retrieval_report(ROOT), [])


if __name__ == "__main__":
    unittest.main()
