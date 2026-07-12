from __future__ import annotations

import argparse
from pathlib import Path

from recallgraph_ai.storage.migration_check import validate_migration_file


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate the pgvector migration shape without a live database")
    parser.add_argument(
        "migration",
        nargs="?",
        type=Path,
        default=Path("db/migrations/001_init_pgvector.sql"),
    )
    args = parser.parse_args()
    missing = validate_migration_file(args.migration)
    if missing:
        for snippet in missing:
            print(f"missing required migration snippet: {snippet}")
        raise SystemExit(1)
    print(f"migration static check passed: {args.migration}")


if __name__ == "__main__":
    main()

