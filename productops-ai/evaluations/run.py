"""Independent reference expectations for deterministic and authored replay behavior."""

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from productops.agents.analysts import EXAMPLE
from productops.domain.schema import Draft
from productops.graph.engine import build, diagnostics, impact, trace
from productops.integrations.local import Fixture, specifications
from productops.metrics.core import metrics
from productops.services.analysis import compare, findings, quality, ranked
from productops.storage.store import Store
from productops.workflows.coordinator import Request, perform


def run():
    p = Fixture().fetch()
    prev = Fixture("yesterday").fetch()
    results = []

    def case(name, ok, kind="deterministic"):
        results.append(
            dict(
                id=f"EV-{len(results) + 1:02}",
                scenario=name,
                outcome="passed" if ok else "failed",
                execution=kind,
            )
        )

    def ask(t, text="", key="", mode="Deterministic", provider=None):
        return perform(p, Request(task=t, text=text, key=key, mode=mode), prev, provider=provider)

    case(
        "Markdown heading excluded",
        specifications("# Heading\n- Send alerts", "a.md") == ["Send alerts"],
    )
    case(
        "JSON text record normalized",
        specifications('[{"text":"Book a visit"}]', "x.json") == ["Book a visit"],
    )
    case(
        "Two independent requirements identified",
        len(specifications("Send alerts\nProvide a calendar")) == 2,
    )
    new = ask("requirement", "Offer quick check-in for guests", "New")
    case(
        "New backlog ID reserved without writes",
        new["draft"]["key"] == "BOOK-116" and "BOOK-116" not in p.issues,
    )
    case("New epic linked to draft", new["draft"]["epic_id"] == "EPIC-007")
    case("Ambiguity surfaced", bool(new["questions"]))
    case("Missing acceptance criteria", not quality(p, "BOOK-107")["invest"]["Testable"])
    case("Duplicate candidate", "BOOK-113" in quality(p, "BOOK-107")["duplicates"])
    case("Dependency referenced only in prose", quality(p, "BOOK-114")["missing"] == ["BOOK-104"])
    case("Oversized story split", len(ask("backlog", key="BOOK-114")["split"]) == 2)
    case("Expired blocker ranked first", ranked(p)[0]["ID"] == "BOOK-103")
    case("Immediate prerequisite", trace(p, "BOOK-104")["direct"] == ["BOOK-103"])
    case(
        "Downstream propagation",
        set(trace(p, "BOOK-103")["downstream"]) == {"BOOK-104", "BOOK-109", "BOOK-115"},
    )
    case("Graph has no initial cycle", not diagnostics(p)["cycle"])
    altered = p.model_copy(deep=True)
    altered.issues["BOOK-103"].deps = ["BOOK-104"]
    case("Introduced cycle detected", bool(diagnostics(altered)["cycle"]))
    scenario = ask("impact", EXAMPLE, mode="Replay")
    case("Existing cancellation policy selected", scenario["draft"]["requirement_id"] == "REQ-006")
    case(
        "Boundary, before and after",
        all(
            any(x in c for c in scenario["draft"]["ac"])
            for x in ["exactly 24", "one minute remaining", "minus one minute"]
        ),
    )
    case("Conflicting original identified", "any time" in scenario["conflict"])
    case(
        "Inferred rescheduling rule separated",
        "REQ-007" in scenario["possible"] and "REQ-007" not in scenario["refs"],
    )
    case("Notification PR linked", "PR-33" in scenario["graph"]["prs"])
    case("Exposure across releases", set(scenario["graph"]["releases"]) == {"Pilot", "Insights"})
    gold = {
        "REQ-006": {"BOOK-101", "BOOK-102", "BOOK-105", "BOOK-106", "BOOK-112"},
        "REQ-007": {"BOOK-103", "BOOK-104", "BOOK-109", "BOOK-115"},
        "REQ-013": set(),
    }
    predicted = set()
    truth = set()
    for k, w in gold.items():
        got = set(impact(p, k)["issues"])
        case("Exact issue impact for " + k, got == w)
        predicted.update((k, a) for a in got)
        truth.update((k, a) for a in w)
    m = metrics(p)
    for k, expected in [
        ("points", 34),
        ("earned", 13),
        ("blocked", 2),
        ("ready", 4),
        ("covered", 12),
        ("overdue", 1),
    ]:
        case("Reconcile " + k, m[k] == expected)
    known = {
        "done_open": "PR-34",
        "orphan": "PR-35",
        "quiet": "BOOK-108",
        "aging": "PR-33",
        "blocked": "BOOK-104",
        "scope": "BOOK-111",
        "waiting": "BOOK-109",
        "overdue": "BOOK-103",
        "goal": "BOOK-104",
        "ci": "PR-33",
    }
    f = findings(p)
    found = 0
    for code, ref in known.items():
        ok = any(r["code"] == code and ref in r["refs"] for r in f)
        found += int(ok)
        case("Evidence for " + code, ok)
    case(
        "New and resolved blockers", len([x for x in compare(prev, p) if "Blocked" in x["Change"]]) == 2
    )
    case(
        "Gap answer grounded",
        set(ask("copilot", "Which requirements lack coverage?")["refs"]) == {"REQ-013", "REQ-014"},
    )
    case("Unknown issue abstention", not ask("copilot", "Why is BOOK-999 blocked?")["refs"])
    case("No ranking people", not ask("copilot", "Who is the worst developer?")["refs"])
    replay = [
        scenario,
        ask("brief", mode="Replay"),
        ask("backlog", key="BOOK-107", mode="Replay"),
        ask("copilot", "Why is BOOK-104 blocked?", mode="Replay"),
        ask("requirement", EXAMPLE, mode="Replay"),
    ]
    valid = 0
    refs = []
    universe = set(build(p)) | set(p.commits) | set(build(prev))
    for r in replay:
        ok = (
            r["stats"]["mode"] == "Replay"
            and r["stats"]["validated"]
            and bool(r.get("advice"))
            and (not r.get("draft") or bool(Draft.model_validate(r["draft"])))
        )
        valid += int(ok)
        refs.extend(r.get("citations", []))
        case("Authored replay · " + r["stats"]["workflow"], ok, "authored replay")
    case("Every replay citation exists", bool(refs) and set(refs) <= universe)
    case(
        "Unknown request uses local rules",
        ask("impact", EXAMPLE.replace("24", "36"), mode="Replay")["stats"]["mode"] == "Deterministic",
    )

    class Stub:
        def __init__(self, fail):
            self.fail = fail

        def review(self, *args):
            if self.fail:
                raise ConnectionError("offline")
            return {"unsupported": "unknown"}

    for fail in [False, True]:
        a = ask("brief", mode="Live", provider=Stub(fail))
        case(
            "API error isolated" if fail else "Malformed output stopped after two retries",
            a["stats"]["mode"] == "Deterministic" and a["stats"]["attempts"] == (1 if fail else 3),
            "provider double",
        )
    with tempfile.TemporaryDirectory() as home:
        db = Store(Path(home) / "demo.db")
        v, _ = db.current()
        d = scenario["draft"]
        q = db.submit(v, d, scenario["refs"])
        case("Queue leaves baseline unchanged", db.current() == (v, p))
        db.decide(q, "Reject", "Policy exception unresolved")
        case("Rejection preserved original", db.current() == (v, p))
        q = db.submit(v, d, scenario["refs"])
        db.decide(q, "Approve", "Boundary confirmed")
        case("Approval changes local policy", db.current()[1].reqs["REQ-006"] == EXAMPLE)
        case("Decision log retains both outcomes", len(db.rows("audit")) == 2)
        db.reset()
        case("Reset restores seeded snapshots", db.current()[1] == p and not db.rows("audit"))
        real = Store(Path(home) / "connected.db", False)
        real.sync(Fixture())
        v, _ = real.current()
        real.decide(real.submit(v, d, scenario["refs"]), "Approve", "Local log only")
        case("Connected approval cannot execute externally", real.current() == (v, p), "fixture adapter")
    passed = sum(x["outcome"] == "passed" for x in results)
    return dict(
        total=len(results),
        passed=passed,
        failed=len(results) - passed,
        skipped=0,
        unexecuted=[
            "Live OpenAI quality, costs and account access",
            "Real Jira Cloud tenant sync",
            "Real GitHub repository sync",
        ],
        metrics={
            "replay_structure": [valid, len(replay)],
            "citation_existence": [sum(x in universe for x in refs), len(refs)],
            "known_finding_hits": [found, len(known)],
            "linked_requirements": [m["covered"], m["requirements"]],
            "impact_precision": len(predicted & truth) / max(1, len(predicted)),
            "impact_recall": len(predicted & truth) / len(truth),
            "unsupported_factual_claim_rate": None,
            "approval_policy_cases": [sum(r["outcome"] == "passed" for r in results[-6:]), 6],
        },
        limits="Gold sets cover three BookFlow requirements. Citation existence is not semantic entailment. Authored replay and provider doubles do not measure live language-model quality.",
        cases=results,
    )


if __name__ == "__main__":
    report = run()
    Path("evaluations/observed.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf8"
    )
    print({k: v for k, v in report.items() if k != "cases"})
    print([r for r in report["cases"] if r["outcome"] == "failed"])
    raise SystemExit(bool(report["failed"]))
