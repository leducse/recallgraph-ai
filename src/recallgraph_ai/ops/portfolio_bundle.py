from __future__ import annotations

from dataclasses import asdict
import json
from pathlib import Path
from typing import Any

from recallgraph_ai.agents.langgraph_adapter import graph_contract_as_dict
from recallgraph_ai.agents.orchestrator import RecallGraphWorkflow
from recallgraph_ai.evaluation.faithfulness import run_faithfulness_suite
from recallgraph_ai.evaluation.harness import load_eval_cases, run_eval_suite
from recallgraph_ai.evaluation.retrieval import (
    default_retrieval_eval_path,
    load_retrieval_eval_cases,
    run_retrieval_eval_suite,
)
from recallgraph_ai.ingestion.pipeline import (
    default_eval_path,
    default_sample_path,
    load_sample_records,
    records_to_chunks,
)
from recallgraph_ai.ingestion.sources import configured_sources
from recallgraph_ai.ops.telemetry import (
    eval_summary_to_gate_report,
    risk_brief_to_trace_envelope,
    trace_envelope_to_jsonl,
)
from recallgraph_ai.ops.readiness import build_release_readiness_report
from recallgraph_ai.retrieval.index import InMemoryHybridIndex


BUNDLE_SCHEMA_VERSION = "recallgraph.portfolio_bundle.v1"
DEFAULT_BUNDLE_QUESTION = "Which recalled products show fire or burn risk, and what evidence supports that?"


def build_portfolio_bundle(
    output_dir: Path,
    question: str = DEFAULT_BUNDLE_QUESTION,
    top_k: int = 5,
    sample_path: Path | None = None,
    eval_path: Path | None = None,
) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)

    workflow = _build_workflow(sample_path)
    brief = workflow.ask(question, top_k=top_k)
    cases = load_eval_cases(eval_path or default_eval_path())
    eval_summary = run_eval_suite(workflow, cases)
    eval_report = eval_summary_to_gate_report(eval_summary)
    faithfulness_report = run_faithfulness_suite(workflow, cases)
    retrieval_cases = load_retrieval_eval_cases(default_retrieval_eval_path())
    retrieval_report = run_retrieval_eval_suite(_build_index(sample_path), retrieval_cases)
    trace_envelope = risk_brief_to_trace_envelope(brief)
    trace_jsonl = trace_envelope_to_jsonl(trace_envelope)
    graph_contract = graph_contract_as_dict()
    sources = [asdict(source) for source in configured_sources()]
    readiness_report = build_release_readiness_report(project_root=Path.cwd())

    artifacts = {
        "risk_brief": "risk_brief.json",
        "readiness_report": "readiness_report.json",
        "eval_summary": "eval_summary.json",
        "eval_report": "eval_report.json",
        "faithfulness_report": "faithfulness_report.json",
        "retrieval_report": "retrieval_report.json",
        "trace_envelope": "trace_envelope.json",
        "trace_spans": "trace_spans.jsonl",
        "agent_graph": "agent_graph.json",
        "sources": "sources.json",
        "summary": "portfolio_summary.md",
        "workbench": "workbench.html",
    }

    _write_json(output_dir / artifacts["risk_brief"], brief.to_dict())
    _write_json(output_dir / artifacts["readiness_report"], readiness_report)
    _write_json(output_dir / artifacts["eval_summary"], eval_summary.to_dict())
    _write_json(output_dir / artifacts["eval_report"], eval_report)
    _write_json(output_dir / artifacts["faithfulness_report"], faithfulness_report)
    _write_json(output_dir / artifacts["retrieval_report"], retrieval_report)
    _write_json(output_dir / artifacts["trace_envelope"], trace_envelope)
    _write_text(output_dir / artifacts["trace_spans"], trace_jsonl + "\n")
    _write_json(output_dir / artifacts["agent_graph"], graph_contract)
    _write_json(output_dir / artifacts["sources"], sources)

    manifest = {
        "schema_version": BUNDLE_SCHEMA_VERSION,
        "project": "RecallGraph AI",
        "mode": "portfolio_with_productionization_patterns",
        "question": question,
        "top_k": top_k,
        "output_dir": str(output_dir),
        "artifacts": artifacts,
        "quality": {
            "severity": brief.severity,
            "confidence": brief.confidence,
            "citation_count": len(brief.citations),
            "local_demo_ready": readiness_report["local_demo_ready"],
            "production_ready": readiness_report["production_ready"],
            "eval_gate_status": eval_report["gate_status"],
            "faithfulness_gate_status": faithfulness_report["gate_status"],
            "retrieval_gate_status": retrieval_report["gate_status"],
            "eval_case_count": eval_summary.case_count,
            "eval_failed": eval_summary.failed,
            "trace_span_count": trace_envelope["workflow"]["span_count"],
        },
        "external_dependency_stance": [
            "No model-provider calls.",
            "No live public API calls.",
            "No Docker or cloud services.",
            "No optional runtime dependencies required.",
        ],
        "next_gates": [
            "Install optional FastAPI dependencies only after approval.",
            "Install optional LangGraph dependencies only after approval.",
            "Run live fixture fetches only with explicit --allow-network approval.",
            "Push to GitHub or deploy only after explicit remote-state approval.",
        ],
    }
    _write_json(output_dir / "manifest.json", manifest)
    _write_text(
        output_dir / artifacts["summary"],
        _summary_markdown(
            manifest,
            brief.to_dict(),
            eval_report,
            faithfulness_report,
            retrieval_report,
            readiness_report,
        ),
    )
    _write_text(
        output_dir / artifacts["workbench"],
        _workbench_html(
            manifest=manifest,
            brief=brief.to_dict(),
            eval_report=eval_report,
            faithfulness_report=faithfulness_report,
            retrieval_report=retrieval_report,
            readiness_report=readiness_report,
            trace_envelope=trace_envelope,
            graph_contract=graph_contract,
            sources=sources,
        ),
    )
    return manifest


def _build_workflow(sample_path: Path | None = None) -> RecallGraphWorkflow:
    return RecallGraphWorkflow(_build_index(sample_path))


def _build_index(sample_path: Path | None = None) -> InMemoryHybridIndex:
    records = load_sample_records(sample_path or default_sample_path())
    chunks = records_to_chunks(records)
    return InMemoryHybridIndex(chunks)


def _summary_markdown(
    manifest: dict[str, Any],
    brief: dict[str, Any],
    eval_report: dict[str, Any],
    faithfulness_report: dict[str, Any],
    retrieval_report: dict[str, Any],
    readiness_report: dict[str, Any],
) -> str:
    citation_titles = [citation["title"] for citation in brief["citations"]]
    lines = [
        "# RecallGraph AI Portfolio Bundle",
        "",
        "## What This Demonstrates",
        "",
        "- RAG over product-safety recall evidence.",
        "- Multi-agent workflow with planner, retrieval, verifier, scorer, and writer nodes.",
        "- Citation-gated risk brief with traceable decisions.",
        "- LLMOps-ready trace export and eval quality gates.",
        "- Production path for pgvector, LangGraph, FastAPI, CI, and observability.",
        "",
        "## Demo Question",
        "",
        manifest["question"],
        "",
        "## Demo Result",
        "",
        f"- Severity: {manifest['quality']['severity']}",
        f"- Confidence: {manifest['quality']['confidence']}",
        f"- Citations: {manifest['quality']['citation_count']}",
        f"- Local demo ready: {manifest['quality']['local_demo_ready']}",
        f"- Production ready: {manifest['quality']['production_ready']}",
        f"- Retrieval gate: {manifest['quality']['retrieval_gate_status']}",
        f"- Eval gate: {manifest['quality']['eval_gate_status']}",
        f"- Faithfulness gate: {manifest['quality']['faithfulness_gate_status']}",
        f"- Trace spans: {manifest['quality']['trace_span_count']}",
        "",
        "## Cited Evidence",
        "",
    ]
    lines.extend(f"- {title}" for title in citation_titles)
    lines.extend(
        [
            "",
            "## Release Readiness",
            "",
            f"- Local demo ready: {readiness_report['local_demo_ready']}",
            f"- Production ready: {readiness_report['production_ready']}",
            f"- Required gates passed: {readiness_report['summary']['required_passed']} / {readiness_report['summary']['required_count']}",
            f"- Advisory warnings: {readiness_report['summary']['advisory_warnings']}",
            "",
            "## Retrieval Gates",
            "",
        ]
    )
    lines.extend(
        f"- {gate['name']}: observed {gate['observed']} / threshold {gate['threshold']} / passed {gate['passed']}"
        for gate in retrieval_report["gates"]
    )
    lines.extend(
        [
            "",
            "## Eval Gates",
            "",
        ]
    )
    lines.extend(
        f"- {gate['name']}: observed {gate['observed']} / threshold {gate['threshold']} / passed {gate['passed']}"
        for gate in eval_report["gates"]
    )
    lines.extend(
        [
            "",
            "## Faithfulness Gates",
            "",
        ]
    )
    lines.extend(
        f"- {gate['name']}: observed {gate['observed']} / threshold {gate['threshold']} / passed {gate['passed']}"
        for gate in faithfulness_report["gates"]
    )
    lines.extend(
        [
            "",
            "## Artifact Map",
            "",
        ]
    )
    lines.extend(f"- {name}: `{filename}`" for name, filename in manifest["artifacts"].items())
    lines.extend(
        [
            "",
            "## Interview Talk Track",
            "",
            "1. I started with deterministic retrieval and agents so quality can be measured before model variance.",
            "2. The retrieval report measures whether expected records are ranked before answer generation.",
            "3. The evidence verifier prevents broad retrieval from becoming unsupported citations.",
            "4. The faithfulness report checks unsupported risk terms, unlinked source mentions, and citation trace coverage.",
            "5. The eval report makes answer quality gates explicit and CI-ready.",
            "6. The trace export gives each agent decision a portable span-like record.",
            "7. The production-stack docs show what is built now, what is deferred, and what requires approval.",
            "",
        ]
    )
    return "\n".join(lines)


def _workbench_html(
    manifest: dict[str, Any],
    brief: dict[str, Any],
    eval_report: dict[str, Any],
    faithfulness_report: dict[str, Any],
    retrieval_report: dict[str, Any],
    readiness_report: dict[str, Any],
    trace_envelope: dict[str, Any],
    graph_contract: dict[str, Any],
    sources: list[dict[str, Any]],
) -> str:
    payload = {
        "manifest": manifest,
        "brief": brief,
        "evalReport": eval_report,
        "faithfulnessReport": faithfulness_report,
        "retrievalReport": retrieval_report,
        "readinessReport": readiness_report,
        "trace": trace_envelope,
        "graph": graph_contract,
        "sources": sources,
    }
    payload_json = json.dumps(payload, sort_keys=True)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>RecallGraph AI Workbench</title>
  <style>
    :root {{
      color-scheme: light;
      --bg: #f7f8fb;
      --panel: #ffffff;
      --ink: #172033;
      --muted: #5d6678;
      --line: #d9dee8;
      --accent: #0b6bcb;
      --accent-2: #13795b;
      --warn: #9a5300;
      --shadow: 0 12px 30px rgba(23, 32, 51, 0.08);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      line-height: 1.45;
    }}
    header {{
      border-bottom: 1px solid var(--line);
      background: var(--panel);
    }}
    .shell {{
      width: min(1180px, calc(100vw - 32px));
      margin: 0 auto;
    }}
    .topbar {{
      display: flex;
      justify-content: space-between;
      gap: 24px;
      padding: 24px 0;
      align-items: flex-start;
    }}
    h1 {{
      margin: 0 0 6px;
      font-size: clamp(24px, 3vw, 34px);
      letter-spacing: 0;
    }}
    .subtitle {{
      margin: 0;
      color: var(--muted);
      max-width: 760px;
    }}
    .status {{
      display: grid;
      grid-template-columns: repeat(6, minmax(90px, 1fr));
      gap: 8px;
      min-width: 360px;
    }}
    .metric {{
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 10px 12px;
      background: #fbfcfe;
    }}
    .metric strong {{
      display: block;
      font-size: 18px;
    }}
    .metric span {{
      color: var(--muted);
      font-size: 12px;
    }}
    main {{
      display: grid;
      grid-template-columns: 280px 1fr;
      gap: 20px;
      padding: 22px 0 40px;
    }}
    nav {{
      align-self: start;
      position: sticky;
      top: 16px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: var(--panel);
      box-shadow: var(--shadow);
      overflow: hidden;
    }}
    button {{
      width: 100%;
      border: 0;
      border-bottom: 1px solid var(--line);
      background: transparent;
      padding: 13px 14px;
      text-align: left;
      font: inherit;
      color: var(--ink);
      cursor: pointer;
    }}
    button:hover, button[aria-selected="true"] {{
      background: #eef5ff;
      color: var(--accent);
    }}
    section {{
      display: none;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: var(--panel);
      box-shadow: var(--shadow);
      padding: 22px;
    }}
    section.active {{ display: block; }}
    h2 {{ margin: 0 0 14px; font-size: 22px; }}
    h3 {{ margin: 20px 0 8px; font-size: 16px; }}
    .answer {{
      border-left: 4px solid var(--accent);
      padding: 12px 14px;
      background: #f2f7ff;
      border-radius: 6px;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 14px;
    }}
    .item {{
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 14px;
      background: #fbfcfe;
      min-width: 0;
    }}
    .item p {{ margin: 6px 0 0; color: var(--muted); }}
    .badge {{
      display: inline-flex;
      border-radius: 999px;
      padding: 3px 9px;
      background: #eaf6f1;
      color: var(--accent-2);
      font-size: 12px;
      font-weight: 700;
    }}
    .warn {{ color: var(--warn); }}
    pre {{
      overflow: auto;
      background: #101828;
      color: #e6edf7;
      border-radius: 8px;
      padding: 14px;
      max-height: 420px;
    }}
    code {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }}
    @media (max-width: 860px) {{
      .topbar {{ display: block; }}
      .status {{ min-width: 0; margin-top: 16px; grid-template-columns: 1fr; }}
      main {{ grid-template-columns: 1fr; }}
      nav {{ position: static; }}
      .grid {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
  <header>
    <div class="shell topbar">
      <div>
        <h1>RecallGraph AI Workbench</h1>
        <p class="subtitle">Static portfolio review artifact for a cited product-safety RAG workflow with agents, eval gates, trace export, and production-stack evidence.</p>
      </div>
      <div class="status" aria-label="Quality summary">
        <div class="metric"><strong id="severity"></strong><span>Severity</span></div>
        <div class="metric"><strong id="readyStatus"></strong><span>Ready</span></div>
        <div class="metric"><strong id="retrievalStatus"></strong><span>Retrieval</span></div>
        <div class="metric"><strong id="evalStatus"></strong><span>Eval gate</span></div>
        <div class="metric"><strong id="faithfulnessStatus"></strong><span>Faithfulness</span></div>
        <div class="metric"><strong id="spanCount"></strong><span>Trace spans</span></div>
      </div>
    </div>
  </header>
  <main class="shell">
    <nav aria-label="Workbench sections">
      <button type="button" data-panel="brief" aria-selected="true">Risk Brief</button>
      <button type="button" data-panel="readiness">Readiness</button>
      <button type="button" data-panel="retrieval">Retrieval</button>
      <button type="button" data-panel="evals">Eval Gates</button>
      <button type="button" data-panel="trace">Agent Trace</button>
      <button type="button" data-panel="graph">Graph Contract</button>
      <button type="button" data-panel="sources">Sources</button>
      <button type="button" data-panel="artifacts">Artifacts</button>
    </nav>
    <div>
      <section id="brief" class="active">
        <h2>Risk Brief</h2>
        <p><strong>Question:</strong> <span id="question"></span></p>
        <div class="answer" id="answer"></div>
        <h3>Citations</h3>
        <div class="grid" id="citations"></div>
      </section>
      <section id="readiness">
        <h2>Release Readiness</h2>
        <div class="grid" id="readinessGates"></div>
        <h3>Deferred Production Gaps</h3>
        <div class="grid" id="readinessGaps"></div>
      </section>
      <section id="retrieval">
        <h2>Retrieval Quality</h2>
        <div class="grid" id="retrievalGates"></div>
        <h3>Retrieval Cases</h3>
        <div class="grid" id="retrievalCases"></div>
      </section>
      <section id="evals">
        <h2>Eval Gates</h2>
        <div class="grid" id="gates"></div>
        <h3>Case Results</h3>
        <div class="grid" id="cases"></div>
        <h3>Citation Faithfulness</h3>
        <div class="grid" id="faithfulnessGates"></div>
        <h3>Faithfulness Cases</h3>
        <div class="grid" id="faithfulnessCases"></div>
      </section>
      <section id="trace">
        <h2>Agent Trace</h2>
        <div class="grid" id="spans"></div>
      </section>
      <section id="graph">
        <h2>Graph Contract</h2>
        <div class="grid" id="nodes"></div>
      </section>
      <section id="sources">
        <h2>Configured Sources</h2>
        <div class="grid" id="sourceList"></div>
      </section>
      <section id="artifacts">
        <h2>Bundle Artifacts</h2>
        <div class="grid" id="artifactList"></div>
        <h3>Manifest</h3>
        <pre><code id="manifestJson"></code></pre>
      </section>
    </div>
  </main>
  <script id="bundle-data" type="application/json">{payload_json}</script>
  <script>
    const data = JSON.parse(document.getElementById("bundle-data").textContent);
    const brief = data.brief;
    const manifest = data.manifest;
    document.getElementById("severity").textContent = manifest.quality.severity;
    document.getElementById("readyStatus").textContent = manifest.quality.local_demo_ready ? "pass" : "fail";
    document.getElementById("retrievalStatus").textContent = manifest.quality.retrieval_gate_status;
    document.getElementById("evalStatus").textContent = manifest.quality.eval_gate_status;
    document.getElementById("faithfulnessStatus").textContent = manifest.quality.faithfulness_gate_status;
    document.getElementById("spanCount").textContent = manifest.quality.trace_span_count;
    document.getElementById("question").textContent = manifest.question;
    document.getElementById("answer").textContent = brief.answer;
    document.getElementById("manifestJson").textContent = JSON.stringify(manifest, null, 2);

    function item(title, body, badge) {{
      const node = document.createElement("div");
      node.className = "item";
      const safeBadge = badge ? `<span class="badge">${{badge}}</span>` : "";
      node.innerHTML = `${{safeBadge}}<h3>${{title}}</h3><p>${{body}}</p>`;
      return node;
    }}
    function fill(id, nodes) {{
      const root = document.getElementById(id);
      nodes.forEach(node => root.appendChild(node));
    }}

    fill("citations", brief.citations.map(c => item(c.title, `${{c.source}} / ${{c.record_id}}<br>${{c.text}}`, "citation")));
    fill("readinessGates", data.readinessReport.gates.map(g => item(g.name, `${{g.category}} / ${{g.severity}}<br>${{g.evidence}}<br><span class="warn">Risk:</span> ${{g.risk_if_failed}}`, g.status)));
    fill("readinessGaps", data.readinessReport.deferred_production_gaps.map((gap, index) => item(`Gap ${{index + 1}}`, gap, "deferred")));
    fill("retrievalGates", data.retrievalReport.gates.map(g => item(g.name, `observed ${{g.observed}} / threshold ${{g.threshold}}`, g.passed ? "pass" : "fail")));
    fill("retrievalCases", data.retrievalReport.cases.map(c => item(c.case_id, `recall@k ${{c.recall_at_k}} / MRR ${{c.reciprocal_rank}}<br>${{c.notes}}`, c.passed ? "pass" : "fail")));
    fill("gates", data.evalReport.gates.map(g => item(g.name, `observed ${{g.observed}} / threshold ${{g.threshold}}`, g.passed ? "pass" : "fail")));
    fill("cases", data.evalReport.cases.map(c => item(c.case_id, c.notes, c.passed ? "pass" : "fail")));
    fill("faithfulnessGates", data.faithfulnessReport.gates.map(g => item(g.name, `observed ${{g.observed}} / threshold ${{g.threshold}}`, g.passed ? "pass" : "fail")));
    fill("faithfulnessCases", data.faithfulnessReport.cases.map(c => item(c.case_id, c.notes, c.passed ? "pass" : "fail")));
    fill("spans", data.trace.spans.map(s => item(s.name, s.attributes["agent.decision"] || s.attributes["workflow.name"], `#${{s.order}}`)));
    fill("nodes", data.graph.nodes.map(n => item(n.name, `${{n.purpose}}<br><span class="warn">Validation:</span> ${{n.production_validation}}`, "node")));
    fill("sourceList", data.sources.map(s => item(s.name, `${{s.data_kind}}<br>${{s.limitations.join("<br>")}}`, s.auth_required ? "auth" : "public")));
    fill("artifactList", Object.entries(manifest.artifacts).map(([name, file]) => item(name, `<code>${{file}}</code>`, "file")));

    document.querySelectorAll("nav button").forEach(button => {{
      button.addEventListener("click", () => {{
        document.querySelectorAll("nav button").forEach(item => item.setAttribute("aria-selected", "false"));
        document.querySelectorAll("section").forEach(panel => panel.classList.remove("active"));
        button.setAttribute("aria-selected", "true");
        document.getElementById(button.dataset.panel).classList.add("active");
      }});
    }});
  </script>
</body>
</html>
"""


def _write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _write_text(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")
