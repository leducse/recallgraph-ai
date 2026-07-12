from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any
from uuid import uuid4

from recallgraph_ai.agents.orchestrator import RecallGraphWorkflow
from recallgraph_ai.api.contracts import ApiResponse, QueryRequest, RequestContext
from recallgraph_ai.api.rate_limit import InMemoryRateLimiter, RateLimitPolicy
from recallgraph_ai.api.workbench import render_workbench_html
from recallgraph_ai.evaluation.harness import load_eval_cases, run_eval_suite
from recallgraph_ai.ingestion.pipeline import default_eval_path
from recallgraph_ai.ingestion.sources import configured_sources
from recallgraph_ai.ops.availability import build_source_health_report
from recallgraph_ai.ops.audit import LocalAuditTrail


class RecallGraphApiService:
    def __init__(
        self,
        workflow: RecallGraphWorkflow,
        rate_limiter: InMemoryRateLimiter | None = None,
        rate_limit_policy: RateLimitPolicy | None = None,
        source_fixture_root: Path = Path("data/fixtures"),
        audit_trail: LocalAuditTrail | None = None,
    ) -> None:
        self.workflow = workflow
        self.rate_limiter = rate_limiter or InMemoryRateLimiter()
        self.rate_limit_policy = rate_limit_policy or RateLimitPolicy.default()
        self.source_fixture_root = source_fixture_root
        self.audit_trail = audit_trail

    def handle(
        self,
        method: str,
        path: str,
        raw_body: bytes | str | None = None,
        context: RequestContext | None = None,
    ) -> ApiResponse:
        route = path.split("?", 1)[0].rstrip("/") or "/"
        method = method.upper()
        context = context or RequestContext()
        request_id = context.request_id or f"local_{uuid4().hex[:12]}"
        endpoint = f"{method} {route}"
        response = self._dispatch(method, route, endpoint, raw_body, context, request_id)
        self._record_api_audit(endpoint, response, context, request_id)
        return response

    def _dispatch(
        self,
        method: str,
        route: str,
        endpoint: str,
        raw_body: bytes | str | None,
        context: RequestContext,
        request_id: str,
    ) -> ApiResponse:
        if method == "GET" and route == "/favicon.ico":
            return self._empty_response(204, request_id, headers={"content-type": "image/x-icon"})
        if method == "GET" and route == "/workbench":
            return self._html_response(200, render_workbench_html(), request_id)
        if method == "GET" and route == "/health":
            return self._health(request_id)
        if method == "GET" and route == "/sources":
            return self._sources(request_id)
        if method == "POST" and route == "/query":
            limited = self._check_rate_limit(endpoint, context.client_id, request_id)
            if limited:
                return limited
            return self._query(raw_body, request_id)
        if method == "GET" and route == "/evals/latest":
            limited = self._check_rate_limit(endpoint, context.client_id, request_id)
            if limited:
                return limited
            return self._latest_eval(request_id)
        return self._error(404, "not_found", f"No route for {method} {route}", request_id)

    def _record_api_audit(
        self,
        endpoint: str,
        response: ApiResponse,
        context: RequestContext,
        request_id: str,
    ) -> None:
        if not self.audit_trail:
            return
        action = self._audit_action(endpoint, response.status_code)
        self.audit_trail.record(
            action,
            "api_endpoint",
            endpoint,
            actor=context.client_id,
            outcome=self._audit_outcome(response.status_code),
            request_id=request_id,
            source="api-service",
            metadata=self._audit_metadata(endpoint, response),
        )

    def _audit_action(self, endpoint: str, status_code: int) -> str:
        if status_code == 429:
            return "api.request_rate_limited"
        if status_code == 404:
            return "api.request_not_found"
        if endpoint == "GET /health":
            return "api.health_checked"
        if endpoint == "GET /sources":
            return "api.sources_listed"
        if endpoint == "GET /workbench":
            return "api.workbench_opened"
        if endpoint == "POST /query":
            return "api.query_answered" if status_code < 400 else "api.query_rejected"
        if endpoint == "GET /evals/latest":
            return "api.eval_latest_read"
        return "api.request_handled"

    def _audit_outcome(self, status_code: int) -> str:
        if status_code < 400:
            return "success"
        if status_code == 429:
            return "rate_limited"
        if status_code == 404:
            return "not_found"
        if status_code in {400, 422}:
            return "validation_error"
        return "error"

    def _audit_metadata(self, endpoint: str, response: ApiResponse) -> dict[str, Any]:
        metadata: dict[str, Any] = {
            "endpoint": endpoint,
            "status_code": response.status_code,
            "content_type": response.headers.get("content-type", "application/json"),
        }
        if not isinstance(response.body, dict):
            return metadata
        if "error" in response.body:
            error = response.body["error"]
            if isinstance(error, dict):
                metadata["error_code"] = error.get("code")
        if endpoint == "POST /query" and response.status_code < 400:
            citations = response.body.get("citations", [])
            metadata.update(
                {
                    "severity": response.body.get("severity"),
                    "confidence": response.body.get("confidence"),
                    "citation_count": len(citations) if isinstance(citations, list) else 0,
                    "citation_sources": sorted(
                        {
                            citation.get("source")
                            for citation in citations
                            if isinstance(citation, dict) and citation.get("source")
                        }
                    ),
                }
            )
        if endpoint == "GET /evals/latest" and response.status_code < 400:
            metadata.update(
                {
                    "suite": response.body.get("suite"),
                    "case_count": response.body.get("case_count"),
                    "failed": response.body.get("failed"),
                }
            )
        if endpoint == "GET /health" and response.status_code < 400:
            metadata.update(
                {
                    "readiness": response.body.get("readiness"),
                    "degraded_mode": response.body.get("degraded_mode"),
                }
            )
        return metadata

    def _sources(self, request_id: str) -> ApiResponse:
        report = build_source_health_report(self.source_fixture_root)
        by_name = {source.name: source for source in report.sources}
        sources = []
        for source in configured_sources():
            payload = asdict(source)
            payload.update(by_name[source.name].to_dict())
            sources.append(payload)
        return self._response(
            200,
            {
                "status": report.status,
                "degraded_mode": report.degraded_mode,
                "sources": sources,
            },
            request_id,
        )

    def _health(self, request_id: str) -> ApiResponse:
        report = build_source_health_report(self.source_fixture_root)
        return self._response(
            200,
            {
                "status": "ok",
                "service": "recallgraph-ai",
                "readiness": report.status,
                "degraded_mode": report.degraded_mode,
                "source_summary": {
                    "source_count": report.source_count,
                    "available_source_count": report.available_source_count,
                    "ready_source_count": report.ready_source_count,
                    "stale_source_count": report.stale_source_count,
                    "missing_source_count": report.missing_source_count,
                    "degraded_source_count": report.degraded_source_count,
                },
                "generated_at": report.generated_at,
            },
            request_id,
        )

    def _query(self, raw_body: bytes | str | None, request_id: str) -> ApiResponse:
        payload = self._decode_json(raw_body, request_id)
        if isinstance(payload, ApiResponse):
            return payload
        request_or_error = self._parse_query_request(payload, request_id)
        if isinstance(request_or_error, ApiResponse):
            return request_or_error
        request = request_or_error
        brief = self.workflow.ask(
            request.question,
            top_k=request.top_k,
            source_filters=request.source_filters,
        )
        return self._response(200, brief.to_dict(), request_id)

    def _latest_eval(self, request_id: str) -> ApiResponse:
        cases = load_eval_cases(default_eval_path())
        summary = run_eval_suite(self.workflow, cases)
        return self._response(200, summary.to_dict(), request_id)

    def _decode_json(self, raw_body: bytes | str | None, request_id: str) -> dict[str, Any] | ApiResponse:
        if raw_body is None or raw_body == b"" or raw_body == "":
            return self._error(400, "invalid_json", "Request body must be a JSON object", request_id)
        try:
            if isinstance(raw_body, bytes):
                raw_body = raw_body.decode("utf-8")
            payload = json.loads(raw_body)
        except json.JSONDecodeError as exc:
            return self._error(400, "invalid_json", f"Could not parse JSON body: {exc.msg}", request_id)
        if not isinstance(payload, dict):
            return self._error(400, "invalid_json", "Request body must be a JSON object", request_id)
        return payload

    def _parse_query_request(self, payload: dict[str, Any], request_id: str) -> QueryRequest | ApiResponse:
        question = payload.get("question")
        if not isinstance(question, str) or not question.strip():
            return self._error(422, "invalid_question", "question must be a non-empty string", request_id)
        top_k = payload.get("top_k", 5)
        if not isinstance(top_k, int) or top_k < 1 or top_k > 20:
            return self._error(422, "invalid_top_k", "top_k must be an integer between 1 and 20", request_id)
        source_filters = payload.get("source_filters", [])
        if not isinstance(source_filters, list) or not all(isinstance(item, str) for item in source_filters):
            return self._error(422, "invalid_source_filters", "source_filters must be a list of strings", request_id)
        known_sources = {source.name for source in configured_sources()}
        unknown_sources = sorted(set(source_filters) - known_sources)
        if unknown_sources:
            return self._error(422, "invalid_source_filter", f"Unknown source filter: {unknown_sources[0]}", request_id)
        return QueryRequest(question=question.strip(), top_k=top_k, source_filters=source_filters)

    def _check_rate_limit(self, endpoint: str, client_id: str, request_id: str) -> ApiResponse | None:
        rule = self.rate_limit_policy.rule_for(endpoint)
        if not rule:
            return None
        decision = self.rate_limiter.check(client_id, endpoint, rule)
        headers = {
            "x-ratelimit-limit": str(decision.limit),
            "x-ratelimit-remaining": str(decision.remaining),
            "x-ratelimit-reset": str(decision.reset_after_seconds),
        }
        if decision.allowed:
            return None
        return self._error(
            429,
            "rate_limited",
            f"Rate limit exceeded for {endpoint}",
            request_id,
            headers={**headers, "retry-after": str(decision.reset_after_seconds)},
            extra={"retry_after_seconds": decision.reset_after_seconds},
        )

    def _response(
        self,
        status_code: int,
        body: dict[str, Any],
        request_id: str,
        headers: dict[str, str] | None = None,
    ) -> ApiResponse:
        return ApiResponse(
            status_code=status_code,
            body=body,
            headers={"x-request-id": request_id, **(headers or {})},
        )

    def _html_response(self, status_code: int, html: str, request_id: str) -> ApiResponse:
        return ApiResponse(
            status_code=status_code,
            body=html,
            headers={
                "x-request-id": request_id,
                "content-type": "text/html; charset=utf-8",
            },
        )

    def _empty_response(self, status_code: int, request_id: str, headers: dict[str, str] | None = None) -> ApiResponse:
        return ApiResponse(
            status_code=status_code,
            body="",
            headers={"x-request-id": request_id, **(headers or {})},
        )

    def _error(
        self,
        status_code: int,
        code: str,
        message: str,
        request_id: str,
        headers: dict[str, str] | None = None,
        extra: dict[str, Any] | None = None,
    ) -> ApiResponse:
        error = {"code": code, "message": message, "request_id": request_id}
        if extra:
            error.update(extra)
        return self._response(status_code, {"error": error}, request_id, headers=headers)
