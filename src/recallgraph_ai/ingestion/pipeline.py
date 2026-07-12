from __future__ import annotations

import json
from pathlib import Path

from recallgraph_ai.models import EvidenceChunk, RecallRecord


def load_sample_records(path: Path) -> list[RecallRecord]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return [RecallRecord(**item) for item in payload["records"]]


def records_to_chunks(records: list[RecallRecord]) -> list[EvidenceChunk]:
    chunks: list[EvidenceChunk] = []
    for record in records:
        base_metadata = {
            "organization": record.organization,
            "product_names": record.product_names,
            "categories": record.categories,
            "hazards": record.hazards,
            "recall_class": record.recall_class,
            "event_date": record.event_date,
        }
        chunk_texts = [
            ("summary", record.searchable_text()),
            ("remedy", record.remedy),
        ]
        for section, text in chunk_texts:
            if not text.strip():
                continue
            chunks.append(
                EvidenceChunk(
                    chunk_id=f"{record.record_id}:{section}",
                    record_id=record.record_id,
                    source=record.source,
                    source_id=record.source_id,
                    title=record.title,
                    text=text,
                    url=record.url,
                    metadata={**base_metadata, "section": section},
                )
            )
    return chunks


def default_sample_path() -> Path:
    return Path(__file__).resolve().parents[3] / "data" / "sample" / "recalls.json"


def default_eval_path() -> Path:
    return Path(__file__).resolve().parents[3] / "data" / "sample" / "eval_cases.json"

