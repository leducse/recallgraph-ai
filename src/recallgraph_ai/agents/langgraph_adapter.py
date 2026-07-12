from __future__ import annotations

from dataclasses import dataclass
from typing import Any, TypedDict

from recallgraph_ai.agents.orchestrator import RecallGraphWorkflow
from recallgraph_ai.models import (
    AgentTraceStep,
    QueryPlan,
    RetrievalHit,
    RiskBrief,
)


INSTALL_HINT = "python -m pip install -e '.[agents]'"


class MissingLangGraphDependency(RuntimeError):
    pass


class LangGraphState(TypedDict, total=False):
    question: str
    top_k: int
    source_filters: list[str]
    plan: QueryPlan
    hits: list[RetrievalHit]
    verified_hits: list[RetrievalHit]
    severity: str
    confidence: float
    trace: list[AgentTraceStep]
    brief: RiskBrief


@dataclass(frozen=True)
class GraphNodeSpec:
    name: str
    purpose: str
    reads: tuple[str, ...]
    writes: tuple[str, ...]
    production_validation: str


LANGGRAPH_NODE_SPECS = [
    GraphNodeSpec(
        name="planner",
        purpose="Convert the analyst question into risk dimensions and source filters.",
        reads=("question", "source_filters"),
        writes=("plan", "trace"),
        production_validation="Unit tests should prove risk dimensions and filters are stable for known questions.",
    ),
    GraphNodeSpec(
        name="retrieval_agent",
        purpose="Retrieve candidate evidence chunks with hybrid lexical and metadata ranking.",
        reads=("plan", "top_k"),
        writes=("hits", "trace"),
        production_validation="Retrieval evals should track recall@k, MRR, and source coverage.",
    ),
    GraphNodeSpec(
        name="evidence_verifier",
        purpose="Filter weak evidence before any cited answer is produced.",
        reads=("plan", "hits"),
        writes=("verified_hits", "trace"),
        production_validation="Citation tests should fail when evidence does not support the planned risk dimensions.",
    ),
    GraphNodeSpec(
        name="risk_scorer",
        purpose="Assign severity and confidence from verified evidence.",
        reads=("verified_hits",),
        writes=("severity", "confidence", "trace"),
        production_validation="Classification evals should measure severity precision, recall, and calibration drift.",
    ),
    GraphNodeSpec(
        name="report_writer",
        purpose="Produce the final cited risk brief from verified evidence and trace state.",
        reads=("question", "verified_hits", "severity", "confidence", "trace"),
        writes=("brief", "trace"),
        production_validation="Faithfulness evals should compare every answer claim against cited evidence.",
    ),
]


LANGGRAPH_EDGES = [
    ("planner", "retrieval_agent"),
    ("retrieval_agent", "evidence_verifier"),
    ("evidence_verifier", "risk_scorer"),
    ("risk_scorer", "report_writer"),
]


def initial_state(
    question: str,
    top_k: int = 5,
    source_filters: list[str] | None = None,
) -> LangGraphState:
    return {
        "question": question,
        "top_k": top_k,
        "source_filters": source_filters or [],
        "trace": [],
    }


def graph_specs_as_dicts() -> list[dict[str, Any]]:
    return [
        {
            "name": spec.name,
            "purpose": spec.purpose,
            "reads": list(spec.reads),
            "writes": list(spec.writes),
            "production_validation": spec.production_validation,
        }
        for spec in LANGGRAPH_NODE_SPECS
    ]


def graph_contract_as_dict() -> dict[str, Any]:
    return {
        "runtime": "optional_langgraph",
        "install": INSTALL_HINT,
        "entrypoint": "planner",
        "terminal_node": "report_writer",
        "nodes": graph_specs_as_dicts(),
        "edges": [{"from": source, "to": target} for source, target in LANGGRAPH_EDGES],
        "deferred": [
            "Do not install LangGraph until optional dependency approval is explicit.",
            "Keep the deterministic RecallGraphWorkflow as the baseline for eval regressions.",
            "Only replace node internals with LLM calls after citation and faithfulness evals exist.",
        ],
    }


def create_langgraph_app(workflow: RecallGraphWorkflow):
    """Create the optional LangGraph app around the existing workflow nodes.

    LangGraph is imported lazily so the default local demo remains
    dependency-free. Install with `python -m pip install -e '.[agents]'`.
    """

    try:
        from langgraph.graph import END, StateGraph
    except ImportError as exc:
        raise MissingLangGraphDependency(
            f"LangGraph is optional. Install it with: {INSTALL_HINT}"
        ) from exc

    graph = StateGraph(LangGraphState)
    node_functions = _node_functions(workflow)
    for spec in LANGGRAPH_NODE_SPECS:
        graph.add_node(spec.name, node_functions[spec.name])
    graph.set_entry_point("planner")
    for source, target in LANGGRAPH_EDGES:
        graph.add_edge(source, target)
    graph.add_edge("report_writer", END)
    return graph.compile()


def invoke_langgraph_workflow(
    workflow: RecallGraphWorkflow,
    question: str,
    top_k: int = 5,
    source_filters: list[str] | None = None,
) -> RiskBrief:
    app = create_langgraph_app(workflow)
    result = app.invoke(initial_state(question, top_k=top_k, source_filters=source_filters))
    brief = result.get("brief")
    if not isinstance(brief, RiskBrief):
        raise RuntimeError("LangGraph workflow completed without a RiskBrief")
    return brief


def _node_functions(workflow: RecallGraphWorkflow) -> dict[str, Any]:
    def planner_node(state: LangGraphState) -> dict[str, Any]:
        plan, step = workflow.planner.plan(
            _require_question(state),
            source_filters=_source_filters(state),
        )
        return {"plan": plan, "trace": [*_trace(state), step]}

    def retrieval_node(state: LangGraphState) -> dict[str, Any]:
        hits, step = workflow.retriever.retrieve(
            _require_state(state, "plan"),
            top_k=_top_k(state),
        )
        return {"hits": hits, "trace": [*_trace(state), step]}

    def verifier_node(state: LangGraphState) -> dict[str, Any]:
        verified_hits, step = workflow.verifier.verify(
            _require_state(state, "plan"),
            _require_state(state, "hits"),
        )
        return {"verified_hits": verified_hits, "trace": [*_trace(state), step]}

    def scorer_node(state: LangGraphState) -> dict[str, Any]:
        severity, confidence, step = workflow.scorer.score(
            _require_state(state, "verified_hits")
        )
        return {"severity": severity, "confidence": confidence, "trace": [*_trace(state), step]}

    def writer_node(state: LangGraphState) -> dict[str, Any]:
        brief = workflow.writer.write(
            _require_question(state),
            _require_state(state, "verified_hits"),
            _require_state(state, "severity"),
            _require_state(state, "confidence"),
            _trace(state),
        )
        return {"brief": brief, "trace": brief.trace}

    return {
        "planner": planner_node,
        "retrieval_agent": retrieval_node,
        "evidence_verifier": verifier_node,
        "risk_scorer": scorer_node,
        "report_writer": writer_node,
    }


def _require_state(state: LangGraphState, key: str):
    try:
        return state[key]  # type: ignore[literal-required]
    except KeyError as exc:
        raise ValueError(f"LangGraph state missing required key: {key}") from exc


def _require_question(state: LangGraphState) -> str:
    question = state.get("question", "").strip()
    if not question:
        raise ValueError("LangGraph state missing required question")
    return question


def _top_k(state: LangGraphState) -> int:
    try:
        top_k = int(state.get("top_k", 5))
    except (TypeError, ValueError):
        return 5
    if top_k < 1:
        return 5
    return top_k


def _source_filters(state: LangGraphState) -> list[str]:
    return [str(source) for source in state.get("source_filters") or []]


def _trace(state: LangGraphState) -> list[AgentTraceStep]:
    return list(state.get("trace", []))
