from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class QueryRequest:
    question: str
    top_k: int = 5
    source_filters: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class ErrorResponse:
    code: str
    message: str
    request_id: str


@dataclass(frozen=True)
class RequestContext:
    client_id: str = "local"
    request_id: str | None = None


@dataclass(frozen=True)
class ApiResponse:
    status_code: int
    body: dict | str
    headers: dict[str, str] = field(default_factory=dict)
