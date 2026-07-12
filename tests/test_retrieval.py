from pathlib import Path
import unittest

from recallgraph_ai.ingestion.pipeline import load_sample_records, records_to_chunks
from recallgraph_ai.retrieval.index import InMemoryHybridIndex, tokenize


ROOT = Path(__file__).resolve().parents[1]


class RetrievalTests(unittest.TestCase):
    def setUp(self) -> None:
        records = load_sample_records(ROOT / "data" / "sample" / "recalls.json")
        self.index = InMemoryHybridIndex(records_to_chunks(records))

    def test_tokenize_removes_common_words(self) -> None:
        self.assertEqual(tokenize("Which products have fire or burn risk?"), ["products", "fire", "burn", "risk"])

    def test_search_finds_fire_recall(self) -> None:
        hits = self.index.search("fire burn overheat power bank", top_k=3)
        self.assertTrue(hits)
        self.assertEqual(hits[0].chunk.source, "cpsc")
        self.assertIn("fire", hits[0].matched_terms)

    def test_source_filter_limits_results(self) -> None:
        hits = self.index.search("battery failure pump", top_k=3, source_filters=["openfda_device"])
        self.assertTrue(hits)
        self.assertTrue(all(hit.chunk.source == "openfda_device" for hit in hits))


if __name__ == "__main__":
    unittest.main()

