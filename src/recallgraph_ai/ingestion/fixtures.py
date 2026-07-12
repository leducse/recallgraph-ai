from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from recallgraph_ai.ingestion.sources import (
    CPSCRecallSource,
    NHTSARecallSource,
    OpenFDAEnforcementSource,
)
from recallgraph_ai.models import RecallRecord


def load_source_fixture(path: Path, source: str) -> list[tuple[RecallRecord, dict[str, Any]]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    items = _extract_items(payload)
    normalizer = _normalizer_for(source)
    return [(normalizer(item), item) for item in items]


def load_fixture_directory(root: Path) -> list[tuple[RecallRecord, dict[str, Any]]]:
    records: list[tuple[RecallRecord, dict[str, Any]]] = []
    for fixture_path in sorted(root.glob("*/*.json")):
        source = fixture_path.parent.name
        records.extend(load_source_fixture(fixture_path, source))
    return records


def _extract_items(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if not isinstance(payload, dict):
        raise ValueError("fixture payload must be an object or list of objects")
    if isinstance(payload.get("results"), list):
        return payload["results"]
    if isinstance(payload.get("Results"), list):
        return payload["Results"]
    if isinstance(payload.get("records"), list):
        return payload["records"]
    return [payload]


def _normalizer_for(source: str):
    if source == "cpsc":
        return CPSCRecallSource().normalize_item
    if source == "openfda_food":
        return OpenFDAEnforcementSource("food").normalize_item
    if source == "openfda_device":
        return OpenFDAEnforcementSource("device").normalize_item
    if source == "openfda_drug":
        return OpenFDAEnforcementSource("drug").normalize_item
    if source == "nhtsa":
        return NHTSARecallSource().normalize_item
    raise ValueError(f"unsupported fixture source: {source}")

