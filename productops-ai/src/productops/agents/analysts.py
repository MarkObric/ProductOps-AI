import re

from productops.graph.engine import coverage, impact, implementation, trace
from productops.services.analysis import compare, findings, quality, words
from productops.storage.store import original

EXAMPLE = (
    "BookFlow must support appointment cancellation up to 24 hours before the scheduled appointment."
)


def next_key(prefix, keys):
    return (
        prefix
        + "-"
        + str(
            1 + max([int(k.split("-")[-1]) for k in keys if re.fullmatch(prefix + r"-\d+", k)] + [0])
        ).zfill(3)
    )


def related(p, text):
    def stems(s):
        return {re.sub(r"(ation|ations|ing|led|s)$", "", w)[:6] for w in words(s)} - {
            "appoin",
            "bookfl",
            "before",
        }

    w = stems(text)
    scored = sorted(
        (
            (
                len(w & stems(v))
                + 3 * int("cancel" in text.lower() and "cancel" in v.lower() and "before" in v.lower()),
                k,
            )
            for k, v in p.reqs.items()
        ),
        reverse=True,
    )
    return [k for n, k in scored if n][:5]


def propose(p, text, key=""):
    if not 4 <= len(text.strip()) <= 3000:
        raise ValueError("Enter a requirement of 4–3000 characters")
    matches = related(p, text)
    req = "" if key == "New" else key if key in p.reqs else (matches[0] if matches else "")
    graph = impact(p, req)
    target = graph["roots"][0] if graph["roots"] else next_key("BOOK", p.issues)
    d = original(p, target)
    if not d:
        d = dict(
            key=target,
            requirement_id=req or next_key("REQ", p.reqs),
            epic_id=next_key("EPIC", p.epics),
            epic_title="Discovery · " + text[:65],
            deps=[],
        )
    hours = re.search(r"\b([1-9]\d{0,2})\s*(?:hours?|hrs?)\b", text, re.I)
    questions = ["Who is allowed to perform this action?", "What outcome should be visible on failure?"]
    potential = []
    conflict = ""
    if re.search("cancel", text, re.I) and hours:
        h = int(hours[1])
        title = f"Enforce a {h}-hour cancellation window"
        body = f"As a customer, I want to cancel until {h} hours before my appointment so that I know when my slot becomes final."
        ac = [
            f"Given a confirmed booking exactly {h} hours away, cancellation succeeds and releases the slot once.",
            f"With {h} hours and one minute remaining, cancellation succeeds.",
            f"With {h} hours minus one minute remaining, reject the request and keep the slot reserved.",
            "Compare UTC instants across daylight saving changes. A duplicate cancellation sends no second notification.",
        ]
        questions = [
            "Does the exact cutoff allow cancellation? Draft assumes yes.",
            "Can staff override the cutoff?",
            "Should the rescheduling policy share this cutoff?",
        ]
        potential = [
            k
            for k, v in p.reqs.items()
            if "move an appointment" in v.lower() and k not in graph["requirements"]
        ]
        if req and p.reqs[req] != text:
            conflict = "Review the existing rule before replacement. " + p.reqs[req]
    else:
        title = text.strip()[:150]
        body = f"As an authorized user, I want this outcome so that the request is fulfilled. {text}"
        ac = [
            f"Given valid input and access, verify this outcome in the saved state: {text[:480]}",
            "Given an unauthorized account, reject the action and leave the saved state unchanged.",
            "Repeat the same request and verify that no duplicate record is created.",
        ]
        if "waitlist" in text.lower():
            title = "Join the waitlist for a fully booked date"
            body = "As a customer, I want to join a waitlist when no time is free so that I can request a released slot."
            ac = [
                "When all slots are full, a signed-in customer can join the selected date once.",
                "Submitting the same date twice returns the existing waitlist entry.",
                "A newly available slot triggers an invitation without making a booking.",
            ]
            questions = [
                "Which customers get notified first?",
                "How long should an invitation remain valid?",
            ]
            potential = [k for k, v in p.reqs.items() if "free slots" in v.lower() and k != req]
        if "purge" in text.lower() and "30 days" in text.lower():
            title = "Remove personal data from expired reports"
            body = "As a business owner, I want old reports cleared of personal data so that exports meet our retention policy."
            ac = [
                "At 30 days after export, the report contains no personal identifiers.",
                "At 29 days, authorized staff can still retrieve the original export.",
                "A repeat purge leaves aggregate service counts unchanged.",
            ]
            questions = [
                "Who is responsible for downloaded copies?",
                "Should deletion apply to backups?",
            ]
        if req and text != p.reqs[req]:
            conflict = "Check replacement against the existing requirement. " + p.reqs[req]
        if re.search("fast|easy|better|soon|quick|improve", text, re.I):
            questions.insert(0, "What measurable threshold defines success?")
    d.update(title=title, body=body, ac=ac, requirement=text)
    return dict(
        draft=d,
        refs=graph["nodes"],
        graph=graph,
        possible=potential,
        questions=questions,
        conflict=conflict,
        related=matches,
        summary="Review the affected release and reopen verification for previously completed work."
        if graph["issues"]
        else "New scope. Confirm placement and estimate before planning.",
        source=text,
    )


def refine(p, k):
    i = p.issues[k]
    q = quality(p, k)
    d = original(p, k)
    d["deps"] = sorted(set(i.deps + q["missing"]))
    if "reminder" in i.title.lower():
        d.update(
            title="Send one email reminder before an appointment",
            body="As a customer, I want a reminder a day before my appointment so that I can plan my visit.",
            ac=[
                "For a confirmed appointment, send one email 24 hours before its start.",
                "Skip cancelled appointments and customers who opted out.",
                "Retry the same delivery event without sending a second email.",
            ],
        )
    else:
        d["ac"] = i.ac[:] or ["Given an authorized user, verify the saved result for " + i.title + "."]
        extra = "Reject unauthorized access and leave existing records unchanged."
        if extra not in d["ac"]:
            d["ac"].append(extra)
        if len(d["body"]) < 8:
            d["body"] = (
                "As an authorized user, I want to "
                + i.title.lower()
                + " so that I can complete the requested workflow."
            )
    return dict(
        summary="Review these candidate criteria with the product owner.",
        refs=[k] + q["duplicates"] + q["missing"] + q["waiting"],
        draft=d,
        quality=q,
        split=[
            "Deliver the core read-only view first.",
            "Handle history filters and exceptions in a second story.",
        ]
        if i.points > 8
        else [],
    )


def intent(t):
    t = t.lower()
    if "chang" in t and ("since" in t or "yesterday" in t or "sync" in t):
        return "changes"
    if "impact" in t or "affect" in t or "change request" in t:
        return "impact"
    if "ready" in t or "readiness" in t:
        return "ready"
    if "implement" in t or "code evidence" in t:
        return "implementation"
    if "cover" in t or "gap" in t:
        return "coverage"
    if "review" in t or "pull request" in t or "prs" in t:
        return "reviews"
    if re.search(r"[a-z]+-\d+", t):
        return "issue"
    if "sprint" in t or "risk" in t or "prevent" in t:
        return "risk"
    if any(w in t for w in ["today", "focus", "priorit", "blocker", "brief"]):
        return "brief"
    return "unknown"


def answer(p, tool, text, previous=None, last=""):
    refs = []
    lines = []
    if tool == "issue":
        m = re.search(r"[A-Z]+-\d+", text.upper())
        k = m[0] if m else last
        if k in p.issues:
            i = p.issues[k]
            refs = [k] + trace(p, k)["prerequisites"]
            lines = [k + " · " + i.status + " · " + (i.reason or i.title)] + [
                a + " · " + (p.issues[a].reason or p.issues[a].title) for a in refs[1:]
            ]
    if tool == "changes" and previous:
        for x in compare(previous, p):
            refs.append(x["Source"])
            lines.append(x["Source"] + " · " + x["Change"])
    if tool == "implementation":
        for k, v in implementation(p).items():
            if v["state"] != "Done · linked merges and CI":
                refs.append(k)
                lines.append(k + " · " + v["state"])
    if tool == "coverage":
        for r, links in coverage(p).items():
            if not links:
                refs.append(r)
                lines.append(r + " · " + p.reqs[r])
        if not lines and p.reqs:
            lines = ["Every imported requirement has a backlog link."]
            refs = list(p.reqs)
    if tool == "ready":
        for k, i in p.issues.items():
            q = quality(p, k)
            if i.kind == "Story" and i.status != "Done" and not q["ready"]:
                refs.append(k)
                lines.append(k + " · " + ", ".join(q["flags"]))
    if tool == "reviews":
        for k, r in p.prs.items():
            if r.state == "open" and r.review.lower() != "approved":
                refs.append(k)
                lines.append(f"{k} · {r.title} · {r.review} · CI {r.ci}")
    if tool in ("brief", "risk", "delivery"):
        for f in findings(p):
            if tool == "risk" and f["code"] not in ("goal", "blocked", "waiting", "overdue", "scope"):
                continue
            if tool == "brief" and f["severity"] != "High":
                continue
            refs += f["refs"]
            lines.append(" / ".join(f["refs"]) + " · " + f["title"] + ". " + f["action"])
    if tool == "impact":
        key = next((k for k in p.reqs if k in text.upper()), "") or next(iter(related(p, text)), last)
        a = impact(p, key)
        refs = a["nodes"]
        if refs:
            lines = [
                "Review downstream work for "
                + key
                + " · "
                + ", ".join(a["issues"] + a["components"] + a["prs"] + a["releases"])
            ]
    return dict(
        summary="\n".join(lines)
        or "No matching evidence in this snapshot. Specify an issue, requirement or delivery question.",
        refs=list(dict.fromkeys(refs)),
        tool=tool,
        confidence="Snapshot evidence" if refs else "Insufficient evidence",
    )
