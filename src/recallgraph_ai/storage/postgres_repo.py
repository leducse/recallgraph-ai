from __future__ import annotations

import hashlib
import json
from typing import Any

from recallgraph_ai.models import EvidenceChunk, RecallRecord, RiskBrief


class MissingPostgresDependency(RuntimeError):
    pass


class PostgresRecallRepository:
    """Production-shaped repository for Postgres/pgvector.

    The adapter imports psycopg lazily so the local demo remains dependency-free.
    Unit tests exercise SQL and parameter mapping without requiring Docker.
    """

    def __init__(self, database_url: str) -> None:
        self.database_url = database_url

    def initialize(self) -> None:
        """Migrations are applied outside the adapter.

        Use `db/migrations/001_init_pgvector.sql` through Docker init scripts,
        psql, or a future migration runner. This method exists to match the
        SQLite adapter shape.
        """

    def save_record(self, record: RecallRecord) -> None:
        self._execute(*build_record_upsert(record))

    def save_chunk(self, chunk: EvidenceChunk) -> None:
        self._execute(*build_chunk_upsert(chunk))

    def save_records_and_chunks(self, records: list[RecallRecord], chunks: list[EvidenceChunk]) -> None:
        with self._connect() as conn:
            with conn.cursor() as cursor:
                for record in records:
                    cursor.execute(*build_record_upsert(record))
                for chunk in chunks:
                    cursor.execute(*build_chunk_upsert(chunk))
            conn.commit()

    def save_raw_payload(self, source: str, source_id: str, payload: dict[str, Any], normalized_record_id: str) -> None:
        self._execute(*build_raw_payload_insert(source, source_id, payload, normalized_record_id))

    def save_risk_brief(self, brief: RiskBrief) -> str:
        run_id, sql, params = build_agent_run_upsert(brief)
        self._execute(sql, params)
        return run_id

    def save_ingestion_run(self, run_id: str, source: str, status: str, summary: dict[str, Any]) -> None:
        self._execute(*build_ingestion_run_upsert(run_id, source, status, summary))

    def list_chunks(self) -> list[EvidenceChunk]:
        sql = """
        SELECT chunk_id, record_id, source, source_id, title, text, url, metadata
        FROM evidence_chunks
        ORDER BY source, source_id, chunk_id
        """
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql)
                rows = cursor.fetchall()
        return [
            EvidenceChunk(
                chunk_id=row["chunk_id"],
                record_id=row["record_id"],
                source=row["source"],
                source_id=row["source_id"],
                title=row["title"],
                text=row["text"],
                url=row["url"],
                metadata=row["metadata"],
            )
            for row in rows
        ]

    def stats(self) -> dict[str, Any]:
        sql = """
        SELECT
          (SELECT COUNT(*) FROM recall_records) AS records,
          (SELECT COUNT(*) FROM evidence_chunks) AS chunks,
          (SELECT COUNT(DISTINCT source || ':' || source_id || ':' || payload_hash) FROM source_payloads) AS raw_payloads
        """
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql)
                totals = cursor.fetchone()
                cursor.execute(
                    """
                    SELECT source, COUNT(*) AS count
                    FROM recall_records
                    GROUP BY source
                    ORDER BY source
                    """
                )
                source_rows = cursor.fetchall()
        return {
            "records": totals["records"],
            "chunks": totals["chunks"],
            "raw_payloads": totals["raw_payloads"],
            "sources": {row["source"]: row["count"] for row in source_rows},
        }

    def _execute(self, sql: str, params: tuple[Any, ...]) -> None:
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, params)
            conn.commit()

    def _connect(self):
        try:
            import psycopg
            from psycopg.rows import dict_row
        except ImportError as exc:
            raise MissingPostgresDependency(
                "Install the optional Postgres dependencies with: "
                "python -m pip install -e '.[postgres]'"
            ) from exc
        return psycopg.connect(self.database_url, row_factory=dict_row)


def build_record_upsert(record: RecallRecord) -> tuple[str, tuple[Any, ...]]:
    sql = """
    INSERT INTO recall_records (
        record_id, source, source_id, title, organization,
        product_names, categories, hazards, recall_class, event_date, url,
        description, remedy, distribution, images, metadata
    )
    VALUES (%s, %s, %s, %s, %s, %s::jsonb, %s::jsonb, %s::jsonb, %s, %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb)
    ON CONFLICT (record_id) DO UPDATE SET
        title = EXCLUDED.title,
        organization = EXCLUDED.organization,
        product_names = EXCLUDED.product_names,
        categories = EXCLUDED.categories,
        hazards = EXCLUDED.hazards,
        recall_class = EXCLUDED.recall_class,
        event_date = EXCLUDED.event_date,
        url = EXCLUDED.url,
        description = EXCLUDED.description,
        remedy = EXCLUDED.remedy,
        distribution = EXCLUDED.distribution,
        images = EXCLUDED.images,
        metadata = EXCLUDED.metadata,
        updated_at = now()
    """
    params = (
        record.record_id,
        record.source,
        record.source_id,
        record.title,
        record.organization,
        _json(record.product_names),
        _json(record.categories),
        _json(record.hazards),
        record.recall_class,
        _date_or_none(record.event_date),
        record.url,
        record.description,
        record.remedy,
        record.distribution,
        _json(record.images),
        _json(record.metadata),
    )
    return sql, params


def build_chunk_upsert(chunk: EvidenceChunk) -> tuple[str, tuple[Any, ...]]:
    sql = """
    INSERT INTO evidence_chunks (
        chunk_id, record_id, source, source_id, title, text, url, metadata
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s::jsonb)
    ON CONFLICT (chunk_id) DO UPDATE SET
        title = EXCLUDED.title,
        text = EXCLUDED.text,
        url = EXCLUDED.url,
        metadata = EXCLUDED.metadata,
        updated_at = now()
    """
    params = (
        chunk.chunk_id,
        chunk.record_id,
        chunk.source,
        chunk.source_id,
        chunk.title,
        chunk.text,
        chunk.url,
        _json(chunk.metadata),
    )
    return sql, params


def build_raw_payload_insert(
    source: str,
    source_id: str,
    payload: dict[str, Any],
    normalized_record_id: str,
) -> tuple[str, tuple[Any, ...]]:
    payload_json = _json(payload)
    payload_hash = _hash(payload_json)
    sql = """
    INSERT INTO source_payloads (
        source, source_id, payload, normalized_record_id, payload_hash
    )
    VALUES (%s, %s, %s::jsonb, %s, %s)
    ON CONFLICT (source, source_id, payload_hash) DO NOTHING
    """
    return sql, (source, source_id, payload_json, normalized_record_id, payload_hash)


def build_agent_run_upsert(brief: RiskBrief) -> tuple[str, str, tuple[Any, ...]]:
    run_id = f"run_{_hash(brief.question + brief.answer)[:12]}"
    response_json = _json(brief.to_dict())
    trace_json = _json([step.__dict__ for step in brief.trace])
    sql = """
    INSERT INTO agent_runs (
        run_id, question, answer, severity, confidence, response, trace
    )
    VALUES (%s, %s, %s, %s, %s, %s::jsonb, %s::jsonb)
    ON CONFLICT (run_id) DO UPDATE SET
        answer = EXCLUDED.answer,
        severity = EXCLUDED.severity,
        confidence = EXCLUDED.confidence,
        response = EXCLUDED.response,
        trace = EXCLUDED.trace,
        updated_at = now()
    """
    params = (
        run_id,
        brief.question,
        brief.answer,
        brief.severity,
        brief.confidence,
        response_json,
        trace_json,
    )
    return run_id, sql, params


def build_ingestion_run_upsert(
    run_id: str,
    source: str,
    status: str,
    summary: dict[str, Any],
) -> tuple[str, tuple[Any, ...]]:
    sql = """
    INSERT INTO ingestion_runs (
        run_id, source, status, summary
    )
    VALUES (%s, %s, %s, %s::jsonb)
    ON CONFLICT (run_id) DO UPDATE SET
        status = EXCLUDED.status,
        summary = EXCLUDED.summary,
        updated_at = now()
    """
    return sql, (run_id, source, status, _json(summary))


def _json(value: Any) -> str:
    return json.dumps(value, sort_keys=True)


def _hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _date_or_none(value: str) -> str | None:
    if not value:
        return None
    if len(value) == 8 and value.isdigit():
        return f"{value[0:4]}-{value[4:6]}-{value[6:8]}"
    return value
