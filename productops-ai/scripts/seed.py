"""Rebuild the two fixed BookFlow snapshots. Run with PYTHONPATH=src."""

from datetime import date
from pathlib import Path

from productops.domain.schema import Issue, Project, Pull

out = Path("data/demo")


def numbered(prefix, items):
    return {f"{prefix}-{j:03}": x for j, x in enumerate(items, 1)}


reqs = numbered(
    "REQ",
    [
        "Register by email, verify ownership, sign in and recover access.",
        "Customers manage only their own profiles. Owners administer their business.",
        "Owners publish services with duration, price and working hours.",
        "Return only free slots in the business time zone and hold a slot atomically.",
        "Confirm one booking per free slot and reject simultaneous duplicates.",
        "Allow customers to cancel any time before the appointment starts. Release the slot.",
        "Move an appointment to a free slot without losing the original on failure.",
        "Send one confirmation, cancellation or reschedule email per event.",
        "Show daily appointments and booking status in an owner dashboard.",
        "Export weekly counts by service as CSV for the signed-in business.",
        "Enforce tenant isolation and expire idle sessions after 30 minutes.",
        "Return availability in under 400 ms at p95 with 50 simultaneous clients.",
        "Offer a waitlist when all slots for a selected date are full.",
        "Purge personal data from exported reports after 30 days.",
    ],
)
epics = numbered(
    "EPIC",
    [
        "Identity & access",
        "Service catalog",
        "Booking engine",
        "Appointment changes",
        "Customer messaging",
        "Business insights",
    ],
)
p = Project(
    name="BookFlow",
    asof="2026-12-09",
    sprint="Sprint 3",
    start="2026-12-01",
    end="2026-12-14",
    goal="Let customers cancel or reschedule a booking without losing their slot.",
    goals={"GOAL-01": "Make self-service booking reliable", "GOAL-02": "Reduce manual work for owners"},
    reqs=reqs,
    epics=epics,
    issues={},
    prs={},
    releases={"Pilot": "2026-12-16", "Insights": "2027-01-18"},
    provenance={
        "Jira": "BookFlow fixture · BOOK",
        "GitHub": "bookflow/api · fixture",
        "Requirements": "BookFlow baseline v1",
    },
)


def dt(n):
    return date(2026, 12, n) if n else None


def add(
    n,
    r,
    e,
    title,
    component,
    s,
    points,
    status,
    ac,
    priority="Medium",
    deps=(),
    done=0,
    due=0,
    kind="Story",
    added=1,
    reason="",
    value=3,
):
    who = "business owner" if r in (3, 9, 10) else "customer"
    p.issues[f"BOOK-{n}"] = Issue(
        title=title,
        body=f"As a {who}, I want to {title[0].lower() + title[1:]} so that I can manage appointments independently."
        if kind == "Story"
        else reqs[f"REQ-{r:03}"],
        ac=[ac] if ac else [],
        kind=kind,
        epic=f"EPIC-{e:03}",
        req=f"REQ-{r:03}",
        component=component,
        sprint=f"Sprint {s}" if s else "Backlog",
        points=points,
        status=status,
        priority=priority,
        deps=[f"BOOK-{d}" for d in deps],
        done=dt(done) if s == 3 else date(2026, 11, 13 if s == 1 else 27) if s else None,
        added=dt(added) if s == 3 else None,
        due=dt(due),
        blocked=dt(9 if n == 104 else 5) if reason else None,
        reason=reason,
        release="Pilot" if s else "Insights",
        owner=["Mia", "Theo", "Sam", "Lena"][n % 4],
        value=value,
    )


D = "Done"
W = "In progress"
T = "To do"
B = "Blocked"
add(
    81,
    1,
    1,
    "Verify new accounts",
    "Identity",
    1,
    5,
    D,
    "Unverified accounts cannot open the booking form.",
)
add(
    82,
    2,
    1,
    "Create business and customer profiles",
    "Identity",
    1,
    3,
    D,
    "An owner can create a business with a unique slug.",
)
add(
    83,
    3,
    2,
    "Publish a service",
    "Catalog",
    1,
    5,
    D,
    "A service without a positive duration is rejected.",
)
add(
    84,
    11,
    1,
    "Enforce tenant boundaries",
    "Identity",
    1,
    5,
    D,
    "Cross-tenant profile requests return 403.",
    kind="Task",
)
add(
    91,
    4,
    3,
    "Calculate free slots",
    "Availability",
    2,
    8,
    D,
    "Reserved slots are excluded from availability.",
    deps=[83],
)
add(
    92,
    5,
    3,
    "Confirm an appointment",
    "Booking API",
    2,
    5,
    D,
    "A successful request returns a unique booking ID.",
    deps=[91],
)
add(
    93,
    8,
    5,
    "Send confirmation emails",
    "Mailer",
    2,
    3,
    D,
    "Retrying a confirmation sends only one email.",
    deps=[92],
)
add(
    94,
    5,
    3,
    "Prevent duplicate reservations",
    "Booking API",
    2,
    5,
    D,
    "Two simultaneous writes yield one booking.",
    kind="Bug",
)
add(
    101,
    6,
    4,
    "Cancel an appointment",
    "Booking API",
    3,
    5,
    D,
    "Customers may cancel any time before the start.",
    "High",
    [92],
    3,
    value=5,
)
add(
    102,
    6,
    4,
    "Return cancelled slots to availability",
    "Availability",
    3,
    3,
    D,
    "A cancelled slot appears in the next availability response.",
    "High",
    [101],
    6,
)
add(
    103,
    7,
    4,
    "Fix stale reservation locks",
    "Slot lock",
    3,
    3,
    B,
    "Expired holds are released before another move.",
    "Critical",
    [91],
    due=8,
    kind="Bug",
    reason="The staging lock service still returns expired holds.",
    value=5,
)
add(
    104,
    7,
    4,
    "Reschedule without losing the original slot",
    "Booking API",
    3,
    5,
    B,
    "Failed moves preserve the old reservation.",
    "High",
    [103],
    due=11,
    reason="Atomic moves rely on the lock fix in BOOK-103.",
    value=5,
)
add(
    105,
    8,
    5,
    "Notify customers after cancellation",
    "Mailer",
    3,
    3,
    W,
    "A single cancellation email follows a successful change.",
    "High",
    [101],
    due=11,
)
add(
    106,
    9,
    6,
    "Show booking status on the dashboard",
    "Owner portal",
    3,
    3,
    D,
    "A cancelled booking shows a Cancelled label.",
    "Medium",
    [101],
    9,
)
add(107, 8, 5, "Improve appointment reminders", "Mailer", 3, 3, T, "", "Medium", [93], due=14)
add(
    108,
    12,
    3,
    "Measure availability latency",
    "Availability",
    3,
    2,
    W,
    "Record p95 under 50 concurrent clients.",
    "Medium",
    kind="Task",
)
add(
    109,
    7,
    4,
    "Confirm rescheduled appointments",
    "Customer UI",
    3,
    3,
    T,
    "Successful moves show the new time and date.",
    "High",
    [104],
    due=14,
)
add(
    110,
    11,
    1,
    "Expire idle sessions",
    "Identity",
    3,
    2,
    D,
    "A session is invalid after 30 idle minutes.",
    done=4,
    kind="Task",
)
add(
    111,
    4,
    3,
    "Correct daylight saving offsets",
    "Availability",
    3,
    2,
    W,
    "Repeated clock times display their UTC offsets.",
    "High",
    kind="Bug",
    added=7,
    due=10,
)
add(
    112,
    10,
    6,
    "Export weekly service counts",
    "Reports",
    0,
    5,
    T,
    "The CSV contains one row per service.",
    "Medium",
    [106],
)
add(113, 8, 5, "Improve appointment reminders for customers", "Mailer", 0, 0, T, "", "Low")
add(
    114,
    9,
    6,
    "Show cancellation and reschedule history",
    "Owner portal",
    0,
    13,
    T,
    "Owners can browse past changes.",
    "Low",
)
add(
    115,
    8,
    5,
    "Email a receipt after a move",
    "Mailer",
    0,
    3,
    T,
    "One receipt references the new slot.",
    "Medium",
    [104],
)
p.issues["BOOK-114"].body += " Requires BOOK-104."
p.issues["BOOK-107"].body = "Make reminders better and faster."


def pr(n, issue, title, opened, merged=None, ci="Passed", review="Pending"):
    p.prs["PR-" + str(n)] = Pull(
        title=title,
        issues=["BOOK-" + str(issue)] if issue else [],
        opened=dt(opened),
        merged=dt(merged),
        state="merged" if merged else "open",
        ci=ci,
        review="Approved" if merged else review,
        branch="work/" + str(n),
        sha=f"abc{n}ef",
    )


pr(31, 101, "Cancel booking endpoint", 1, 3)
pr(32, 102, "Invalidate slot cache", 4, 6)
pr(33, 105, "Cancellation email handler", 3, ci="Failed", review="Changes requested")
pr(34, 106, "Render customer booking states", 8)
pr(35, None, "Refactor slot serialization", 9)
pr(36, 111, "Resolve offset during clock change", 8)
pr(37, 110, "Enforce idle timeout", 2, 4)
p.commits = {
    "d4c0991": "BOOK-111 handle offset on slot lookup",
    "7237caf": "BOOK-105 deduplicate email events",
    "a847a63": "BOOK-103 reproduce stale locks",
}
p.repo_data["goal_links"] = {
    k: "GOAL-02" if k in ["REQ-002", "REQ-003", "REQ-009", "REQ-010", "REQ-014"] else "GOAL-01"
    for k in p.reqs
}


def save(name, x):
    (out / name).write_text(
        Project.model_validate(x.model_dump()).model_dump_json(indent=2), encoding="utf8"
    )


save("today.json", p)
p.asof = dt(8)
p.issues["BOOK-106"].status = W
p.issues["BOOK-106"].done = None
p.issues["BOOK-104"].status = W
p.issues["BOOK-104"].blocked = None
p.issues["BOOK-104"].reason = ""
p.issues["BOOK-111"].status = B
p.issues["BOOK-111"].reason = "Waiting for time zone sample"
p.issues["BOOK-111"].blocked = dt(8)
p.prs.pop("PR-35")
p.commits.pop("d4c0991")
save("yesterday.json", p)
