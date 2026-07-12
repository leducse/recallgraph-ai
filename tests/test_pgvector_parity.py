from pathlib import Path
import unittest

from recallgraph_ai.evaluation.retrieval import RetrievalEvalCase
from recallgraph_ai.ingestion.pipeline import load_sample_records, records_to_chunks
from scripts.validate_pgvector_parity import (
    _overlap_tsquery,
    build_pgvector_parity_report,
    build_seed_sql,
    evaluate_pgvector_case,
)


ROOT = Path(__file__).resolve().parents[1]


class PgvectorParityTests(unittest.TestCase):
    def test_seed_sql_loads_records_and_chunks(self) -> None:
        records = load_sample_records(ROOT / "data" / "sample" / "recalls.json")
        chunks = records_to_chunks(records)
        sql = build_seed_sql(records, chunks)
        self.assertIn("TRUNCATE TABLE", sql)
        self.assertIn("INSERT INTO recall_records", sql)
        self.assertIn("INSERT INTO evidence_chunks", sql)
        self.assertIn("'[\"fire\", \"burn\", \"overheat\"]'::jsonb", sql)
        self.assertIn("cpsc:DEMO-CPSC-1001:summary", sql)

    def test_case_evaluation_requires_first_rank_match(self) -> None:
        case = RetrievalEvalCase(
            case_id="fire",
            query="fire",
            expected_record_ids=["cpsc:DEMO-CPSC-1001"],
            top_k=2,
        )
        result = evaluate_pgvector_case(case, ["openfda_device:DEMO-FDA-DEVICE-3001", "cpsc:DEMO-CPSC-1001"])
        self.assertFalse(result.passed)
        self.assertEqual(result.recall_at_k, 1.0)
        self.assertEqual(result.reciprocal_rank, 0.5)

    def test_overlap_tsquery_matches_local_token_semantics(self) -> None:
        self.assertEqual(
            _overlap_tsquery("vehicle rear suspension control arm crash risk"),
            "vehicle | rear | suspension | control | arm | crash | risk",
        )

    def test_report_passes_with_schema_and_case_parity(self) -> None:
        case = RetrievalEvalCase(
            case_id="fire",
            query="fire",
            expected_record_ids=["cpsc:DEMO-CPSC-1001"],
            top_k=2,
        )
        report = build_pgvector_parity_report(
            {
                "vector_extension": True,
                "embedding_type": "vector",
                "text_search_type": "tsvector",
                "record_count": 4,
                "chunk_count": 8,
            },
            [case],
            lambda _: ["cpsc:DEMO-CPSC-1001"],
        )
        self.assertEqual(report["gate_status"], "pass")
        self.assertEqual(report["metrics"]["mean_recall_at_k"], 1.0)
        self.assertEqual(report["metrics"]["mean_reciprocal_rank"], 1.0)


if __name__ == "__main__":
    unittest.main()
