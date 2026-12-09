import json
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import networkx as nx

from productops.domain.schema import Draft, Issue, Project
from productops.graph.engine import dependency
from productops.integrations.local import Fixture


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def pack(x):
    return json.dumps(x, ensure_ascii=False, default=str)


def original(p, k):
    if k not in p.issues:
        return {}
    i = p.issues[k]
    return dict(
        key=k,
        title=i.title,
        body=i.body,
        ac=i.ac,
        deps=i.deps,
        requirement_id=i.req,
        requirement=p.reqs.get(i.req, ""),
        epic_id=i.epic,
        epic_title=p.epics.get(i.epic, ""),
    )


def validate_change(p, d):
    d = Draft.model_validate(d)
    if d.key not in p.issues and not re.fullmatch("BOOK-[0-9]+", d.key):
        raise ValueError("Unknown target")
    if set(d.deps) - p.issues.keys() or d.key in d.deps:
        raise ValueError("Unknown or self dependency")
    if (
        d.requirement_id
        and d.requirement_id not in p.reqs
        and (not re.fullmatch("REQ-[0-9]+", d.requirement_id) or not d.requirement)
    ):
        raise ValueError("Unknown requirement")
    if (
        d.epic_id
        and d.epic_id not in p.epics
        and (not d.epic_title or not re.fullmatch("EPIC-[0-9]+", d.epic_id))
    ):
        raise ValueError("Unknown epic")
    if d.requirement_id and not d.requirement:
        raise ValueError("A linked requirement cannot be empty")
    if d.epic_id and not d.epic_title:
        raise ValueError("A linked epic cannot be empty")
    if len(d.requirement) > 6000 or len(d.epic_title) > 500:
        raise ValueError("Shorten the requirement or epic title")
    g = dependency(p)
    if d.key in g:
        g.remove_edges_from(list(g.out_edges(d.key)))
    if any(d.key in g and nx.has_path(g, a, d.key) for a in d.deps):
        raise ValueError("Dependency cycle")
    return d


class Store:
    def __init__(self, path=".runtime/demo.sqlite", demo=True):
        self.path = Path(path)
        self.demo = demo
        self.path.parent.mkdir(exist_ok=True, parents=True)
        with self.db() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS snapshots(id INTEGER PRIMARY KEY AUTOINCREMENT,stamp TEXT,label TEXT,data TEXT);
            CREATE TABLE IF NOT EXISTS queue(id INTEGER PRIMARY KEY AUTOINCREMENT,stamp TEXT,version INT,status TEXT,old TEXT,draft TEXT,evidence TEXT);
            CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,stamp TEXT,proposal INT,action TEXT,reason TEXT,old TEXT,submitted TEXT,final TEXT,result TEXT);
            CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY,stamp TEXT,details TEXT);
            """)
            c.execute("BEGIN IMMEDIATE")
            if demo and not c.execute("SELECT 1 FROM snapshots").fetchone():
                self.seed(c)

    @contextmanager
    def db(self):
        c = sqlite3.connect(self.path, timeout=8)
        c.row_factory = sqlite3.Row
        try:
            with c:
                yield c
        finally:
            c.close()

    def seed(self, c):
        for when in ("yesterday", "today"):
            p = Fixture(when).fetch()
            self.append(c, p, "Fixture · " + str(p.asof))

    def append(self, c, p, label):
        c.execute(
            "INSERT INTO snapshots(stamp,label,data) VALUES(?,?,?)",
            (now(), label, Project.model_validate(p.model_dump()).model_dump_json()),
        )

    def reset(self):
        if not self.demo:
            raise PermissionError()
        with self.db() as c:
            c.execute("BEGIN IMMEDIATE")
            for t in ("snapshots", "queue", "audit", "runs"):
                c.execute("DELETE FROM " + t)
            self.seed(c)

    def sync(self, source):
        if self.demo:
            raise PermissionError()
        p = source.fetch()
        with self.db() as c:
            self.append(c, p, "Connected sync")

    def rows(self, t):
        if t not in ("queue", "audit", "snapshots", "runs"):
            raise ValueError()
        with self.db() as c:
            return [
                dict(x)
                for x in c.execute(
                    "SELECT "
                    + ("id,stamp,label" if t == "snapshots" else "*")
                    + " FROM "
                    + t
                    + " ORDER BY id DESC"
                )
            ]

    def current(self, v=None, c=None):
        if c is None:
            with self.db() as conn:
                return self.current(v, conn)
        row = c.execute(
            "SELECT * FROM snapshots WHERE (? IS NULL OR id=?) ORDER BY id DESC LIMIT 1", (v, v)
        ).fetchone()
        if row is None:
            raise LookupError("No snapshot")
        return row["id"], Project.model_validate_json(row["data"])

    def log(self, detail):
        with self.db() as c:
            c.execute("INSERT INTO runs(stamp,details) VALUES(?,?)", (now(), pack(detail)))

    def submit(self, v, d, evidence):
        with self.db() as c:
            c.execute("BEGIN IMMEDIATE")
            latest, p = self.current(c=c)
            if v != latest:
                raise ValueError("Snapshot changed. Analyze again.")
            d = validate_change(p, d)
            return c.execute(
                "INSERT INTO queue(stamp,version,status,old,draft,evidence) VALUES(?,?,'Pending',?,?,?)",
                (now(), v, pack(original(p, d.key)), d.model_dump_json(), pack(evidence)),
            ).lastrowid

    def decide(self, qid, action, rationale, edit=None):
        if action not in ("Approve", "Reject") or not rationale.strip():
            raise ValueError("Record a rationale")
        with self.db() as c:
            c.execute("BEGIN IMMEDIATE")
            q = c.execute("SELECT * FROM queue WHERE id=? AND status='Pending'", (qid,)).fetchone()
            if not q:
                raise ValueError("Decision already recorded")
            v, p = self.current(c=c)
            d = Draft.model_validate_json(q["draft"])
            result = "No changes"
            if action == "Approve":
                if v != q["version"]:
                    raise ValueError("Snapshot changed. Reject and regenerate this draft.")
                if edit is not None:
                    e = Draft.model_validate(edit)
                    if (e.key, e.requirement_id, e.epic_id) != (d.key, d.requirement_id, d.epic_id):
                        raise ValueError("Cannot redirect a decision")
                    d = e
                validate_change(p, d)
                if self.demo:
                    if d.requirement_id:
                        if d.requirement_id in p.reqs and p.reqs[d.requirement_id] != d.requirement:
                            p.repo_data["recheck"] = sorted(
                                set(p.repo_data.get("recheck", []) + [d.requirement_id])
                            )
                        p.reqs[d.requirement_id] = d.requirement
                    if d.epic_id:
                        p.epics[d.epic_id] = d.epic_title
                    i = p.issues.get(d.key, Issue(title=d.title))
                    i.title = d.title
                    i.body = d.body
                    i.ac = d.ac
                    i.deps = d.deps
                    i.req = d.requirement_id
                    i.epic = d.epic_id
                    p.issues[d.key] = i
                    self.append(c, p, "Approved · " + d.key)
                    result = "Applied locally · " + d.key
                else:
                    result = "Recorded only · external writes disabled"
            c.execute(
                "UPDATE queue SET status=? WHERE id=?",
                (action + "d" if action == "Approve" else "Rejected", qid),
            )
            c.execute(
                "INSERT INTO audit(stamp,proposal,action,reason,old,submitted,final,result) VALUES(?,?,?,?,?,?,?,?)",
                (now(), qid, action, rationale, q["old"], q["draft"], d.model_dump_json(), result),
            )
            return result
