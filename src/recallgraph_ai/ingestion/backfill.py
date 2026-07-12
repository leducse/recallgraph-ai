from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, datetime
import json
from pathlib import Path
from typing import Any
from uuid import uuid4

from recallgraph_ai.ingestion.fixtures import load_fixture_directory
from recallgraph_ai.ingestion.pipeline import records_to_chunks
from recallgraph_ai.ingestion.sources import configured_sources
from recallgraph_ai.storage.sqlite_repo import SQLiteRecallRepository


BACKFILL_SCHEMA_VERSION = "recallgraph.backfill.v1"


@dataclass(frozen=True)
class BackfillAttempt:
    run_id: str
    status: str
    fixture_records_loaded: int
    chunks_built: int
    source_counts: dict[str, int]
    stats_after: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class BackfillGate:
    name: str
    passed: bool
    evidence: str
    risk_if_failed: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def run_fixture_backfill_once(
    fixture_root: Path,
    db_path: Path,
    *,
    run_id: str | None = None,
) -> BackfillAttempt:
    fixture_records = load_fixture_directory(fixture_root)
    records = [record for record, _raw in fixture_records]
    chunks = records_to_chunks(records)
    source_counts = _source_counts(records)

    repo = SQLiteRecallRepository(db_path)
    repo.initialize()
    repo.save_records_and_chunks(records, chunks)
    for record, raw in fixture_records:
        repo.save_raw_payload(record.source, record.source_id, raw, record.record_id)

    status = "success"
    attempt = BackfillAttempt(
        run_id=run_id or f"backfill_{uuid4().hex[:12]}",
        status=status,
        fixture_records_loaded=len(records),
        chunks_built=len(chunks),
        source_counts=source_counts,
        stats_after=repo.stats(),
    )
    repo.save_ingestion_run(
        attempt.run_id,
        "all_sources",
        status,
        {
            "schema_version": BACKFILL_SCHEMA_VERSION,
            "fixture_root": str(fixture_root),
            "fixture_records_loaded": attempt.fixture_records_loaded,
            "chunks_built": attempt.chunks_built,
            "source_counts": attempt.source_counts,
            "stats_after": attempt.stats_after,
        },
    )
    return attempt


def run_local_backfill_drill(
    fixture_root: Path,
    db_path: Path,
    *,
    report_path: Path | None = None,
) -> dict[str, Any]:
    db_path.unlink(missing_ok=True)
    first = run_fixture_backfill_once(fixture_root, db_path, run_id="backfill_fixture_first")
    second = run_fixture_backfill_once(fixture_root, db_path, run_id="backfill_fixture_second")
    ingestion_run_count = _count_ingestion_runs(db_path)
    configured = sorted(source.name for source in configured_sources())
    observed = sorted(first.source_counts)
    gates = [
        BackfillGate(
            name="fixtures_loaded",
            passed=first.fixture_records_loaded >= len(configured),
            evidence=f"fixture_records_loaded={first.fixture_records_loaded}; configured_sources={len(configured)}",
            risk_if_failed="The local worker would not cover all configured source adapters.",
        ),
        BackfillGate(
            name="configured_sources_covered",
            passed=observed == configured,
            evidence=f"observed={observed}; configured={configured}",
            risk_if_failed="A production backfill could silently skip an expected source.",
        ),
        BackfillGate(
            name="records_chunks_payloads_written",
            passed=first.stats_after["records"] >= 4
            and first.stats_after["chunks"] >= 8
            and first.stats_after["raw_payloads"] >= 4,
            evidence=(
                f"records={first.stats_after['records']}; "
                f"chunks={first.stats_after['chunks']}; raw_payloads={first.stats_after['raw_payloads']}"
            ),
            risk_if_failed="Backfill output would be unusable for retrieval, audit, or recovery.",
        ),
        BackfillGate(
            name="idempotent_rerun",
            passed=first.stats_after == second.stats_after,
            evidence=f"first={first.stats_after}; second={second.stats_after}",
            risk_if_failed="Retries or scheduled reruns could duplicate records, chunks, or raw payloads.",
        ),
        BackfillGate(
            name="ingestion_run_history_written",
            passed=ingestion_run_count >= 2,
            evidence=f"ingestion_run_count={ingestion_run_count}",
            risk_if_failed="Operators would not have run-level evidence for backfills and retries.",
        ),
    ]
    report = {
        "schema_version": BACKFILL_SCHEMA_VERSION,
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "project": "RecallGraph AI",
        "mode": "portfolio_with_productionization_patterns",
        "gate_status": "pass" if all(gate.passed for gate in gates) else "fail",
        "paths": {
            "fixture_root": str(fixture_root),
            "db_path": str(db_path),
        },
        "attempts": [first.to_dict(), second.to_dict()],
        "ingestion_run_count": ingestion_run_count,
        "gates": [gate.to_dict() for gate in gates],
        "production_notes": [
            "This is a local fixture backfill drill, not a live scheduled worker.",
            "The drill validates source coverage, idempotent reruns, raw payload persistence, and run history.",
            "Production should add queues, retry/DLQ policy, persistent source cursor state, and worker concurrency controls.",
        ],
    }
    if report_path:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def _source_counts(records) -> dict[str, int]:
    counts: dict[str, int] = {}
    for record in records:
        counts[record.source] = counts.get(record.source, 0) + 1
    return dict(sorted(counts.items()))


def _count_ingestion_runs(db_path: Path) -> int:
    import sqlite3

    conn = sqlite3.connect(db_path)
    try:
        return conn.execute("SELECT COUNT(*) FROM ingestion_runs").fetchone()[0]
    finally:
        conn.close()
