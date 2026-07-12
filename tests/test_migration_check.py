from pathlib import Path
import unittest

from recallgraph_ai.storage.migration_check import validate_migration_file


ROOT = Path(__file__).resolve().parents[1]


class MigrationCheckTests(unittest.TestCase):
    def test_pgvector_migration_contains_required_objects(self) -> None:
        missing = validate_migration_file(ROOT / "db" / "migrations" / "001_init_pgvector.sql")
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()

