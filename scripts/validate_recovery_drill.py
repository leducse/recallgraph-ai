from __future__ import annotations

import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from recallgraph_ai.ops.recovery import run_local_recovery_drill  # noqa: E402


def validate_recovery_drill(root: Path = ROOT) -> list[str]:
    report = run_local_recovery_drill(
        fixture_root=root / "data" / "fixtures",
        source_db_path=root / "data" / "local" / "recovery_source.sqlite",
        restore_db_path=root / "data" / "local" / "recovery_restored.sqlite",
        snapshot_path=root / "outputs" / "recovery_snapshot.json",
    )
    failures = [
        f"{gate['name']} failed: {gate['evidence']}"
        for gate in report["gates"]
        if not gate["passed"]
    ]
    return failures


def main() -> None:
    report = run_local_recovery_drill(
        fixture_root=ROOT / "data" / "fixtures",
        source_db_path=ROOT / "data" / "local" / "recovery_source.sqlite",
        restore_db_path=ROOT / "data" / "local" / "recovery_restored.sqlite",
        snapshot_path=ROOT / "outputs" / "recovery_snapshot.json",
    )
    print(json.dumps(report, indent=2))
    failures = [
        f"{gate['name']} failed: {gate['evidence']}"
        for gate in report["gates"]
        if not gate["passed"]
    ]
    if failures:
        raise SystemExit("; ".join(failures))


if __name__ == "__main__":
    main()
