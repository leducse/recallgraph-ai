from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from recallgraph_ai.api.contracts import RequestContext
from recallgraph_ai.api.service import RecallGraphApiService
from recallgraph_ai.cli import build_demo_workflow


class MissingFastApiDependency(RuntimeError):
    pass


@dataclass(frozen=True)
class RouteSpec:
    method: str
    path: str
    description: str


ROUTE_SPECS = [
    RouteSpec("GET", "/workbench", "Local analyst workbench backed by the API service."),
    RouteSpec("GET", "/health", "Health check for load balancers and smoke tests."),
    RouteSpec("GET", "/sources", "Configured public source metadata and limitations."),
    RouteSpec("POST", "/query", "Run the cited product-safety risk workflow."),
    RouteSpec("GET", "/evals/latest", "Run and return the local evaluation summary."),
]


def create_app(service: RecallGraphApiService | None = None):
    """Create the optional FastAPI app.

    FastAPI is imported lazily so the default local demo remains dependency-free.
    Install with `python -m pip install -e '.[api]'`.
    """

    try:
        from fastapi import FastAPI, Request, Response
        from fastapi.responses import HTMLResponse
        from fastapi.responses import JSONResponse
    except ImportError as exc:
        raise MissingFastApiDependency(
            "FastAPI is optional. Install it with: python -m pip install -e '.[api]'"
        ) from exc

    api_service = service or RecallGraphApiService(build_demo_workflow())
    app = FastAPI(
        title="RecallGraph AI",
        version="0.1.0",
        description="Cited product-safety intelligence API.",
    )

    @app.get("/workbench", response_class=HTMLResponse)
    async def workbench(request: Request):
        response = api_service.handle("GET", "/workbench", context=_context(request))
        return HTMLResponse(
            status_code=response.status_code,
            content=response.body,
            headers=response.headers,
        )

    @app.get("/favicon.ico")
    async def favicon(request: Request):
        response = api_service.handle("GET", "/favicon.ico", context=_context(request))
        return Response(status_code=response.status_code, content=b"", media_type="image/x-icon", headers=response.headers)

    @app.get("/health")
    async def health(request: Request):
        return _json_response(api_service.handle("GET", "/health", context=_context(request)), JSONResponse)

    @app.get("/sources")
    async def sources(request: Request):
        return _json_response(api_service.handle("GET", "/sources", context=_context(request)), JSONResponse)

    @app.post("/query")
    async def query(request: Request):
        body = await request.body()
        return _json_response(api_service.handle("POST", "/query", body, context=_context(request)), JSONResponse)

    @app.get("/evals/latest")
    async def evals_latest(request: Request):
        return _json_response(api_service.handle("GET", "/evals/latest", context=_context(request)), JSONResponse)

    return app


def route_specs_as_dicts() -> list[dict[str, str]]:
    return [spec.__dict__ for spec in ROUTE_SPECS]


def _json_response(api_response, response_cls):
    return response_cls(
        status_code=api_response.status_code,
        content=json.loads(json.dumps(api_response.body)),
        headers=api_response.headers,
    )


def _context(request) -> RequestContext:
    client = request.client.host if request.client else "local"
    return RequestContext(
        client_id=request.headers.get("x-client-id", client),
        request_id=request.headers.get("x-request-id"),
    )
