import uuid
from time import perf_counter
from typing import Literal, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from pydantic import Field

from productops.agents.analysts import answer, intent, propose, refine
from productops.domain.schema import Strict
from productops.models.provider import Live, Replay
from productops.services.analysis import compare
from productops.validation.rules import validate


class Request(Strict):
    task: Literal["copilot", "brief", "impact", "requirement", "backlog", "delivery"]
    text: str = Field(default="", max_length=3000)
    key: str = ""
    mode: Literal["Deterministic", "Replay", "Live"] = "Deterministic"


class State(TypedDict, total=False):
    question: str
    route: str
    base: dict
    context: dict
    raw: dict | None
    attempts: int
    error: str
    result: dict
    phase: str


def scoped(base, p):
    refs = base["refs"][:40]
    if not refs and base.get("source"):
        refs = ["INPUT"]
    ids = base.get("related", []) + base.get("possible", [])
    return dict(
        refs=refs,
        findings=base["summary"][:4000],
        draft=base.get("draft"),
        candidates={k: p.reqs[k][:400] for k in ids if k in p.reqs},
        questions=base.get("questions", []),
        conflict=base.get("conflict", "")[:500],
    )


def perform(p, req: Request, previous=None, store=None, provider=None):
    start = perf_counter()
    stats = dict(mode=req.mode, workflow=req.task, model="rules", errors=[], validated=False)

    def classify(s):
        route = intent(s["question"]) if req.task == "copilot" else req.task
        if (
            req.task == "copilot"
            and route == "unknown"
            and req.key in p.issues
            and any(w in req.text.lower() for w in ("it", "that", "why", "this"))
        ):
            route = "issue"
        return {"route": route}

    def retrieve(s):
        route = s["route"]
        if req.task in ("impact", "requirement"):
            base = propose(p, req.text, req.key)
        elif route == "backlog":
            base = refine(p, req.key)
        else:
            base = answer(p, route, req.text, previous, req.key)
        if route == "brief" and previous:
            changes = compare(previous, p)
            base["changes"] = changes
            base["refs"] = list(dict.fromkeys(base["refs"] + [c["Source"] for c in changes]))
        return {"base": base, "context": scoped(base, p)}

    def reason(s):
        attempt = s.get("attempts", 0) + 1
        raw = None
        error = ""
        try:
            if req.mode != "Deterministic" and s["context"]["refs"]:
                engine = provider or (Live() if req.mode == "Live" else Replay())
                raw = engine.review(s["route"], req.text, s["context"], stats)
                if raw == {} and stats["mode"] == "Deterministic":
                    raw = None
                elif raw is None:
                    raise ValueError("Invalid output")
            else:
                stats["mode"] = "Deterministic"
        except Exception as exc:
            error = type(exc).__name__
            stats["errors"].append(error)
        return dict(raw=raw, error=error, attempts=attempt)

    def check(s):
        error = s["error"]
        if not error:
            try:
                return dict(result=validate(p, s["base"], s["raw"], s["context"]), error="")
            except (ValueError, TypeError, KeyError) as exc:
                error = type(exc).__name__
                stats["errors"].append(error)
        return dict(error=error)

    def branch(s):
        if not s["error"]:
            return "present"
        if s["attempts"] < 3 and s["error"] in {
            "ValidationError",
            "ValueError",
            "JSONDecodeError",
            "APITimeoutError",
            "RateLimitError",
            "InternalServerError",
        }:
            return "reason"
        return "fallback"

    def fallback(s):
        stats.update(
            mode="Deterministic", note="Provider result unavailable or invalid. Local rules used."
        )
        return {"result": validate(p, s["base"], None, s["context"])}

    def present(s):
        return {"phase": "Awaiting human review" if "draft" in s["result"] else "Read only"}

    graph = StateGraph(State)
    for n, f in [
        ("classify", classify),
        ("retrieve", retrieve),
        ("reason", reason),
        ("check", check),
        ("fallback", fallback),
        ("present", present),
    ]:
        graph.add_node(n, f)
    graph.add_edge(START, "classify")
    graph.add_edge("classify", "retrieve")
    graph.add_edge("retrieve", "reason")
    graph.add_edge("reason", "check")
    graph.add_conditional_edges("check", branch, ["present", "fallback", "reason"])
    graph.add_edge("fallback", "present")
    graph.add_edge("present", END)
    app = graph.compile(checkpointer=InMemorySaver())
    state = app.invoke(
        {"question": req.text},
        config={"configurable": {"thread_id": str(uuid.uuid4())}, "recursion_limit": 16},
    )
    stats.update(
        validated=True,
        attempts=state["attempts"],
        route=state["route"],
        elapsed_ms=round((perf_counter() - start) * 1000),
    )
    if store:
        store.log(stats)
    return dict(**state["result"], stats=stats, phase=state["phase"])
