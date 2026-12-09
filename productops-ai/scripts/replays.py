"""Hand-authored illustrative advice, never a claim of API execution."""

import json

from productops.agents.analysts import EXAMPLE, answer, propose, refine
from productops.integrations.local import Fixture
from productops.models.provider import fingerprint
from productops.services.analysis import compare
from productops.workflows.coordinator import scoped

p = Fixture().fetch()
old = Fixture("yesterday").fetch()
bank = {}


def add(task, text, b, advice, cite):
    d = b.get("draft", {})
    bank[fingerprint(task, text, scoped(b, p))] = dict(
        recommendation=advice,
        citations=cite,
        questions=b.get("questions", []),
        title=d.get("title", ""),
        story=d.get("body", ""),
        criteria=d.get("ac", []),
        potential_ids=b.get("possible", []),
    )


b = answer(p, "brief", "")
b["refs"] = list(dict.fromkeys(b["refs"] + [c["Source"] for c in compare(old, p)]))
add(
    "brief",
    "",
    b,
    "Resolve the expired lock before taking on more rescheduling work. Verify the open dashboard review before counting it toward release readiness.",
    ["BOOK-103", "PR-34"],
)
add(
    "backlog",
    "",
    refine(p, "BOOK-107"),
    "Agree on timing and consent before estimating. Compare the existing reminder request before splitting the story.",
    ["BOOK-107", "BOOK-113"],
)
for t in ["impact", "requirement"]:
    add(
        t,
        EXAMPLE,
        propose(p, EXAMPLE),
        "Confirm the inclusive cutoff and staff exceptions before replacing the current cancellation rule.",
        ["REQ-006", "BOOK-101"],
    )
add(
    "issue",
    "Why is BOOK-104 blocked?",
    answer(p, "issue", "Why is BOOK-104 blocked?"),
    "Reproduce the expired hold first. Confirm that a failed move preserves the original booking.",
    ["BOOK-103", "BOOK-104"],
)
open("data/demo/replay.json", "w").write(json.dumps(bank, indent=2))
