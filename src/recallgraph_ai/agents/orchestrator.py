from __future__ import annotations

from dataclasses import dataclass

from recallgraph_ai.models import (
    AgentTraceStep,
    Citation,
    QueryPlan,
    RiskBrief,
    RetrievalHit,
)
from recallgraph_ai.retrieval.index import InMemoryHybridIndex, tokenize


HIGH_RISK_TERMS = {
    "allergen",
    "burn",
    "choking",
    "death",
    "fire",
    "injury",
    "laceration",
    "overheat",
    "peanut",
    "shock",
}

MEDIUM_RISK_TERMS = {
    "battery",
    "failure",
    "malfunction",
    "medical",
    "pump",
    "vehicle",
}


@dataclass(frozen=True)
class WorkflowState:
    question: str
    plan: QueryPlan
    hits: list[RetrievalHit]
    verified_hits: list[RetrievalHit]
    severity: str
    confidence: float
    trace: list[AgentTraceStep]


class PlannerAgent:
    def plan(self, question: str, source_filters: list[str] | None = None) -> tuple[QueryPlan, AgentTraceStep]:
        terms = set(tokenize(question))
        dimensions = sorted((terms & HIGH_RISK_TERMS) | (terms & MEDIUM_RISK_TERMS))
        if not dimensions:
            dimensions = ["general_product_safety"]
        plan = QueryPlan(
            question=question,
            risk_dimensions=dimensions,
            source_filters=source_filters or [],
        )
        trace = AgentTraceStep(
            agent="planner",
            decision="Identified risk dimensions and optional source filters",
            notes=", ".join(dimensions),
        )
        return plan, trace


class RetrievalAgent:
    def __init__(self, index: InMemoryHybridIndex) -> None:
        self.index = index

    def retrieve(self, plan: QueryPlan, top_k: int) -> tuple[list[RetrievalHit], AgentTraceStep]:
        expanded_query = " ".join([plan.question, *plan.risk_dimensions])
        hits = self.index.search(expanded_query, top_k=top_k, source_filters=plan.source_filters)
        trace = AgentTraceStep(
            agent="retrieval_agent",
            decision=f"Retrieved {len(hits)} evidence chunks",
            evidence_ids=[hit.chunk.chunk_id for hit in hits],
            notes="Hybrid local ranking: token overlap plus metadata boosts",
        )
        return hits, trace


class EvidenceVerifier:
    def verify(self, plan: QueryPlan, hits: list[RetrievalHit]) -> tuple[list[RetrievalHit], AgentTraceStep]:
        query_terms = set(tokenize(plan.question))
        dimensions = [dimension for dimension in plan.risk_dimensions if dimension != "general_product_safety"]
        min_dimension_matches = 0
        if dimensions:
            min_dimension_matches = 1 if len(dimensions) == 1 else 2

        verified: list[RetrievalHit] = []
        for hit in hits:
            chunk_terms = set(tokenize(hit.chunk.text))
            dimension_matches = set(dimensions) & chunk_terms
            has_query_overlap = bool(set(hit.matched_terms) & query_terms)
            if min_dimension_matches and len(dimension_matches) < min_dimension_matches:
                continue
            if has_query_overlap or dimension_matches or hit.score >= 0.15:
                verified.append(hit)
        trace = AgentTraceStep(
            agent="evidence_verifier",
            decision=f"Retained {len(verified)} grounded evidence chunks",
            evidence_ids=[hit.chunk.chunk_id for hit in verified],
            notes=(
                "Required risk-dimension support before citing evidence; "
                f"dimensions={dimensions}"
            ),
        )
        return verified, trace


class RiskScorer:
    def score(self, hits: list[RetrievalHit]) -> tuple[str, float, AgentTraceStep]:
        text = " ".join(hit.chunk.text.lower() for hit in hits)
        high_matches = sorted(term for term in HIGH_RISK_TERMS if term in text)
        medium_matches = sorted(term for term in MEDIUM_RISK_TERMS if term in text)
        if high_matches:
            severity = "high"
            confidence = min(0.92, 0.62 + 0.04 * len(high_matches) + 0.02 * len(hits))
        elif medium_matches:
            severity = "medium"
            confidence = min(0.82, 0.55 + 0.04 * len(medium_matches) + 0.02 * len(hits))
        else:
            severity = "low"
            confidence = min(0.68, 0.45 + 0.02 * len(hits))
        trace = AgentTraceStep(
            agent="risk_scorer",
            decision=f"Assigned {severity} severity",
            evidence_ids=[hit.chunk.chunk_id for hit in hits],
            notes=f"high_terms={high_matches}; medium_terms={medium_matches}",
        )
        return severity, round(confidence, 2), trace


class ReportWriter:
    def write(
        self,
        question: str,
        hits: list[RetrievalHit],
        severity: str,
        confidence: float,
        trace: list[AgentTraceStep],
    ) -> RiskBrief:
        citations = [
            Citation(
                source=hit.chunk.source,
                record_id=hit.chunk.source_id,
                title=hit.chunk.title,
                url=hit.chunk.url,
                text=_trim(hit.chunk.text, 320),
            )
            for hit in hits[:5]
        ]
        if citations:
            strongest = citations[0]
            answer = (
                f"The strongest matched risk is from {strongest.source} record "
                f"{strongest.record_id}: {strongest.title}. The evidence indicates "
                f"a {severity} product-safety concern. Review the cited records for "
                "remediation, affected products, distribution scope, and customer "
                "notification requirements."
            )
        else:
            answer = (
                "No grounded evidence matched the question in the current index. "
                "A production system should broaden retrieval or inspect source freshness."
            )
        return RiskBrief(
            question=question,
            answer=answer,
            severity=severity,
            confidence=confidence,
            citations=citations,
            trace=[
                *trace,
                AgentTraceStep(
                    agent="report_writer",
                    decision="Generated cited risk brief",
                    evidence_ids=[citation.record_id for citation in citations],
                    notes="Deterministic writer; replace with citation-gated LLM later",
                ),
            ],
        )


class RecallGraphWorkflow:
    def __init__(self, index: InMemoryHybridIndex) -> None:
        self.planner = PlannerAgent()
        self.retriever = RetrievalAgent(index)
        self.verifier = EvidenceVerifier()
        self.scorer = RiskScorer()
        self.writer = ReportWriter()

    def ask(
        self,
        question: str,
        top_k: int = 5,
        source_filters: list[str] | None = None,
    ) -> RiskBrief:
        trace: list[AgentTraceStep] = []
        plan, plan_trace = self.planner.plan(question, source_filters=source_filters)
        trace.append(plan_trace)
        hits, retrieval_trace = self.retriever.retrieve(plan, top_k=top_k)
        trace.append(retrieval_trace)
        verified_hits, verifier_trace = self.verifier.verify(plan, hits)
        trace.append(verifier_trace)
        severity, confidence, scorer_trace = self.scorer.score(verified_hits)
        trace.append(scorer_trace)
        return self.writer.write(question, verified_hits, severity, confidence, trace)


def _trim(text: str, limit: int) -> str:
    compact = " ".join(text.split())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 3].rstrip() + "..."
