from concurrent.futures import ThreadPoolExecutor

import pytest

from productops.agents.analysts import EXAMPLE, propose, refine
from productops.domain.schema import Project
from productops.graph.engine import build, coverage, diagnostics, trace
from productops.integrations.local import Fixture, specifications
from productops.metrics.core import history, metrics
from productops.services.analysis import compare, findings, quality, ranked
from productops.storage.store import Store


def test_scope(p):
    m = metrics(p)
    assert (m["total"], m["done"], m["earned"], m["points"], m["overdue"], m["blocked"], m["prs"]) == (
        11,
        4,
        13,
        34,
        1,
        2,
        4,
    )
    assert m["velocity"] == {"Sprint 1": 18, "Sprint 2": 21}
    assert sum(m["statuses"].values()) == sum(m["priorities"].values()) == 11
    assert history(p)[0]["Scope"] == 32 and history(p)[-1]["Remaining"] == 21


def test_compare(p):
    rows = compare(Fixture("yesterday").fetch(), p)
    assert {x["Source"] for x in rows} == {"BOOK-104", "BOOK-106", "BOOK-111", "PR-35", "d4c0991"}
    assert any("Blocked → In progress" in r["Change"] for r in rows)


def test_coverage(p):
    assert {k for k, v in coverage(p).items() if not v} == {"REQ-013", "REQ-014"}


def test_graph(p):
    g = build(p)
    assert len(set(v["kind"] for _, v in g.nodes(data=True))) >= 10
    assert all(d["evidence"] for _, _, d in g.edges(data=True))
    assert g.has_edge("BOOK-103", "BOOK-104", "BLOCKS")
    assert "BOOK-109" in trace(p, "BOOK-103")["downstream"]
    assert "BOOK-103" in trace(p, "BOOK-109")["prerequisites"]
    assert not diagnostics(p)["cycle"]


def test_cycles(p):
    p.issues["BOOK-103"].deps = ["BOOK-104"]
    assert set(diagnostics(p)["cycle"]) == {"BOOK-103", "BOOK-104"}
    assert "BOOK-103" not in trace(p, "BOOK-103")["downstream"]


def test_broken_reference(p):
    p.issues["BOOK-104"].deps = ["BOOK-9999"]
    with pytest.raises(ValueError):
        Project.model_validate(p.model_dump())


def test_priority(p):
    assert ranked(p)[0]["ID"] == "BOOK-103"


def test_invest(p):
    q = quality(p, "BOOK-107")
    assert not q["ready"] and not q["invest"]["Testable"]
    assert q["duplicates"] == ["BOOK-113"]
    assert quality(p, "BOOK-114")["missing"] == ["BOOK-104"]
    assert refine(p, "BOOK-114")["split"]


@pytest.mark.parametrize(
    "code,ref",
    [
        ("done_open", "PR-34"),
        ("orphan", "PR-35"),
        ("quiet", "BOOK-108"),
        ("aging", "PR-33"),
        ("scope", "BOOK-111"),
        ("overdue", "BOOK-103"),
        ("waiting", "BOOK-104"),
        ("blocked", "BOOK-109"),
        ("ci", "PR-33"),
        ("goal", "BOOK-104"),
    ],
)
def test_delivery(p, code, ref):
    assert any(
        f["code"] == code and ref in f["refs"] and f["action"] and f["impact"] for f in findings(p)
    )


def test_no_false_commit_link(p):
    p.commits["abc"] = "BOOK-1080 minor typo"
    assert any(f["code"] == "quiet" and "BOOK-108" in f["refs"] for f in findings(p))


def test_intake():
    assert specifications("# Feature\n- Allow check-in\n- Send receipt", "f.md") == [
        "Allow check-in",
        "Send receipt",
    ]
    assert specifications('{"requirements":[{"text":"Send receipt"}]}', "f.json") == ["Send receipt"]
    with pytest.raises(ValueError):
        specifications('[""]', "t.json")


def test_approval(db):
    v, p = db.current()
    a = propose(p, EXAMPLE)
    q = db.submit(v, a["draft"], a["refs"])
    d = a["draft"]
    d["title"] = "Reviewed cancellation window"
    assert db.current()[1].issues["BOOK-101"].title != "Reviewed cancellation window"
    db.decide(q, "Approve", "Confirmed boundary", d)
    assert db.current()[1].issues["BOOK-101"].title == d["title"]
    assert db.current()[1].reqs["REQ-006"] == EXAMPLE
    assert db.rows("audit")[0]["submitted"] != db.rows("audit")[0]["final"]
    assert db.current(v)[1] == p
    with pytest.raises(ValueError):
        db.decide(q, "Approve", "Repeat")


def test_reject_reset(db):
    v, p = db.current()
    d = refine(p, "BOOK-107")["draft"]
    q = db.submit(v, d, [])
    with pytest.raises(ValueError):
        db.decide(q, "Reject", "")
    db.decide(q, "Reject", "Too broad")
    assert db.current() == (v, p)
    db.reset()
    assert db.current()[1] == p and not db.rows("audit") and len(db.rows("snapshots")) == 2


def test_stale_and_redirect(db):
    v, p = db.current()
    d = refine(p, "BOOK-107")["draft"]
    q = db.submit(v, d, [])
    q2 = db.submit(v, d, [])
    with pytest.raises(ValueError):
        db.decide(q, "Approve", "test", {**d, "key": "BOOK-103"})
    db.decide(q, "Approve", "test")
    with pytest.raises(ValueError):
        db.decide(q2, "Approve", "stale")
    assert len(db.rows("audit")) == 1


def test_concurrent(db):
    v, p = db.current()
    q = db.submit(v, refine(p, "BOOK-107")["draft"], [])

    def attempt(_):
        try:
            db.decide(q, "Approve", "yes")
            return True
        except ValueError:
            return False

    with ThreadPoolExecutor(2) as t:
        assert sum(t.map(attempt, range(2))) == 1


def test_new_scope(db):
    v, p = db.current()
    d = propose(p, "Offer a waitlist to signed-in users", "REQ-013")["draft"]
    db.decide(db.submit(v, d, []), "Approve", "Confirmed")
    assert coverage(db.current()[1])["REQ-013"] == [d["key"]]


def test_external_guard(tmp_path):
    db = Store(tmp_path / "connected.db", False)
    db.sync(Fixture())
    v, p = db.current()
    db.decide(db.submit(v, refine(p, "BOOK-107")["draft"], []), "Approve", "reviewed")
    assert db.current() == (v, p)
    with pytest.raises(PermissionError):
        db.reset()


def test_cycle_guard(db):
    v, p = db.current()
    d = refine(p, "BOOK-103")["draft"]
    d["deps"] = ["BOOK-104"]
    with pytest.raises(ValueError):
        db.submit(v, d, [])


def test_revalidation(db):
    from productops.graph.engine import implementation

    v, p = db.current()
    assert implementation(p)["REQ-006"]["state"] == "Done · linked merges and CI"
    a = propose(p, EXAMPLE)
    db.decide(db.submit(v, a["draft"], a["refs"]), "Approve", "Policy review")
    assert "retest" in implementation(db.current()[1])["REQ-006"]["state"]
    assert implementation(p)["REQ-009"]["state"] == "Partial completion"


def test_waitlist_gap(p):
    a = propose(p, p.reqs["REQ-013"], "REQ-013")
    assert "REQ-004" in a["possible"] and "waitlist" in a["draft"]["title"]
