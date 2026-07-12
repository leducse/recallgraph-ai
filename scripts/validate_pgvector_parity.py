from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import subprocess
from typing import Any, Callable, Sequence

from recallgraph_ai.evaluation.retrieval import (
    RetrievalEvalCase,
    default_retrieval_eval_path,
    load_retrieval_eval_cases,
)
from recallgraph_ai.ingestion.pipeline import default_sample_path, load_sample_records, records_to_chunks
from recallgraph_ai.models import EvidenceChunk, RecallRecord
from recallgraph_ai.retrieval.index import tokenize


PGVECTOR_PARITY_SCHEMA_VERSION = "recallgraph.pgvector_parity.v1"


@dataclass(frozen=True)
class PgvectorParityCaseResult:
    case_id: str
    passed: bool
    recall_at_k: float
    reciprocal_rank: float
    first_relevant_rank: int | None
    expected_record_ids: list[str]
    retrieved_record_ids: list[str]
    missed_record_ids: list[str]
    source_filters: list[str]
    notes: str


def build_seed_sql(records: Sequence[RecallRecord], chunks: Sequence[EvidenceChunk]) -> str:
    statements = [
        "TRUNCATE TABLE eval_runs, agent_runs, source_payloads, evidence_chunks, recall_records RESTART IDENTITY CASCADE;"
    ]
    for record in records:
        statements.append(_record_insert_sql(record))
    for chunk in chunks:
        statements.append(_chunk_insert_sql(chunk))
    return "\n".join(statements)


def evaluate_pgvector_case(
    case: RetrievalEvalCase,
    retrieved_record_ids: Sequence[str],
) -> PgvectorParityCaseResult:
    retrieved_unique = list(dict.fromkeys(retrieved_record_ids))
    expected = list(dict.fromkeys(case.expected_record_ids))
    expected_set = set(expected)
    matched_expected = [record_id for record_id in expected if record_id in retrieved_unique]
    missed_record_ids = [record_id for record_id in expected if record_id not in retrieved_unique]
    first_rank = _first_relevant_rank(retrieved_record_ids, expected_set)
    recall_at_k = len(matched_expected) / max(len(expected), 1)
    reciprocal_rank = 0.0 if first_rank is None else 1 / first_rank
    passed = recall_at_k == 1.0 and reciprocal_rank == 1.0
    return PgvectorParityCaseResult(
        case_id=case.case_id,
        passed=passed,
        recall_at_k=_round_metric(recall_at_k),
        reciprocal_rank=_round_metric(reciprocal_rank),
        first_relevant_rank=first_rank,
        expected_record_ids=expected,
        retrieved_record_ids=retrieved_unique,
        missed_record_ids=missed_record_ids,
        source_filters=case.source_filters,
        notes=(
            f"query={case.query!r}; expected={expected}; "
            f"retrieved={retrieved_unique}; first_relevant_rank={first_rank}"
        ),
    )


def build_pgvector_parity_report(
    schema_status: dict[str, Any],
    cases: Sequence[RetrievalEvalCase],
    retrieve_case: Callable[[RetrievalEvalCase], list[str]],
) -> dict[str, Any]:
    case_results = [evaluate_pgvector_case(case, retrieve_case(case)) for case in cases]
    passed = sum(1 for result in case_results if result.passed)
    failed = len(case_results) - passed
    schema_gate_passed = bool(
        schema_status.get("vector_extension")
        and schema_status.get("embedding_type") == "vector"
        and schema_status.get("text_search_type") == "tsvector"
        and schema_status.get("record_count", 0) > 0
        and schema_status.get("chunk_count", 0) > 0
    )
    gates = [
        {
            "name": "pgvector_extension",
            "passed": bool(schema_status.get("vector_extension")),
            "evidence": f"vector_extension={schema_status.get('vector_extension')}",
        },
        {
            "name": "schema_columns",
            "passed": schema_status.get("embedding_type") == "vector"
            and schema_status.get("text_search_type") == "tsvector",
            "evidence": (
                f"embedding_type={schema_status.get('embedding_type')}; "
                f"text_search_type={schema_status.get('text_search_type')}"
            ),
        },
        {
            "name": "seeded_sample_data",
            "passed": schema_status.get("record_count", 0) > 0 and schema_status.get("chunk_count", 0) > 0,
            "evidence": f"records={schema_status.get('record_count')}; chunks={schema_status.get('chunk_count')}",
        },
        {
            "name": "retrieval_case_parity",
            "passed": failed == 0,
            "evidence": f"passed={passed}; failed={failed}",
        },
    ]
    mean_recall = _round_metric(_mean(result.recall_at_k for result in case_results))
    mean_mrr = _round_metric(_mean(result.reciprocal_rank for result in case_results))
    return {
        "schema_version": PGVECTOR_PARITY_SCHEMA_VERSION,
        "suite": "sample-pgvector-retrieval-parity",
        "gate_status": "pass" if schema_gate_passed and failed == 0 else "fail",
        "docker_service": "postgres",
        "case_count": len(case_results),
        "passed": passed,
        "failed": failed,
        "metrics": {
            "mean_recall_at_k": mean_recall,
            "mean_reciprocal_rank": mean_mrr,
        },
        "schema_status": schema_status,
        "gates": gates,
        "cases": [asdict(result) for result in case_results],
        "production_notes": [
            "This live check proves the Docker Postgres schema can store sample records and retrieve labeled evidence with tsvector ranking.",
            "The migration also validates the pgvector extension and VECTOR(1536) column.",
            "It does not validate embedding quality yet because the local demo intentionally stays model-provider-free.",
            "Keep this outside default make validate so CI and local portfolio review remain Docker-free unless explicitly requested.",
        ],
    }


def run_live_pgvector_parity(
    sample_path: Path,
    retrieval_path: Path,
    service: str,
    start_service: bool = True,
) -> dict[str, Any]:
    records = load_sample_records(sample_path)
    chunks = records_to_chunks(records)
    cases = load_retrieval_eval_cases(retrieval_path)
    if start_service:
        _run(["docker", "compose", "up", "-d", service])
    _compose_exec(service, ["pg_isready", "-U", "recallgraph", "-d", "recallgraph"])
    _psql(service, build_seed_sql(records, chunks), tuples_only=False)
    schema_status = _fetch_schema_status(service)
    return build_pgvector_parity_report(
        schema_status,
        cases,
        lambda case: _search_pgvector_records(service, case),
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate live Docker Postgres/pgvector retrieval parity against sample retrieval cases"
    )
    parser.add_argument("--sample-path", type=Path, default=default_sample_path())
    parser.add_argument("--retrieval-path", type=Path, default=default_retrieval_eval_path())
    parser.add_argument("--service", default="postgres")
    parser.add_argument("--output-path", type=Path)
    parser.add_argument("--no-start", action="store_true", help="Assume the Docker Compose service is already running")
    args = parser.parse_args()
    report = run_live_pgvector_parity(
        sample_path=args.sample_path,
        retrieval_path=args.retrieval_path,
        service=args.service,
        start_service=not args.no_start,
    )
    report_json = json.dumps(report, indent=2)
    print(report_json)
    if args.output_path:
        args.output_path.parent.mkdir(parents=True, exist_ok=True)
        args.output_path.write_text(report_json + "\n", encoding="utf-8")
    if report["gate_status"] != "pass":
        raise SystemExit(1)


def _fetch_schema_status(service: str) -> dict[str, Any]:
    sql = """
    SELECT json_build_object(
      'vector_extension', EXISTS (
        SELECT 1 FROM pg_extension WHERE extname = 'vector'
      ),
      'embedding_type', (
        SELECT atttypid::regtype::text
        FROM pg_attribute
        WHERE attrelid = 'evidence_chunks'::regclass
          AND attname = 'embedding'
          AND NOT attisdropped
      ),
      'text_search_type', (
        SELECT atttypid::regtype::text
        FROM pg_attribute
        WHERE attrelid = 'evidence_chunks'::regclass
          AND attname = 'text_search'
          AND NOT attisdropped
      ),
      'record_count', (SELECT COUNT(*) FROM recall_records),
      'chunk_count', (SELECT COUNT(*) FROM evidence_chunks)
    )::text;
    """
    return json.loads(_one_line(_psql(service, sql)))


def _search_pgvector_records(service: str, case: RetrievalEvalCase) -> list[str]:
    source_filter = ""
    if case.source_filters:
        sources = ", ".join(_sql_literal(source) for source in case.source_filters)
        source_filter = f"AND source IN ({sources})"
    tsquery = _overlap_tsquery(case.query)
    if not tsquery:
        return []
    sql = f"""
    WITH query AS (
      SELECT to_tsquery('english', {_sql_literal(tsquery)}) AS tsq
    ),
    ranked AS (
      SELECT
        record_id,
        MAX(ts_rank_cd(text_search, query.tsq)) AS rank
      FROM evidence_chunks, query
      WHERE text_search @@ query.tsq
        {source_filter}
      GROUP BY record_id
      ORDER BY rank DESC, record_id ASC
      LIMIT {int(case.top_k)}
    )
    SELECT COALESCE(json_agg(record_id ORDER BY rank DESC, record_id ASC), '[]'::json)::text
    FROM ranked;
    """
    return json.loads(_one_line(_psql(service, sql)))


def _overlap_tsquery(text: str) -> str:
    return " | ".join(dict.fromkeys(tokenize(text)))


def _record_insert_sql(record: RecallRecord) -> str:
    values = [
        _sql_literal(record.record_id),
        _sql_literal(record.source),
        _sql_literal(record.source_id),
        _sql_literal(record.title),
        _sql_literal(record.organization),
        _sql_jsonb(record.product_names),
        _sql_jsonb(record.categories),
        _sql_jsonb(record.hazards),
        _sql_literal(record.recall_class),
        _sql_date(record.event_date),
        _sql_literal(record.url),
        _sql_literal(record.description),
        _sql_literal(record.remedy),
        _sql_literal(record.distribution),
        _sql_jsonb(record.images),
        _sql_jsonb(record.metadata),
    ]
    return f"""
    INSERT INTO recall_records (
      record_id, source, source_id, title, organization,
      product_names, categories, hazards, recall_class, event_date, url,
      description, remedy, distribution, images, metadata
    )
    VALUES ({", ".join(values)});
    """


def _chunk_insert_sql(chunk: EvidenceChunk) -> str:
    values = [
        _sql_literal(chunk.chunk_id),
        _sql_literal(chunk.record_id),
        _sql_literal(chunk.source),
        _sql_literal(chunk.source_id),
        _sql_literal(chunk.title),
        _sql_literal(chunk.text),
        _sql_literal(chunk.url),
        _sql_jsonb(chunk.metadata),
    ]
    return f"""
    INSERT INTO evidence_chunks (
      chunk_id, record_id, source, source_id, title, text, url, metadata
    )
    VALUES ({", ".join(values)});
    """


def _psql(service: str, sql: str, tuples_only: bool = True) -> str:
    args = ["psql", "-U", "recallgraph", "-d", "recallgraph", "-v", "ON_ERROR_STOP=1", "-X", "-q"]
    if tuples_only:
        args.extend(["-t", "-A"])
    args.extend(["-f", "-"])
    return _compose_exec(service, args, stdin=sql)


def _compose_exec(service: str, args: list[str], stdin: str | None = None) -> str:
    return _run(["docker", "compose", "exec", "-T", service, *args], stdin=stdin)


def _run(command: list[str], stdin: str | None = None) -> str:
    result = subprocess.run(command, input=stdin, text=True, capture_output=True, check=False)
    if result.returncode != 0:
        details = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError(f"command failed ({result.returncode}): {' '.join(command)}\n{details}")
    return result.stdout


def _sql_literal(value: str | None) -> str:
    if value is None:
        return "NULL"
    return "'" + str(value).replace("'", "''") + "'"


def _sql_jsonb(value: Any) -> str:
    return f"{_sql_literal(json.dumps(value, sort_keys=True))}::jsonb"


def _sql_date(value: str | None) -> str:
    if not value:
        return "NULL"
    if len(value) == 8 and value.isdigit():
        value = f"{value[0:4]}-{value[4:6]}-{value[6:8]}"
    return f"{_sql_literal(value)}::date"


def _one_line(output: str) -> str:
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    if not lines:
        raise RuntimeError("expected psql output but received none")
    return lines[-1]


def _first_relevant_rank(
    retrieved_record_ids: Sequence[str],
    expected_record_ids: set[str],
) -> int | None:
    for index, record_id in enumerate(retrieved_record_ids, start=1):
        if record_id in expected_record_ids:
            return index
    return None


def _mean(values) -> float:
    values = list(values)
    if not values:
        return 0.0
    return sum(values) / len(values)


def _round_metric(value: float) -> float:
    return round(value, 3)


if __name__ == "__main__":
    main()
