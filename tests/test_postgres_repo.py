import json
from pathlib import Path
import unittest

from recallgraph_ai.agents.orchestrator import RecallGraphWorkflow
from recallgraph_ai.ingestion.pipeline import load_sample_records, records_to_chunks
from recallgraph_ai.models import EvidenceChunk
from recallgraph_ai.retrieval.index import InMemoryHybridIndex
from recallgraph_ai.storage.postgres_repo import (
    build_agent_run_upsert,
    build_chunk_upsert,
    build_ingestion_run_upsert,
    build_raw_payload_insert,
    build_record_upsert,
)


ROOT = Path(__file__).resolve().parents[1]


class PostgresRepositoryMappingTests(unittest.TestCase):
    def test_record_upsert_uses_jsonb_and_normalizes_fda_date(self) -> None:
        record = load_sample_records(ROOT / "data" / "sample" / "recalls.json")[1]
        sql, params = build_record_upsert(record)
        self.assertIn("INSERT INTO recall_records", sql)
        self.assertIn("%s::jsonb", sql)
        self.assertEqual(params[0], "openfda_food:DEMO-FDA-FOOD-2001")
        self.assertEqual(params[9], "2025-09-12")
        self.assertIn("Crunchy Trails", json.loads(params[5])[0])

    def test_chunk_upsert_maps_metadata(self) -> None:
        chunk = EvidenceChunk(
            chunk_id="cpsc:one:summary",
            record_id="cpsc:one",
            source="cpsc",
            source_id="one",
            title="Recall",
            text="fire hazard",
            url="https://example.local",
            metadata={"hazards": ["fire"]},
        )
        sql, params = build_chunk_upsert(chunk)
        self.assertIn("INSERT INTO evidence_chunks", sql)
        self.assertEqual(params[0], "cpsc:one:summary")
        self.assertEqual(json.loads(params[7])["hazards"], ["fire"])

    def test_raw_payload_insert_is_hash_idempotent(self) -> None:
        sql, params = build_raw_payload_insert("cpsc", "one", {"b": 2, "a": 1}, "cpsc:one")
        second_sql, second_params = build_raw_payload_insert("cpsc", "one", {"a": 1, "b": 2}, "cpsc:one")
        self.assertIn("ON CONFLICT", sql)
        self.assertEqual(sql, second_sql)
        self.assertEqual(params[4], second_params[4])

    def test_agent_run_upsert_matches_sqlite_run_id_shape(self) -> None:
        records = load_sample_records(ROOT / "data" / "sample" / "recalls.json")
        chunks = records_to_chunks(records)
        brief = RecallGraphWorkflow(InMemoryHybridIndex(chunks)).ask("Which products have fire or burn risk?")
        run_id, sql, params = build_agent_run_upsert(brief)
        self.assertTrue(run_id.startswith("run_"))
        self.assertIn("INSERT INTO agent_runs", sql)
        self.assertEqual(params[3], "high")
        self.assertEqual(json.loads(params[5])["severity"], "high")

    def test_ingestion_run_upsert_maps_summary_json(self) -> None:
        sql, params = build_ingestion_run_upsert(
            "backfill_fixture_first",
            "all_sources",
            "success",
            {"records": 4, "chunks": 8},
        )
        self.assertIn("INSERT INTO ingestion_runs", sql)
        self.assertIn("ON CONFLICT", sql)
        self.assertEqual(params[0], "backfill_fixture_first")
        self.assertEqual(json.loads(params[3])["records"], 4)


if __name__ == "__main__":
    unittest.main()
