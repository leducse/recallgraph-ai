from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class RecallRecord:
    source: str
    source_id: str
    title: str
    organization: str
    product_names: list[str]
    categories: list[str]
    hazards: list[str]
    recall_class: str
    event_date: str
    url: str
    description: str
    remedy: str
    distribution: str = ""
    images: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def record_id(self) -> str:
        return f"{self.source}:{self.source_id}"

    def searchable_text(self) -> str:
        parts = [
            self.title,
            self.organization,
            " ".join(self.product_names),
            " ".join(self.categories),
            " ".join(self.hazards),
            self.recall_class,
            self.description,
            self.remedy,
            self.distribution,
        ]
        return " ".join(part for part in parts if part)


@dataclass(frozen=True)
class EvidenceChunk:
    chunk_id: str
    record_id: str
    source: str
    source_id: str
    title: str
    text: str
    url: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class RetrievalHit:
    chunk: EvidenceChunk
    score: float
    matched_terms: list[str]


@dataclass(frozen=True)
class QueryPlan:
    question: str
    risk_dimensions: list[str]
    source_filters: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class AgentTraceStep:
    agent: str
    decision: str
    evidence_ids: list[str] = field(default_factory=list)
    notes: str = ""


@dataclass(frozen=True)
class Citation:
    source: str
    record_id: str
    title: str
    url: str
    text: str


@dataclass(frozen=True)
class RiskBrief:
    question: str
    answer: str
    severity: str
    confidence: float
    citations: list[Citation]
    trace: list[AgentTraceStep]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class EvalCase:
    case_id: str
    question: str
    expected_terms: list[str]
    expected_sources: list[str]
    min_citations: int = 1


@dataclass(frozen=True)
class EvalResult:
    case_id: str
    passed: bool
    expected_term_coverage: float
    source_coverage: float
    citation_count: int
    notes: str


@dataclass(frozen=True)
class EvalSummary:
    suite: str
    case_count: int
    passed: int
    failed: int
    mean_expected_term_coverage: float
    mean_source_coverage: float
    results: list[EvalResult]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

