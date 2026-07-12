from __future__ import annotations

from pathlib import Path


REQUIRED_SNIPPETS = [
    "CREATE EXTENSION IF NOT EXISTS vector",
    "CREATE TABLE IF NOT EXISTS recall_records",
    "CREATE TABLE IF NOT EXISTS source_payloads",
    "CREATE TABLE IF NOT EXISTS evidence_chunks",
    "embedding VECTOR(1536)",
    "text_search TSVECTOR",
    "CREATE INDEX IF NOT EXISTS idx_evidence_chunks_embedding",
    "CREATE TABLE IF NOT EXISTS agent_runs",
    "CREATE TABLE IF NOT EXISTS eval_runs",
    "CREATE TABLE IF NOT EXISTS ingestion_runs",
    "CREATE TABLE IF NOT EXISTS source_states",
]


def validate_migration_file(path: Path) -> list[str]:
    sql = path.read_text(encoding="utf-8")
    return [snippet for snippet in REQUIRED_SNIPPETS if snippet not in sql]
