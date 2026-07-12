from pathlib import Path
import tempfile
import unittest

from recallgraph_ai.agents.orchestrator import RecallGraphWorkflow
from recallgraph_ai.ingestion.pipeline import load_sample_records, records_to_chunks
from recallgraph_ai.retrieval.index import InMemoryHybridIndex
from recallgraph_ai.storage.sqlite_repo import SQLiteRecallRepository


ROOT = Path(__file__).resolve().parents[1]


class StorageTests(unittest.TestCase):
    def test_repository_persists_records_chunks_and_agent_run(self) -> None:
        records = load_sample_records(ROOT / "data" / "sample" / "recalls.json")
        chunks = records_to_chunks(records)
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = SQLiteRecallRepository(Path(tmpdir) / "recallgraph.sqlite")
            repo.initialize()
            repo.save_records_and_chunks(records, chunks)
            restored_chunks = repo.list_chunks()
            workflow = RecallGraphWorkflow(InMemoryHybridIndex(restored_chunks))
            brief = workflow.ask("Which products have fire or burn risk?")
            run_id = repo.save_risk_brief(brief)
            stats = repo.stats()

        self.assertEqual(stats["records"], 4)
        self.assertGreaterEqual(stats["chunks"], 4)
        self.assertEqual(stats["sources"]["cpsc"], 1)
        self.assertTrue(run_id.startswith("run_"))
        self.assertEqual(brief.citations[0].source, "cpsc")


if __name__ == "__main__":
    unittest.main()

