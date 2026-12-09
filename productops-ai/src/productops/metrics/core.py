from collections import Counter
from datetime import timedelta

from productops.graph.engine import coverage
from productops.services.analysis import quality


def metrics(p):
    scope = {k: i for k, i in p.issues.items() if i.sprint == p.sprint}
    done = [i for i in scope.values() if i.status == "Done"]
    open_work = [k for k, i in p.issues.items() if i.status != "Done"]
    cov = coverage(p)
    return dict(
        total=len(scope),
        done=len(done),
        points=sum(i.points for i in scope.values()),
        earned=sum(i.points for i in done),
        blocked=sum(i.status == "Blocked" for i in scope.values()),
        overdue=sum(bool(i.due and i.due < p.asof and i.status != "Done") for i in scope.values()),
        prs=sum(r.state == "open" for r in p.prs.values()),
        covered=sum(bool(w) for w in cov.values()),
        requirements=len(cov),
        ready=sum(quality(p, k)["ready"] for k in open_work),
        open=len(open_work),
        statuses=dict(Counter(i.status for i in scope.values())),
        priorities=dict(Counter(i.priority for i in scope.values())),
        velocity={
            s: sum(i.points for i in p.issues.values() if i.sprint == s and i.status == "Done")
            for s in sorted({i.sprint for i in p.issues.values()} - {"Backlog", p.sprint})
        },
        releases={
            r: (
                sum(i.release == r and i.status == "Done" for i in p.issues.values()),
                sum(i.release == r for i in p.issues.values()),
            )
            for r in p.releases
        },
    )


def history(p, previous=None):
    items = [i for i in p.issues.values() if i.sprint == p.sprint]
    rows = []
    for day in range(min((min(p.asof, p.end) - p.start).days + 1, 180)):
        t = p.start + timedelta(days=day)
        active = [i for i in items if not i.added or i.added <= t]
        rows.append(
            {
                "Date": t,
                "Remaining": sum(i.points for i in active if not i.done or i.done > t),
                "Scope": sum(i.points for i in active),
                "Opened": sum(r.opened == t for r in p.prs.values()),
                "Merged": sum(r.merged == t for r in p.prs.values()),
            }
        )
    return rows
