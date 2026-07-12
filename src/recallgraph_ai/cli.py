from __future__ import annotations

import argparse
import json
from pathlib import Path

from recallgraph_ai.agents.orchestrator import RecallGraphWorkflow
from recallgraph_ai.evaluation.faithfulness import run_faithfulness_suite
from recallgraph_ai.evaluation.harness import load_eval_cases, run_eval_suite
from recallgraph_ai.evaluation.retrieval import (
    default_retrieval_eval_path,
    load_retrieval_eval_cases,
    run_retrieval_eval_suite,
)
from recallgraph_ai.ingestion.fetcher import (
    build_fetch_plan,
    evaluate_fetch_budget,
    fetch_and_write_fixture,
)
from recallgraph_ai.ingestion.backfill import run_local_backfill_drill
from recallgraph_ai.ingestion.fixtures import load_fixture_directory
from recallgraph_ai.ingestion.pipeline import (
    default_eval_path,
    default_sample_path,
    load_sample_records,
    records_to_chunks,
)
from recallgraph_ai.ingestion.sources import configured_sources
from recallgraph_ai.ops.performance import (
    DEFAULT_QUERY_PERFORMANCE_BUDGET,
    PerformanceBudget,
    measure_query_workflow,
)
from recallgraph_ai.ops.audit import run_local_audit_drill
from recallgraph_ai.ops.readiness import build_release_readiness_report
from recallgraph_ai.ops.recovery import run_local_recovery_drill
from recallgraph_ai.ops.telemetry import (
    eval_summary_to_gate_report,
    risk_brief_to_trace_envelope,
    trace_envelope_to_jsonl,
)
from recallgraph_ai.retrieval.index import InMemoryHybridIndex
from recallgraph_ai.storage.sqlite_repo import SQLiteRecallRepository


DEFAULT_QUESTION = "Which recalled products show fire or burn risk, and what evidence supports that?"


def build_demo_workflow(sample_path: Path | None = None) -> RecallGraphWorkflow:
    return RecallGraphWorkflow(build_demo_index(sample_path))


def build_demo_index(sample_path: Path | None = None) -> InMemoryHybridIndex:
    records = load_sample_records(sample_path or default_sample_path())
    chunks = records_to_chunks(records)
    return InMemoryHybridIndex(chunks)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="RecallGraph AI local demo")
    subparsers = parser.add_subparsers(dest="command", required=True)

    demo_parser = subparsers.add_parser("demo", help="Run a local cited risk brief")
    demo_parser.add_argument("--question", default=DEFAULT_QUESTION)
    demo_parser.add_argument("--top-k", type=int, default=5)
    demo_parser.add_argument("--sample-path", type=Path)

    eval_parser = subparsers.add_parser("eval", help="Run the sample eval suite")
    eval_parser.add_argument("--sample-path", type=Path)
    eval_parser.add_argument("--eval-path", type=Path)

    eval_report_parser = subparsers.add_parser("eval-report", help="Run evals and print an LLMOps gate report")
    eval_report_parser.add_argument("--sample-path", type=Path)
    eval_report_parser.add_argument("--eval-path", type=Path)

    faithfulness_parser = subparsers.add_parser("faithfulness-report", help="Run citation faithfulness evals")
    faithfulness_parser.add_argument("--sample-path", type=Path)
    faithfulness_parser.add_argument("--eval-path", type=Path)

    retrieval_parser = subparsers.add_parser("retrieval-report", help="Run retrieval quality evals")
    retrieval_parser.add_argument("--sample-path", type=Path)
    retrieval_parser.add_argument("--retrieval-path", type=Path)

    trace_parser = subparsers.add_parser("trace-demo", help="Run a demo query and print an LLMOps trace export")
    trace_parser.add_argument("--question", default=DEFAULT_QUESTION)
    trace_parser.add_argument("--top-k", type=int, default=5)
    trace_parser.add_argument("--sample-path", type=Path)
    trace_parser.add_argument("--format", choices=["json", "jsonl"], default="json")

    bundle_parser = subparsers.add_parser("portfolio-bundle", help="Write a local portfolio review bundle")
    bundle_parser.add_argument("--output-dir", type=Path, default=Path("outputs/portfolio_review"))
    bundle_parser.add_argument("--question", default=DEFAULT_QUESTION)
    bundle_parser.add_argument("--top-k", type=int, default=5)
    bundle_parser.add_argument("--sample-path", type=Path)
    bundle_parser.add_argument("--eval-path", type=Path)

    serve_parser = subparsers.add_parser("serve", help="Run the local JSON API server")
    serve_parser.add_argument("--host", default="127.0.0.1")
    serve_parser.add_argument("--port", type=int, default=8088)

    fastapi_parser = subparsers.add_parser("serve-fastapi", help="Run the optional FastAPI app")
    fastapi_parser.add_argument("--host", default="127.0.0.1")
    fastapi_parser.add_argument("--port", type=int, default=8090)

    store_parser = subparsers.add_parser("store-demo", help="Persist sample records to a local SQLite store")
    store_parser.add_argument("--db-path", type=Path, default=Path("data/local/recallgraph.sqlite"))
    store_parser.add_argument("--sample-path", type=Path)

    fixture_parser = subparsers.add_parser("fixture-demo", help="Normalize source-shaped fixtures into SQLite")
    fixture_parser.add_argument("--fixture-root", type=Path, default=Path("data/fixtures"))
    fixture_parser.add_argument("--db-path", type=Path, default=Path("data/local/fixtures.sqlite"))

    backfill_parser = subparsers.add_parser("backfill-drill", help="Run the local idempotent fixture backfill drill")
    backfill_parser.add_argument("--fixture-root", type=Path, default=Path("data/fixtures"))
    backfill_parser.add_argument("--db-path", type=Path, default=Path("data/local/backfill.sqlite"))
    backfill_parser.add_argument("--report-path", type=Path, default=Path("outputs/backfill_report.json"))

    health_parser = subparsers.add_parser("source-health", help="Print cached source freshness and degraded-mode status")
    health_parser.add_argument("--fixture-root", type=Path, default=Path("data/fixtures"))
    health_parser.add_argument("--stale-after-days", type=int, default=14)

    fetch_parser = subparsers.add_parser("fetch-fixture", help="Plan or run a bounded public API fixture fetch")
    fetch_parser.add_argument("--source", required=True, choices=["cpsc", "openfda_food", "openfda_device", "openfda_drug", "nhtsa"])
    fetch_parser.add_argument("--fixture-root", type=Path, default=Path("data/fixtures"))
    fetch_parser.add_argument("--output-name")
    fetch_parser.add_argument("--product-name")
    fetch_parser.add_argument("--recall-id")
    fetch_parser.add_argument("--search")
    fetch_parser.add_argument("--limit", type=int, default=10)
    fetch_parser.add_argument("--make")
    fetch_parser.add_argument("--model")
    fetch_parser.add_argument("--model-year", type=int)
    fetch_parser.add_argument("--allow-network", action="store_true")

    subparsers.add_parser("sources", help="Print configured public source specs")
    subparsers.add_parser("agent-graph", help="Print the optional LangGraph workflow contract")
    security_parser = subparsers.add_parser("security-report", help="Print the local security posture report")
    security_parser.add_argument("--scan-root", type=Path, default=Path("."))

    perf_parser = subparsers.add_parser("perf-report", help="Run the local query performance budget")
    perf_parser.add_argument("--sample-path", type=Path)
    perf_parser.add_argument("--iterations", type=int, default=5)
    perf_parser.add_argument("--max-p95-ms", type=float, default=DEFAULT_QUERY_PERFORMANCE_BUDGET.max_p95_ms)
    perf_parser.add_argument("--max-mean-ms", type=float, default=DEFAULT_QUERY_PERFORMANCE_BUDGET.max_mean_ms)
    perf_parser.add_argument(
        "--min-success-rate",
        type=float,
        default=DEFAULT_QUERY_PERFORMANCE_BUDGET.min_success_rate,
    )

    readiness_parser = subparsers.add_parser("readiness-report", help="Run the local release readiness gate")
    readiness_parser.add_argument("--project-root", type=Path, default=Path("."))
    readiness_parser.add_argument("--sample-path", type=Path)
    readiness_parser.add_argument("--eval-path", type=Path)
    readiness_parser.add_argument("--retrieval-path", type=Path)
    readiness_parser.add_argument("--fixture-root", type=Path)
    readiness_parser.add_argument("--performance-iterations", type=int, default=5)

    recovery_parser = subparsers.add_parser("recovery-drill", help="Run the local backup and restore drill")
    recovery_parser.add_argument("--project-root", type=Path, default=Path("."))
    recovery_parser.add_argument("--fixture-root", type=Path)
    recovery_parser.add_argument("--source-db-path", type=Path)
    recovery_parser.add_argument("--restore-db-path", type=Path)
    recovery_parser.add_argument("--snapshot-path", type=Path)
    recovery_parser.add_argument("--report-path", type=Path)
    recovery_parser.add_argument("--question", default=DEFAULT_QUESTION)

    audit_parser = subparsers.add_parser("audit-drill", help="Run the local audit-event trail drill")
    audit_parser.add_argument("--project-root", type=Path, default=Path("."))
    audit_parser.add_argument("--audit-path", type=Path)
    audit_parser.add_argument("--report-path", type=Path)

    args = parser.parse_args(argv)
    if args.command == "demo":
        workflow = build_demo_workflow(args.sample_path)
        brief = workflow.ask(args.question, top_k=args.top_k)
        print(json.dumps(brief.to_dict(), indent=2))
    elif args.command == "eval":
        workflow = build_demo_workflow(args.sample_path)
        cases = load_eval_cases(args.eval_path or default_eval_path())
        summary = run_eval_suite(workflow, cases)
        print(json.dumps(summary.to_dict(), indent=2))
        if summary.failed:
            raise SystemExit(1)
    elif args.command == "eval-report":
        workflow = build_demo_workflow(args.sample_path)
        cases = load_eval_cases(args.eval_path or default_eval_path())
        summary = run_eval_suite(workflow, cases)
        report = eval_summary_to_gate_report(summary)
        print(json.dumps(report, indent=2))
        if report["gate_status"] != "pass":
            raise SystemExit(1)
    elif args.command == "faithfulness-report":
        workflow = build_demo_workflow(args.sample_path)
        cases = load_eval_cases(args.eval_path or default_eval_path())
        report = run_faithfulness_suite(workflow, cases)
        print(json.dumps(report, indent=2))
        if report["gate_status"] != "pass":
            raise SystemExit(1)
    elif args.command == "retrieval-report":
        index = build_demo_index(args.sample_path)
        cases = load_retrieval_eval_cases(args.retrieval_path or default_retrieval_eval_path())
        report = run_retrieval_eval_suite(index, cases)
        print(json.dumps(report, indent=2))
        if report["gate_status"] != "pass":
            raise SystemExit(1)
    elif args.command == "trace-demo":
        workflow = build_demo_workflow(args.sample_path)
        brief = workflow.ask(args.question, top_k=args.top_k)
        envelope = risk_brief_to_trace_envelope(brief)
        if args.format == "jsonl":
            print(trace_envelope_to_jsonl(envelope))
        else:
            print(json.dumps(envelope, indent=2))
    elif args.command == "portfolio-bundle":
        from recallgraph_ai.ops.portfolio_bundle import build_portfolio_bundle

        manifest = build_portfolio_bundle(
            output_dir=args.output_dir,
            question=args.question,
            top_k=args.top_k,
            sample_path=args.sample_path,
            eval_path=args.eval_path,
        )
        print(json.dumps(manifest, indent=2))
    elif args.command == "sources":
        print(json.dumps([source.__dict__ for source in configured_sources()], indent=2))
    elif args.command == "agent-graph":
        from recallgraph_ai.agents.langgraph_adapter import graph_contract_as_dict

        print(json.dumps(graph_contract_as_dict(), indent=2))
    elif args.command == "security-report":
        from recallgraph_ai.security.policy import build_security_posture_report

        print(json.dumps(build_security_posture_report(args.scan_root), indent=2))
    elif args.command == "perf-report":
        workflow = build_demo_workflow(args.sample_path)
        budget = PerformanceBudget(
            name="local_query_workflow",
            max_p95_ms=args.max_p95_ms,
            max_mean_ms=args.max_mean_ms,
            min_success_rate=args.min_success_rate,
        )
        report = measure_query_workflow(
            workflow=workflow,
            iterations=args.iterations,
            budget=budget,
        )
        print(json.dumps(report.to_dict(), indent=2))
        if not report.summary["passed"]:
            raise SystemExit(1)
    elif args.command == "readiness-report":
        report = build_release_readiness_report(
            project_root=args.project_root,
            sample_path=args.sample_path,
            eval_path=args.eval_path,
            retrieval_path=args.retrieval_path,
            fixture_root=args.fixture_root,
            performance_iterations=args.performance_iterations,
        )
        print(json.dumps(report, indent=2))
        if not report["local_demo_ready"]:
            raise SystemExit(1)
    elif args.command == "recovery-drill":
        project_root = args.project_root
        report = run_local_recovery_drill(
            fixture_root=args.fixture_root or project_root / "data" / "fixtures",
            source_db_path=args.source_db_path or project_root / "data" / "local" / "recovery_source.sqlite",
            restore_db_path=args.restore_db_path or project_root / "data" / "local" / "recovery_restored.sqlite",
            snapshot_path=args.snapshot_path or project_root / "outputs" / "recovery_snapshot.json",
            question=args.question,
        )
        report_json = json.dumps(report, indent=2)
        print(report_json)
        if args.report_path:
            args.report_path.parent.mkdir(parents=True, exist_ok=True)
            args.report_path.write_text(report_json + "\n", encoding="utf-8")
        if report["gate_status"] != "pass":
            raise SystemExit(1)
    elif args.command == "audit-drill":
        project_root = args.project_root
        report = run_local_audit_drill(
            project_root=project_root,
            audit_path=args.audit_path or project_root / "outputs" / "audit_events.jsonl",
            report_path=args.report_path,
        )
        print(json.dumps(report, indent=2))
        if report["gate_status"] != "pass":
            raise SystemExit(1)
    elif args.command == "serve":
        from recallgraph_ai.api.server import run_server

        run_server(host=args.host, port=args.port)
    elif args.command == "serve-fastapi":
        try:
            import uvicorn
        except ImportError as exc:
            raise SystemExit(
                "FastAPI/Uvicorn are optional. Install them with: "
                "python -m pip install -e '.[api]'"
            ) from exc

        uvicorn.run(
            "recallgraph_ai.api.fastapi_app:create_app",
            host=args.host,
            port=args.port,
            factory=True,
        )
    elif args.command == "store-demo":
        records = load_sample_records(args.sample_path or default_sample_path())
        chunks = records_to_chunks(records)
        repo = SQLiteRecallRepository(args.db_path)
        repo.initialize()
        repo.save_records_and_chunks(records, chunks)
        workflow = RecallGraphWorkflow(InMemoryHybridIndex(repo.list_chunks()))
        brief = workflow.ask(DEFAULT_QUESTION)
        run_id = repo.save_risk_brief(brief)
        print(json.dumps({"db_path": str(args.db_path), "stats": repo.stats(), "agent_run_id": run_id}, indent=2))
    elif args.command == "fixture-demo":
        fixture_records = load_fixture_directory(args.fixture_root)
        records = [record for record, _raw in fixture_records]
        chunks = records_to_chunks(records)
        repo = SQLiteRecallRepository(args.db_path)
        repo.initialize()
        repo.save_records_and_chunks(records, chunks)
        for record, raw in fixture_records:
            repo.save_raw_payload(record.source, record.source_id, raw, record.record_id)
        print(json.dumps({"db_path": str(args.db_path), "stats": repo.stats()}, indent=2))
    elif args.command == "backfill-drill":
        report = run_local_backfill_drill(
            fixture_root=args.fixture_root,
            db_path=args.db_path,
            report_path=args.report_path,
        )
        print(json.dumps(report, indent=2))
        if report["gate_status"] != "pass":
            raise SystemExit(1)
    elif args.command == "source-health":
        from recallgraph_ai.ops.availability import build_source_health_report

        report = build_source_health_report(
            fixture_root=args.fixture_root,
            stale_after_days=args.stale_after_days,
        )
        print(json.dumps(report.to_dict(), indent=2))
    elif args.command == "fetch-fixture":
        plan = build_fetch_plan(
            source=args.source,
            fixture_root=args.fixture_root,
            output_name=args.output_name,
            product_name=args.product_name,
            recall_id=args.recall_id,
            search=args.search,
            limit=args.limit,
            make=args.make,
            model=args.model,
            model_year=args.model_year,
        )
        budget_decision = evaluate_fetch_budget(plan)
        if not args.allow_network:
            print(json.dumps({"mode": "dry-run", "plan": plan.to_dict(), "budget": budget_decision.to_dict()}, indent=2))
            return
        output_path = fetch_and_write_fixture(plan)
        print(json.dumps({"mode": "fetched", "plan": plan.to_dict(), "budget": budget_decision.to_dict(), "written": str(output_path)}, indent=2))


if __name__ == "__main__":
    main()
