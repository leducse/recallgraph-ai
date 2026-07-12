from pathlib import Path
import tempfile
import unittest

from recallgraph_ai.ingestion.fixtures import load_fixture_directory, load_source_fixture
from recallgraph_ai.storage.sqlite_repo import SQLiteRecallRepository


ROOT = Path(__file__).resolve().parents[1]


class FixtureNormalizationTests(unittest.TestCase):
    def test_cpsc_fixture_normalizes_to_record(self) -> None:
        records = load_source_fixture(ROOT / "data" / "fixtures" / "cpsc" / "demo_power_recall.json", "cpsc")
        record, raw = records[0]
        self.assertEqual(record.source, "cpsc")
        self.assertEqual(record.source_id, "DEMO-CPSC-1001")
        self.assertIn("fire", record.hazards)
        self.assertIn("RecallID", raw)

    def test_openfda_device_fixture_normalizes_to_record(self) -> None:
        records = load_source_fixture(
            ROOT / "data" / "fixtures" / "openfda_device" / "infusion_pump_battery.json",
            "openfda_device",
        )
        record, raw = records[0]
        self.assertEqual(record.source, "openfda_device")
        self.assertEqual(record.source_id, "DEMO-FDA-DEVICE-3001")
        self.assertEqual(record.organization, "CardioFlow Medical")
        self.assertIn("battery", " ".join(record.hazards).lower())
        self.assertIn("recall_number", raw)

    def test_fixture_directory_loads_multiple_sources(self) -> None:
        records = load_fixture_directory(ROOT / "data" / "fixtures")
        sources = {record.source for record, _ in records}
        self.assertEqual(sources, {"cpsc", "openfda_food", "openfda_device", "nhtsa"})

    def test_raw_fixture_payload_can_be_persisted(self) -> None:
        records = load_fixture_directory(ROOT / "data" / "fixtures")
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = SQLiteRecallRepository(Path(tmpdir) / "fixtures.sqlite")
            repo.initialize()
            for record, raw in records:
                repo.save_record(record)
                repo.save_raw_payload(record.source, record.source_id, raw, record.record_id)
            stats = repo.stats()

        self.assertEqual(stats["records"], 4)
        self.assertEqual(stats["raw_payloads"], 4)


if __name__ == "__main__":
    unittest.main()
