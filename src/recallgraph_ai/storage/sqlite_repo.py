from __future__ import annotations

from contextlib import contextmanager
import json
import hashlib
import sqlite3
from pathlib import Path
from typing import Any

from recallgraph_ai.models import EvidenceChunk, RecallRecord, RiskBrief


class SQLiteRecallRepository:
    """Local durable store that mirrors the production Postgres shape."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    def initialize(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as conn:
            conn.executescript(SQLITE_SCHEMA)
            self._ensure_source_payload_hash(conn)

    def save_record(self, record: RecallRecord) -> None:
        with self._connection() as conn:
            conn.execute(
                """
                INSERT INTO recall_records (
                    record_id, source, source_id, title, organization,
                    product_names_json, categories_json, hazards_json,
                    recall_class, event_date, url, description, remedy,
                    distribution, images_json, metadata_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(record_id) DO UPDATE SET
                    title=excluded.title,
                    organization=excluded.organization,
                    product_names_json=excluded.product_names_json,
                    categories_json=excluded.categories_json,
                    hazards_json=excluded.hazards_json,
                    recall_class=excluded.recall_class,
                    event_date=excluded.event_date,
                    url=excluded.url,
                    description=excluded.description,
                    remedy=excluded.remedy,
                    distribution=excluded.distribution,
                    images_json=excluded.images_json,
                    metadata_json=excluded.metadata_json,
                    updated_at=CURRENT_TIMESTAMP
                """,
                (
                    record.record_id,
                    record.source,
                    record.source_id,
                    record.title,
                    record.organization,
                    _json(record.product_names),
                    _json(record.categories),
                    _json(record.hazards),
                    record.recall_class,
                    record.event_date,
                    record.url,
                    record.description,
                    record.remedy,
                    record.distribution,
                    _json(record.images),
                    _json(record.metadata),
                ),
            )

    def save_chunk(self, chunk: EvidenceChunk) -> None:
        with self._connection() as conn:
            conn.execute(
                """
                INSERT INTO evidence_chunks (
                    chunk_id, record_id, source, source_id, title,
                    text, url, metadata_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(chunk_id) DO UPDATE SET
                    title=excluded.title,
                    text=excluded.text,
                    url=excluded.url,
                    metadata_json=excluded.metadata_json,
                    updated_at=CURRENT_TIMESTAMP
                """,
                (
                    chunk.chunk_id,
                    chunk.record_id,
                    chunk.source,
                    chunk.source_id,
                    chunk.title,
                    chunk.text,
                    chunk.url,
                    _json(chunk.metadata),
                ),
            )

    def save_records_and_chunks(self, records: list[RecallRecord], chunks: list[EvidenceChunk]) -> None:
        for record in records:
            self.save_record(record)
        for chunk in chunks:
            self.save_chunk(chunk)

    def save_raw_payload(self, source: str, source_id: str, payload: dict[str, Any], normalized_record_id: str) -> None:
        payload_json = _json(payload)
        payload_hash = _hash(payload_json)
        with self._connection() as conn:
            existing = conn.execute(
                """
                SELECT payload_id
                FROM source_payloads
                WHERE source = ?
                  AND source_id = ?
                  AND normalized_record_id = ?
                  AND payload_hash = ?
                LIMIT 1
                """,
                (source, source_id, normalized_record_id, payload_hash),
            ).fetchone()
            if existing:
                return
            conn.execute(
                """
                INSERT INTO source_payloads (
                    source, source_id, payload_json, payload_hash, normalized_record_id
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (source, source_id, payload_json, payload_hash, normalized_record_id),
            )

    def save_risk_brief(self, brief: RiskBrief) -> str:
        run_id = f"run_{_hash(brief.question + brief.answer)[:12]}"
        with self._connection() as conn:
            conn.execute(
                """
                INSERT INTO agent_runs (
                    run_id, question, answer, severity, confidence, response_json
                )
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(run_id) DO UPDATE SET
                    response_json=excluded.response_json,
                    updated_at=CURRENT_TIMESTAMP
                """,
                (
                    run_id,
                    brief.question,
                    brief.answer,
                    brief.severity,
                    brief.confidence,
                    _json(brief.to_dict()),
                ),
            )
        return run_id

    def save_ingestion_run(self, run_id: str, source: str, status: str, summary: dict[str, Any]) -> None:
        with self._connection() as conn:
            conn.execute(
                """
                INSERT INTO ingestion_runs (
                    run_id, source, status, summary_json
                )
                VALUES (?, ?, ?, ?)
                ON CONFLICT(run_id) DO UPDATE SET
                    status=excluded.status,
                    summary_json=excluded.summary_json,
                    updated_at=CURRENT_TIMESTAMP
                """,
                (run_id, source, status, _json(summary)),
            )

    def list_chunks(self) -> list[EvidenceChunk]:
        with self._connection() as conn:
            rows = conn.execute(
                """
                SELECT chunk_id, record_id, source, source_id, title, text, url, metadata_json
                FROM evidence_chunks
                ORDER BY source, source_id, chunk_id
                """
            ).fetchall()
        return [
            EvidenceChunk(
                chunk_id=row["chunk_id"],
                record_id=row["record_id"],
                source=row["source"],
                source_id=row["source_id"],
                title=row["title"],
                text=row["text"],
                url=row["url"],
                metadata=json.loads(row["metadata_json"]),
            )
            for row in rows
        ]

    def stats(self) -> dict[str, Any]:
        with self._connection() as conn:
            record_count = conn.execute("SELECT COUNT(*) AS count FROM recall_records").fetchone()["count"]
            chunk_count = conn.execute("SELECT COUNT(*) AS count FROM evidence_chunks").fetchone()["count"]
            source_rows = conn.execute(
                """
                SELECT source, COUNT(*) AS count
                FROM recall_records
                GROUP BY source
                ORDER BY source
                """
            ).fetchall()
            raw_payload_count = conn.execute(
                """
                SELECT COUNT(DISTINCT source || ':' || source_id || ':' || payload_hash) AS count
                FROM source_payloads
                """
            ).fetchone()["count"]
        return {
            "records": record_count,
            "chunks": chunk_count,
            "raw_payloads": raw_payload_count,
            "sources": {row["source"]: row["count"] for row in source_rows},
        }

    @contextmanager
    def _connection(self):
        conn = self._connect()
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _connect(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _ensure_source_payload_hash(self, conn: sqlite3.Connection) -> None:
        columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(source_payloads)").fetchall()
        }
        if "payload_hash" not in columns:
            conn.execute("ALTER TABLE source_payloads ADD COLUMN payload_hash TEXT NOT NULL DEFAULT ''")

        rows = conn.execute(
            """
            SELECT payload_id, payload_json
            FROM source_payloads
            WHERE payload_hash = ''
            """
        ).fetchall()
        for row in rows:
            conn.execute(
                "UPDATE source_payloads SET payload_hash = ? WHERE payload_id = ?",
                (_hash(row["payload_json"]), row["payload_id"]),
            )


def _json(value: Any) -> str:
    return json.dumps(value, sort_keys=True)


def _hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS recall_records (
    record_id TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    source_id TEXT NOT NULL,
    title TEXT NOT NULL,
    organization TEXT,
    product_names_json TEXT NOT NULL,
    categories_json TEXT NOT NULL,
    hazards_json TEXT NOT NULL,
    recall_class TEXT,
    event_date TEXT,
    url TEXT,
    description TEXT,
    remedy TEXT,
    distribution TEXT,
    images_json TEXT NOT NULL,
    metadata_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(source, source_id)
);

CREATE INDEX IF NOT EXISTS idx_recall_records_source_date
ON recall_records(source, event_date);

CREATE TABLE IF NOT EXISTS evidence_chunks (
    chunk_id TEXT PRIMARY KEY,
    record_id TEXT NOT NULL REFERENCES recall_records(record_id) ON DELETE CASCADE,
    source TEXT NOT NULL,
    source_id TEXT NOT NULL,
    title TEXT NOT NULL,
    text TEXT NOT NULL,
    url TEXT,
    metadata_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_evidence_chunks_record_id
ON evidence_chunks(record_id);

CREATE INDEX IF NOT EXISTS idx_evidence_chunks_source
ON evidence_chunks(source);

CREATE TABLE IF NOT EXISTS source_payloads (
    payload_id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,
    source_id TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    payload_hash TEXT NOT NULL DEFAULT '',
    normalized_record_id TEXT NOT NULL,
    fetched_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_source_payloads_source_id
ON source_payloads(source, source_id);

CREATE TABLE IF NOT EXISTS agent_runs (
    run_id TEXT PRIMARY KEY,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    severity TEXT NOT NULL,
    confidence REAL NOT NULL,
    response_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS eval_runs (
    eval_run_id TEXT PRIMARY KEY,
    suite TEXT NOT NULL,
    summary_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS ingestion_runs (
    run_id TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    status TEXT NOT NULL,
    summary_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""
