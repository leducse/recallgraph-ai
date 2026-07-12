from pathlib import Path
import tempfile
import unittest

from recallgraph_ai.ops.recovery import (
    RECOVERY_SCHEMA_VERSION,
    export_sqlite_snapshot,
    restore_sqlite_snapshot,
    run_local_recovery_drill,
)


ROOT = Path(__file__).resolve().parents[1]


class RecoveryDrillTests(unittest.TestCase):
    def test_local_recovery_drill_restores_queryable_store(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            report = run_local_recovery_drill(
                fixture_root=ROOT / "data" / "fixtures",
                source_db_path=tmp / "source.sqlite",
                restore_db_path=tmp / "restored.sqlite",
                snapshot_path=tmp / "snapshot.json",
            )

        self.assertEqual(report["schema_version"], RECOVERY_SCHEMA_VERSION)
        self.assertEqual(report["gate_status"], "pass")
        self.assertEqual(report["source_stats"], report["restored_stats"])
        self.assertEqual(report["snapshot"]["table_counts"]["recall_records"], 4)
        self.assertEqual(report["snapshot"]["table_counts"]["source_payloads"], 4)
        self.assertEqual(report["restored_brief"]["first_citation_source"], "cpsc")

    def test_snapshot_restore_preserves_table_counts(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            run_local_recovery_drill(
                fixture_root=ROOT / "data" / "fixtures",
                source_db_path=tmp / "source.sqlite",
                restore_db_path=tmp / "restored.sqlite",
                snapshot_path=tmp / "snapshot.json",
            )
            snapshot = export_sqlite_snapshot(tmp / "source.sqlite")
            repo = restore_sqlite_snapshot(snapshot, tmp / "second_restore.sqlite")
            stats = repo.stats()

        self.assertEqual(stats["records"], 4)
        self.assertEqual(stats["chunks"], 8)
        self.assertEqual(stats["raw_payloads"], 4)


if __name__ == "__main__":
    unittest.main()
