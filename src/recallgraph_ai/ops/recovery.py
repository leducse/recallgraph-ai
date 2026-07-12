from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from typing import Any

from recallgraph_ai.agents.orchestrator import RecallGraphWorkflow
from recallgraph_ai.ingestion.fixtures import load_fixture_directory
from recallgraph_ai.ingestion.pipeline import records_to_chunks
from recallgraph_ai.retrieval.index import InMemoryHybridIndex
from recallgraph_ai.storage.sqlite_repo import SQLiteRecallRepository


RECOVERY_SCHEMA_VERSION = "recallgraph.recovery.v1"
DEFAULT_RECOVERY_QUESTION = "Which recalled products show fire or burn risk, and what evidence supports that?"
SNAPSHOT_TABLES = (
    "recall_records",
    "evidence_chunks",
    "source_payloads",
    "agent_runs",
    "eval_runs",
    "ingestion_runs",
)


@dataclass(frozen=True)
class RecoveryGate:
    name: str
    passed: bool
    evidence: str
    risk_if_failed: str


def run_local_recovery_drill(
    fixture_root: Path,
    source_db_path: Path,
    restore_db_path: Path,
    snapshot_path: Path,
    question: str = DEFAULT_RECOVERY_QUESTION,
) -> dict[str, Any]:
    source_db_path.unlink(missing_ok=True)
    restore_db_path.unlink(missing_ok=True)

    source_repo = _seed_source_repository(fixture_root, source_db_path, question)
    source_stats = source_repo.stats()
    snapshot = export_sqlite_snapshot(source_db_path)
    snapshot_path.parent.mkdir(parents=True, exist_ok=True)
    snapshot_path.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")

    restored_repo = restore_sqlite_snapshot(snapshot, restore_db_path)
    restored_stats = restored_repo.stats()
    restored_brief = RecallGraphWorkflow(InMemoryHybridIndex(restored_repo.list_chunks())).ask(question)

    gates = [
        RecoveryGate(
            name="source_store_seeded",
            passed=source_stats["records"] >= 4
            and source_stats["chunks"] >= 8
            and source_stats["raw_payloads"] >= 4,
            evidence=(
                f"records={source_stats['records']}; "
                f"chunks={source_stats['chunks']}; raw_payloads={source_stats['raw_payloads']}"
            ),
            risk_if_failed="The recovery drill would not cover the core local data model.",
        ),
        RecoveryGate(
            name="snapshot_written",
            passed=snapshot_path.exists() and snapshot_path.stat().st_size > 0,
            evidence=f"path={snapshot_path}; bytes={snapshot_path.stat().st_size if snapshot_path.exists() else 0}",
            risk_if_failed="No portable backup artifact would exist for restore testing.",
        ),
        RecoveryGate(
            name="snapshot_tables_complete",
            passed=all(table in snapshot["tables"] for table in SNAPSHOT_TABLES),
            evidence=f"tables={sorted(snapshot['tables'])}",
            risk_if_failed="A restore could silently omit operational, evidence, or audit data.",
        ),
        RecoveryGate(
            name="restore_stats_match",
            passed=source_stats == restored_stats,
            evidence=f"source={source_stats}; restored={restored_stats}",
            risk_if_failed="A backup could restore with missing records, chunks, or raw payloads.",
        ),
        RecoveryGate(
            name="restored_query_grounded",
            passed=bool(restored_brief.citations)
            and restored_brief.severity == "high"
            and restored_brief.citations[0].source == "cpsc",
            evidence=(
                f"severity={restored_brief.severity}; "
                f"citations={len(restored_brief.citations)}; "
                f"first_source={restored_brief.citations[0].source if restored_brief.citations else 'none'}"
            ),
            risk_if_failed="The restored store might be present but unusable for the RAG workflow.",
        ),
    ]
    gate_status = "pass" if all(gate.passed for gate in gates) else "fail"
    return {
        "schema_version": RECOVERY_SCHEMA_VERSION,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "project": "RecallGraph AI",
        "mode": "portfolio_with_productionization_patterns",
        "gate_status": gate_status,
        "paths": {
            "fixture_root": str(fixture_root),
            "source_db_path": str(source_db_path),
            "restore_db_path": str(restore_db_path),
            "snapshot_path": str(snapshot_path),
        },
        "source_stats": source_stats,
        "restored_stats": restored_stats,
        "snapshot": {
            "schema_version": snapshot["schema_version"],
            "table_counts": {
                table: len(rows)
                for table, rows in snapshot["tables"].items()
            },
        },
        "restored_brief": {
            "severity": restored_brief.severity,
            "confidence": restored_brief.confidence,
            "citation_count": len(restored_brief.citations),
            "first_citation_source": restored_brief.citations[0].source if restored_brief.citations else None,
        },
        "gates": [asdict(gate) for gate in gates],
        "production_notes": [
            "This is a local public-data recovery drill, not a hosted disaster recovery plan.",
            "The drill validates backup artifact creation, restore completeness, and restored RAG usability.",
            "Production should add scheduled Postgres backups, restore drills, retention policies, and measured RTO/RPO.",
        ],
    }


def export_sqlite_snapshot(db_path: Path) -> dict[str, Any]:
    conn = _connect(db_path)
    try:
        tables = {
            table: _read_table(conn, table)
            for table in SNAPSHOT_TABLES
        }
    finally:
        conn.close()
    return {
        "schema_version": RECOVERY_SCHEMA_VERSION,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "database": "sqlite",
        "tables": tables,
    }


def restore_sqlite_snapshot(snapshot: dict[str, Any], db_path: Path) -> SQLiteRecallRepository:
    repo = SQLiteRecallRepository(db_path)
    repo.initialize()
    conn = _connect(db_path)
    try:
        with conn:
            conn.execute("PRAGMA foreign_keys = OFF")
            for table in reversed(SNAPSHOT_TABLES):
                conn.execute(f"DELETE FROM {table}")
            for table in SNAPSHOT_TABLES:
                _insert_rows(conn, table, snapshot["tables"].get(table, []))
            conn.execute("PRAGMA foreign_keys = ON")
    finally:
        conn.close()
    return repo


def _seed_source_repository(
    fixture_root: Path,
    db_path: Path,
    question: str,
) -> SQLiteRecallRepository:
    fixture_records = load_fixture_directory(fixture_root)
    records = [record for record, _raw in fixture_records]
    chunks = records_to_chunks(records)
    repo = SQLiteRecallRepository(db_path)
    repo.initialize()
    repo.save_records_and_chunks(records, chunks)
    for record, raw in fixture_records:
        repo.save_raw_payload(record.source, record.source_id, raw, record.record_id)
    brief = RecallGraphWorkflow(InMemoryHybridIndex(repo.list_chunks())).ask(question)
    repo.save_risk_brief(brief)
    return repo


def _read_table(conn: sqlite3.Connection, table: str) -> list[dict[str, Any]]:
    rows = conn.execute(f"SELECT * FROM {table} ORDER BY {_order_by(table)}").fetchall()
    return [dict(row) for row in rows]


def _insert_rows(conn: sqlite3.Connection, table: str, rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    columns = list(rows[0])
    placeholders = ", ".join("?" for _column in columns)
    column_sql = ", ".join(columns)
    values = [tuple(row[column] for column in columns) for row in rows]
    conn.executemany(
        f"INSERT INTO {table} ({column_sql}) VALUES ({placeholders})",
        values,
    )


def _order_by(table: str) -> str:
    return {
        "recall_records": "record_id",
        "evidence_chunks": "chunk_id",
        "source_payloads": "source, source_id, payload_hash, payload_id",
        "agent_runs": "run_id",
        "eval_runs": "eval_run_id",
        "ingestion_runs": "run_id",
    }[table]


def _connect(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn
