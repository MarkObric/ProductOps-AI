import re

import networkx as nx

from productops.graph.engine import dependency, trace


def words(s):
    return set(re.findall(r"[a-z0-9]{3,}", s.lower())) - set(
        "the and for with from that should must have this when are can any customers customer".split()
    )


def quality(p, k):
    i = p.issues[k]
    flags = []
    missing = sorted((set(re.findall(r"\b[A-Z]+-\d+\b", i.body)) & p.issues.keys()) - set(i.deps) - {k})
    duplicates = []
    a = words(i.title)
    for other, x in p.issues.items():
        b = words(x.title)
        if other != k and len(a & b) >= 2 and len(a & b) / len(a | b) >= 0.70:
            duplicates.append(other)
    ambiguous = bool(
        re.search(
            r"\b(faster|better|improve|quickly|easy|etc|soon|appropriate|user-friendly)\b",
            i.body + " " + i.title,
            re.I,
        )
    )
    waiting = [v for v in i.deps if p.issues[v].status != "Done"]
    if not i.ac:
        flags.append("Missing acceptance criteria")
    if ambiguous:
        flags.append("Ambiguous outcome")
    if not i.points:
        flags.append("Missing estimate")
    if not i.body:
        flags.append("Missing description")
    if i.points > 8:
        flags.append("Split by user outcome before planning")
    if missing:
        flags.append("Undeclared dependency · " + ", ".join(missing))
    if duplicates:
        flags.append("Possible duplicate · " + ", ".join(duplicates))
    if waiting:
        flags.append("Unresolved prerequisite · " + ", ".join(waiting))
    if i.status == "Blocked":
        flags.append("Active blocker")
    invest = {
        "Independent": not waiting and not missing,
        "Negotiable": bool(i.body) and "must use" not in i.body.lower(),
        "Valuable": "so that" in i.body.lower(),
        "Estimable": bool(i.points) and not ambiguous,
        "Small": 0 < i.points <= 8,
        "Testable": bool(i.ac) and not ambiguous,
    }
    return dict(
        ready=not flags,
        flags=flags,
        invest=invest,
        duplicates=duplicates,
        missing=missing,
        waiting=waiting,
    )


def ranked(p):
    g = dependency(p)
    rows = []
    for k, i in p.issues.items():
        if i.status == "Done":
            continue
        risk = {"Critical": 4, "High": 3, "Medium": 2, "Low": 1}[i.priority]
        exposure = sum(p.issues[a].status != "Done" for a in nx.ancestors(g, k) - {k})
        late = bool(i.due and i.due < p.asof)
        score = i.value * 2 + risk + exposure * 2 + 3 * int(late)
        rows.append(
            {
                "ID": k,
                "Work item": i.title,
                "Value": i.value,
                "Priority weight": risk,
                "Downstream": exposure,
                "Overdue": late,
                "Score": score,
                "Ready": quality(p, k)["ready"],
            }
        )
    return sorted(rows, key=lambda x: -x["Score"])


def findings(p):
    items = []

    def flag(code, severity, title, refs, why, impact, action):
        items.append(
            dict(
                code=code,
                severity=severity,
                title=title,
                refs=refs,
                why=why,
                impact=impact,
                action=action,
            )
        )

    for k, r in p.prs.items():
        if r.state != "open":
            continue
        links = [a for a in r.issues if a in p.issues]
        if not links:
            flag(
                "orphan",
                "Medium",
                "Pull request lacks a tracked issue",
                [k],
                "No matching project ID in the change.",
                "Scope may be unplanned.",
                "Confirm scope and link a ticket.",
            )
        for a in links:
            if p.issues[a].status == "Done":
                flag(
                    "done_open",
                    "High",
                    "Completed issue has an open PR",
                    [a, k],
                    "The linked change is still open.",
                    "Completion may be overstated.",
                    "Confirm release scope before closing the review.",
                )
        if (p.asof - r.opened).days >= 4:
            flag(
                "aging",
                "Medium",
                "Review open for at least four days",
                [k] + links,
                "Review age exceeded the team threshold.",
                "The merge may miss the release.",
                "Check requested changes and arrange review.",
            )
        if r.ci.lower() in ("failure", "failed", "timed_out", "cancelled"):
            flag(
                "ci",
                "High",
                "CI needs attention",
                [k] + links,
                "A linked check did not pass.",
                "Release verification is incomplete.",
                "Inspect the failed check and rerun after correction.",
            )
    for k, i in p.issues.items():
        if i.status == "Done":
            continue
        if i.status == "Blocked":
            down = trace(p, k)["downstream"]
            flag(
                "blocked",
                "High" if down else "Medium",
                i.title + " is blocked",
                [k] + down,
                i.reason or "No reason supplied.",
                "Dependent scope is exposed." if down else "This item may slip.",
                "Confirm the unblock condition and an owner.",
            )
        if i.priority in ("High", "Critical") and i.due and i.due < p.asof:
            flag(
                "overdue",
                "High",
                "Priority item is overdue",
                [k],
                f"Due {i.due}, still open.",
                "The next milestone is exposed.",
                "Agree on a recovery date.",
            )
        if i.sprint != p.sprint:
            continue
        if i.added and i.added > p.start:
            flag(
                "scope",
                "Medium",
                "Scope added after sprint start",
                [k],
                f"Added {i.added}.",
                "Capacity assumptions may have changed.",
                "Review the trade-off against the goal.",
            )
        if (
            i.status == "In progress"
            and not any(k in r.issues for r in p.prs.values())
            and not any(re.search(r"\b" + re.escape(k) + r"\b", m) for m in p.commits.values())
        ):
            flag(
                "quiet",
                "Info",
                "No linked development activity",
                [k],
                "No matching PR or commit in the imported window.",
                "Traceability may be incomplete.",
                "Check for design work, missing references or unpushed work.",
            )
        for d in i.deps:
            if p.issues[d].status != "Done":
                flag(
                    "waiting",
                    "Medium",
                    "Unresolved prerequisite",
                    [k, d],
                    "Dependency is still open.",
                    "Work may need to be resequenced.",
                    "Check dependency order before starting.",
                )
    blocked = [k for k, i in p.issues.items() if i.sprint == p.sprint and i.status == "Blocked"]
    if blocked:
        flag(
            "goal",
            "High",
            "Sprint goal at risk",
            blocked,
            "Active sprint work is blocked.",
            p.goal,
            "Review blockers before adding scope.",
        )
    return sorted(items, key=lambda f: ["High", "Medium", "Info"].index(f["severity"]))


def compare(a, b):
    out = []
    for attr in ("issues", "prs", "commits", "reqs", "epics", "releases"):
        x, y = getattr(a, attr), getattr(b, attr)
        for k in sorted(x.keys() | y.keys()):
            if k not in x:
                msg = "Added"
            elif k not in y:
                msg = "Removed"
            elif x[k] == y[k]:
                continue
            elif attr in ("issues", "prs"):
                changes = []
                for field, old in x[k].model_dump().items():
                    new = getattr(y[k], field)
                    if new != old:
                        changes.append(
                            f"{field} · {old} → {new}"
                            if field in ("status", "state", "review", "ci", "priority", "due")
                            else field + " updated"
                        )
                msg = ", ".join(changes)
            else:
                msg = "Updated"
            out.append({"Source": k, "Type": attr, "Change": msg})
    return out
