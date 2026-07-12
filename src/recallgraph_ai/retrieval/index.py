from __future__ import annotations

import math
import re
from collections import Counter

from recallgraph_ai.models import EvidenceChunk, RetrievalHit


STOP_WORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "for",
    "from",
    "has",
    "have",
    "in",
    "is",
    "it",
    "of",
    "on",
    "or",
    "that",
    "the",
    "to",
    "what",
    "which",
    "with",
}


def tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return [token for token in tokens if token not in STOP_WORDS and len(token) > 1]


class InMemoryHybridIndex:
    """Small local stand-in for keyword + vector + reranking retrieval."""

    def __init__(self, chunks: list[EvidenceChunk] | None = None) -> None:
        self._chunks: list[EvidenceChunk] = []
        self._doc_terms: dict[str, Counter[str]] = {}
        self._doc_lengths: dict[str, int] = {}
        self._document_frequency: Counter[str] = Counter()
        if chunks:
            self.add_chunks(chunks)

    def add_chunks(self, chunks: list[EvidenceChunk]) -> None:
        for chunk in chunks:
            if chunk.chunk_id in self._doc_terms:
                continue
            terms = Counter(tokenize(chunk.text))
            self._chunks.append(chunk)
            self._doc_terms[chunk.chunk_id] = terms
            self._doc_lengths[chunk.chunk_id] = sum(terms.values())
            self._document_frequency.update(terms.keys())

    def search(
        self,
        query: str,
        top_k: int = 5,
        source_filters: list[str] | None = None,
    ) -> list[RetrievalHit]:
        query_terms = Counter(tokenize(query))
        filters = set(source_filters or [])
        hits: list[RetrievalHit] = []
        for chunk in self._chunks:
            if filters and chunk.source not in filters:
                continue
            score, matched_terms = self._score(query_terms, chunk)
            if score <= 0:
                continue
            hits.append(RetrievalHit(chunk=chunk, score=score, matched_terms=matched_terms))
        return sorted(hits, key=lambda hit: hit.score, reverse=True)[:top_k]

    def _score(self, query_terms: Counter[str], chunk: EvidenceChunk) -> tuple[float, list[str]]:
        doc_terms = self._doc_terms[chunk.chunk_id]
        matched_terms = sorted(set(query_terms) & set(doc_terms))
        if not matched_terms:
            return 0.0, []
        doc_count = max(len(self._chunks), 1)
        score = 0.0
        for term in matched_terms:
            idf = math.log((doc_count + 1) / (self._document_frequency[term] + 1)) + 1
            tf = doc_terms[term] / max(self._doc_lengths[chunk.chunk_id], 1)
            score += query_terms[term] * tf * idf

        hazard_terms = set(chunk.metadata.get("hazards", []))
        if any(term in " ".join(hazard_terms).lower() for term in matched_terms):
            score += 0.15
        if chunk.metadata.get("section") == "summary":
            score += 0.05
        return round(score, 6), matched_terms

