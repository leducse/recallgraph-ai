from __future__ import annotations

import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from recallgraph_ai.ops.readiness import build_release_readiness_report  # noqa: E402


def validate_readiness_report(root: Path = ROOT) -> list[str]:
    report = build_release_readiness_report(project_root=root)
    failures = []
    if not report["local_demo_ready"]:
        failures.append(f"local demo readiness failed: {report['summary']['failed_required_gates']}")
    if report["production_ready"]:
        failures.append("production_ready must remain false for the local portfolio demo")
    return failures


def main() -> None:
    report = build_release_readiness_report(project_root=ROOT)
    print(json.dumps(report, indent=2))
    failures = validate_readiness_report(ROOT)
    if failures:
        raise SystemExit("; ".join(failures))


if __name__ == "__main__":
    main()
