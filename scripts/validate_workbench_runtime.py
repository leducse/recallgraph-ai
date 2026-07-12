from __future__ import annotations

import argparse
import json
from urllib import request
from urllib.error import HTTPError, URLError


DEFAULT_BASE_URL = "http://127.0.0.1:8088"
DEFAULT_QUESTION = "Which recalled products show fire or burn risk, and what evidence supports that?"


def main() -> None:
    parser = argparse.ArgumentParser(description="Probe a running RecallGraph AI workbench server")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    args = parser.parse_args()
    errors = validate_workbench_runtime(args.base_url.rstrip("/"))
    if errors:
        for error in errors:
            print(error)
        raise SystemExit(1)
    print(f"workbench runtime check passed: {args.base_url.rstrip('/')}/workbench")


def validate_workbench_runtime(base_url: str) -> list[str]:
    errors: list[str] = []
    workbench = _request("GET", f"{base_url}/workbench")
    if workbench.error:
        errors.append(workbench.error)
    else:
        if workbench.status != 200:
            errors.append(f"/workbench returned {workbench.status}")
        if "text/html" not in workbench.headers.get("content-type", ""):
            errors.append("/workbench did not return text/html")
        if "RecallGraph AI Workbench" not in workbench.body:
            errors.append("/workbench missing title text")

    favicon = _request("GET", f"{base_url}/favicon.ico")
    if favicon.error:
        errors.append(favicon.error)
    elif favicon.status != 204:
        errors.append(f"/favicon.ico returned {favicon.status}, expected 204")

    for path in ["/health", "/sources", "/evals/latest"]:
        response = _request("GET", f"{base_url}{path}")
        if response.error:
            errors.append(response.error)
            continue
        if response.status != 200:
            errors.append(f"{path} returned {response.status}")
            continue
        try:
            payload = json.loads(response.body)
        except json.JSONDecodeError:
            errors.append(f"{path} did not return JSON")
            continue
        if path == "/health" and payload.get("status") != "ok":
            errors.append("/health did not report liveness ok")
        if path == "/sources" and "sources" not in payload:
            errors.append("/sources missing sources list")
        if path == "/evals/latest" and payload.get("failed") != 0:
            errors.append("/evals/latest did not pass the sample eval suite")

    query = _request(
        "POST",
        f"{base_url}/query",
        json.dumps({"question": DEFAULT_QUESTION, "top_k": 5}).encode("utf-8"),
    )
    if query.error:
        errors.append(query.error)
    elif query.status != 200:
        errors.append(f"/query returned {query.status}")
    else:
        payload = json.loads(query.body)
        if payload.get("severity") != "high":
            errors.append("/query did not return high severity for the default demo")
        if not payload.get("citations"):
            errors.append("/query returned no citations")
    return errors


class RuntimeResponse:
    def __init__(self, status: int, headers: dict[str, str], body: str, error: str | None = None) -> None:
        self.status = status
        self.headers = headers
        self.body = body
        self.error = error


def _request(method: str, url: str, body: bytes | None = None) -> RuntimeResponse:
    headers = {"x-client-id": "runtime-smoke"}
    if body is not None:
        headers["content-type"] = "application/json"
    req = request.Request(url, data=body, method=method, headers=headers)
    try:
        with request.urlopen(req, timeout=10) as response:
            return RuntimeResponse(
                status=response.status,
                headers={key.lower(): value for key, value in response.headers.items()},
                body=response.read().decode("utf-8"),
            )
    except HTTPError as exc:
        return RuntimeResponse(
            status=exc.code,
            headers={key.lower(): value for key, value in exc.headers.items()},
            body=exc.read().decode("utf-8"),
        )
    except URLError as exc:
        return RuntimeResponse(status=0, headers={}, body="", error=f"{url} failed: {exc.reason}")


if __name__ == "__main__":
    main()
