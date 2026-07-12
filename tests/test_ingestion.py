from pathlib import Path
import unittest

from recallgraph_ai.ingestion.pipeline import load_sample_records, records_to_chunks


ROOT = Path(__file__).resolve().parents[1]


class IngestionTests(unittest.TestCase):
    def test_loads_sample_records(self) -> None:
        records = load_sample_records(ROOT / "data" / "sample" / "recalls.json")
        self.assertEqual(len(records), 4)
        self.assertEqual(records[0].source, "cpsc")
        self.assertIn("fire", records[0].hazards)

    def test_records_to_chunks_preserves_metadata(self) -> None:
        records = load_sample_records(ROOT / "data" / "sample" / "recalls.json")
        chunks = records_to_chunks(records)
        self.assertGreaterEqual(len(chunks), len(records))
        first = chunks[0]
        self.assertIn("recall_class", first.metadata)
        self.assertTrue(first.chunk_id.endswith(":summary"))


if __name__ == "__main__":
    unittest.main()

