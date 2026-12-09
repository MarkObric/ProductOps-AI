import json
import os
from html import escape as h
from pathlib import Path

import streamlit as st

from productops.agents.analysts import EXAMPLE, related
from productops.graph.engine import build, coverage, diagnostics, impact, implementation, trace
from productops.integrations.local import specifications
from productops.metrics.core import metrics
from productops.models.provider import Live
from productops.services.analysis import findings, quality, ranked
from productops.storage.store import Store, original
from productops.ui.look import BLUE, COLORS, CORAL, TEAL, bars, chip, graph_view, metric, style, trend
from productops.workflows.coordinator import Request, perform

PAGES = [
    "Overview",
    "Daily Briefing",
    "Backlog",
    "Sprint and Delivery",
    "Requirements",
    "Dependency Graph",
    "Change Impact",
    "AI Copilot",
    "Approvals",
    "Integrations and Settings",
]
ICONS = [
    "space_dashboard",
    "newspaper",
    "view_kanban",
    "sprint",
    "description",
    "hub",
    "difference",
    "auto_awesome",
    "fact_check",
    "settings",
]
S = st.session_state


def go(n):
    S.page = n


def jump(n):
    go(n)
    st.rerun()


def clean():
    for k in list(S):
        if k not in ("connected", "engine"):
            del S[k]


def sidebar(p, pending):
    with st.sidebar:
        st.html(
            """<div class="brand"><span class="mark">P</span><span>ProductOps <b>AI</b></span></div>"""
        )
        st.html(
            f'<div class="project">{h(p.name) if p else "Connect a project"}<small>{"Connected · Read only" if S.connected else "Demo workspace"} &nbsp; / &nbsp; {h(S.engine)}</small></div>'
        )
        for n, label in enumerate(PAGES):
            if n in (0, 4, 8):
                st.html(
                    '<div class="cap">'
                    + {0: "Workspace", 4: "Intelligence", 8: "Governance"}[n]
                    + "</div>"
                )
            st.button(
                label + (f"  ·  {pending}" if n == 8 and pending else ""),
                key=f"nav{n}",
                icon=f":material/{ICONS[n]}:",
                width="stretch",
                type="primary" if S.page == n else "tertiary",
                on_click=go,
                args=(n,),
                disabled=p is None and n != 9,
            )
        st.html('<div class="cap">External writes off</div>')


def run(task, text="", key="", prev=None):
    with st.spinner("Checking evidence and validating results…"):
        return perform(P, Request(task=task, text=text, key=key, mode=S.engine), prev, DB)


def provenance(a):
    t = a["stats"]
    st.caption(
        f"{t['mode']}  ·  {t['model']}  ·  {t['elapsed_ms']} ms  ·  {a['phase']}  ·  {t.get('note', '')}"
    )
    if a.get("advice"):
        st.text(a["advice"])
        st.caption("Sources · " + "   ".join(a["citations"]))


def overview():
    m = metrics(P)
    n = m["total"]
    pct = round(m["earned"] / m["points"] * 100) if m["points"] else 0
    fs = findings(P)
    st.html(
        f'<div class="goal"><div><div class="kicker">{h(P.sprint)} &nbsp; · &nbsp; {P.start:%d %b} – {P.end:%d %b}</div><strong>{h(P.goal)}</strong></div>'
        + (chip("Goal at risk", "high") if m["blocked"] else chip("No active blockers"))
        + "</div>"
    )
    cols = st.columns(4)
    for c, args in zip(
        cols,
        [
            (
                "Sprint progress",
                f"{pct}%" if m["points"] else "—",
                f"{m['earned']:g} of {m['points']:g} points complete",
                TEAL,
            ),
            ("Work items", str(n), f"{m['done']} done · {n - m['done']} open", "#192F4A"),
            ("Blocked work", str(m["blocked"]), f"{m['overdue']} overdue in sprint", CORAL),
            ("Open pull requests", str(m["prs"]), f"{pending_count()} pending approvals", BLUE),
        ],
    ):
        with c:
            metric(*args)
    a, b = st.columns([1.55, 1])
    with a, st.container(border=True):
        st.subheader("Sprint burndown")
        st.caption("Story points · reconstructed from scope and completion dates")
        trend(P)
    with b, st.container(border=True):
        st.subheader("Needs attention")
        if fs:
            st.html(
                "".join(
                    f'<div class="finding">{chip(f["severity"], f["severity"].lower())} <span class="muted"> &nbsp; {h(" · ".join(f["refs"][:2]))}</span><strong>{h(f["title"])}</strong></div>'
                    for f in fs[:3]
                )
            )
        else:
            st.caption("No delivery alerts in scope.")
        st.button(
            "Review delivery findings",
            icon=":material/arrow_forward:",
            on_click=go,
            args=(3,),
            width="stretch",
        )
    left, right = st.columns(2)
    with left, st.container(border=True):
        st.subheader("Backlog health")
        for label, a, b in [
            ("Open items ready", m["ready"], m["open"]),
            ("Requirements with work linked", m["covered"], m["requirements"]),
        ]:
            st.caption(f"{label}  ·  {a} / {b}")
            st.progress(a / max(b, 1))
    with right, st.container(border=True):
        st.subheader("Release milestones")
        for r, (a, b) in m["releases"].items():
            st.caption(f"{r}  ·  {P.releases[r]:%d %b %Y}  ·  {a} / {b} done")
            st.progress(a / max(b, 1))
        if not m["releases"]:
            st.caption("No dated releases imported.")
    st.subheader("Delivery trends")
    chart = st.segmented_control(
        "Chart",
        ["Velocity", "Status", "Priority", "Blockers", "Coverage", "PR activity", "Releases"],
        default="Velocity",
        required=True,
        label_visibility="collapsed",
    )
    with st.container(border=True):
        if chart == "PR activity":
            trend(P, True)
        elif chart == "Blockers":
            bars(
                {f"#{s['id']}": metrics(DB.current(s["id"])[1])["blocked"] for s in snaps[:12][::-1]},
                CORAL,
            )
            st.caption("Blocked work per saved snapshot")
        else:
            data = {
                "Velocity": m["velocity"],
                "Status": m["statuses"],
                "Priority": m["priorities"],
                "Coverage": {"Linked": m["covered"], "Missing": m["requirements"] - m["covered"]},
                "Releases": {r: round(a / max(b, 1) * 100) for r, (a, b) in m["releases"].items()},
            }[chart]
            st.caption(
                {
                    "Velocity": "Completed points by other imported sprint",
                    "Releases": "Percent of work items marked done",
                }.get(chart, "Item count")
            )
            if data:
                bars(data, COLORS)
            else:
                st.info("No data for this chart.")


def pending_count():
    return len([q for q in DB.rows("queue") if q["status"] == "Pending"])


def alerts(fs):
    if not fs:
        st.info("No matching findings.")
    for f in fs:
        with st.expander(f"{f['severity']}  ·  {f['title']}  /  {', '.join(f['refs'][:3])}"):
            st.text(f["why"])
            st.text("Impact · " + f["impact"])
            st.text("Next · " + f["action"])
            st.caption("Evidence · " + " / ".join(f["refs"]))


def briefing():
    ids = [s["id"] for s in snaps]
    labels = {s["id"]: f"#{s['id']}  ·  {s['label']}" for s in snaps}
    left, right = st.columns(2)
    earlier = left.selectbox("From snapshot", ids, index=min(1, len(ids) - 1), format_func=labels.get)
    later = right.selectbox("To snapshot", ids, format_func=labels.get)
    if earlier >= later and len(ids) > 1:
        st.warning("Choose a later end snapshot.")
        return
    old = DB.current(earlier)[1]
    new = DB.current(later)[1]
    if st.button("Refresh briefing", type="primary", icon=":material/refresh:") or S.get(
        "comparison"
    ) != (earlier, later, S.engine):
        S.brief = perform(new, Request(task="brief", mode=S.engine), old, DB)
        S.comparison = (earlier, later, S.engine)
    a = S.brief
    with st.container(border=True):
        st.subheader("Priorities for today")
        provenance(a)
        for line in a["summary"].splitlines():
            st.text(line)
    st.subheader("Since the selected snapshot")
    if a["changes"]:
        st.dataframe(a["changes"], hide_index=True, width="stretch")
        for row in a["changes"]:
            k = row["Source"]
            if k in new.prs:
                st.text(k + " · " + new.prs[k].title)
            if k in new.commits:
                st.text(k[:12] + " · " + new.commits[k][:180])
    else:
        st.info("No changes between these snapshots.")
    st.subheader("Deadlines & decisions")
    for k, i in new.issues.items():
        if i.status != "Done" and i.due and (i.due - new.asof).days <= 5:
            st.text(f"{i.due}  ·  {k}  ·  {i.title}")
    st.button(f"Open approval queue  ·  {pending_count()}", on_click=go, args=(8,))
    alerts(findings(new))


def diff(old, d):
    a, b = st.columns(2)
    for col, label, obj in [(a, "Current", old), (b, "Proposed", d)]:
        with col, st.container(border=True):
            st.subheader(label)
            if not obj:
                st.caption("New work item")
                continue
            for field in ("requirement", "epic_title", "title", "body", "ac", "deps"):
                if obj.get(field) or field == "ac":
                    st.caption(
                        ("●  " if d.get(field) != old.get(field) else "")
                        + {"ac": "Acceptance criteria", "deps": "Dependencies"}.get(
                            field, field.replace("_", " ").title()
                        )
                    )
                    val = obj.get(field)
                    if isinstance(val, list):
                        if not val:
                            st.caption("None recorded")
                        for v in val:
                            st.text("• " + v)
                    else:
                        st.text(val or "—")


def preview(a):
    d = a["draft"]
    provenance(a)
    st.text(a["summary"])
    if a.get("conflict"):
        st.warning(a["conflict"])
    if a.get("questions"):
        st.subheader("Questions for the owner")
        for line in a["questions"]:
            st.text("• " + line)
    if a.get("split"):
        st.text("Suggested split · " + " ".join(a["split"]))
    if "graph" in a:
        g = a["graph"]
        st.subheader("Confirmed graph links")
        st.caption("Relationships show exposure. Verify whether each item requires a code change.")
        if g["nodes"]:
            graph_view(P, g["nodes"], d["requirement_id"], "impact" + d["key"])
            st.text("Recheck releases · " + (", ".join(g["releases"]) or "No release linked"))
            st.text("Development evidence · " + (", ".join(g["prs"]) or "No PR linked"))
        else:
            st.info("No existing graph path. This is new scope.")
        st.text("Proposed links to validate · " + (", ".join(a.get("possible", [])) or "None"))
    if d["requirement_id"] in P.reqs and P.reqs[d["requirement_id"]] != d["requirement"]:
        st.caption(
            "Approval flags the policy for retesting. Prior issue status and PR history are retained."
        )
    st.subheader("Proposed change · " + d["key"])
    diff(original(P, d["key"]), d)
    if st.button("Send to approvals", type="primary", icon=":material/arrow_forward:"):
        qid = DB.submit(
            V,
            d,
            {
                "refs": a["refs"],
                "source": a.get("source", ""),
                "mode": a["stats"]["mode"],
                "possible": a.get("possible", []),
                "questions": a.get("questions", []),
            },
        )
        S.flash = f"Proposal #{qid} is ready for review."
        jump(8)


def backlog():
    tab = st.segmented_control(
        "Workspace",
        ["Board", "Story review", "Priorities"],
        default="Board",
        required=True,
        key="backlog_mode",
        label_visibility="collapsed",
    )
    if tab == "Priorities":
        st.caption(
            "Value × 2 + priority weight + 2 per open downstream item + 3 if overdue. Values are seeded in demo and default to 3 on import."
        )
        st.dataframe(ranked(P), hide_index=True, width="stretch")
        return
    if tab == "Story review":
        keys = list(P.issues)
        if not keys:
            st.info("No work items imported.")
            return
        k = st.selectbox(
            "Work item",
            keys,
            index=keys.index("BOOK-107") if "BOOK-107" in keys else 0,
            format_func=lambda k: k + "  ·  " + P.issues[k].title,
        )
        q = quality(P, k)
        with st.container(border=True):
            st.subheader("Definition of Ready")
            st.html(" ".join(chip(x, "medium") for x in q["flags"]) or chip("Ready"))
            st.caption("INVEST · heuristic checks for discussion")
            st.html(
                " ".join(
                    chip(("✓ " if v else "Review · ") + n, "" if v else "info")
                    for n, v in q["invest"].items()
                )
            )
            st.text(P.issues[k].body)
        if st.button("Generate improvement", type="primary"):
            S.review = (V, k, S.engine, run("backlog", key=k))
        if S.get("review", ())[:3] == (V, k, S.engine):
            preview(S.review[-1])
        return
    items = P.issues.copy()
    for col, field in zip(st.columns(5), ["sprint", "epic", "status", "priority", "kind"]):
        opts = ["All"] + sorted({getattr(i, field) for i in P.issues.values() if getattr(i, field)})
        value = col.selectbox(
            "Issue type" if field == "kind" else field.title(),
            opts,
            index=opts.index(P.sprint) if field == "sprint" and P.sprint in opts else 0,
        )
        if value != "All":
            items = {k: i for k, i in items.items() if getattr(i, field) == value}
    st.caption(f"{len(items)} work items  ·  Expand a card to inspect acceptance criteria and links.")
    for c, status, color in zip(
        st.columns(4), ["To do", "In progress", "Blocked", "Done"], ["info", "medium", "high", ""]
    ):
        batch = {k: i for k, i in items.items() if i.status == status}
        with c:
            st.html(chip(f"{status}  ·  {len(batch)}", color))
            for k, i in batch.items():
                with st.container(border=True):
                    st.caption(f"{k}  /  {i.kind}")
                    st.text(i.title)
                    st.html(
                        chip(i.priority, "high" if i.priority in ("High", "Critical") else "info")
                        + f' <span class="muted"> &nbsp; {i.points:g} pts</span>'
                    )
                    with st.expander("Details"):
                        st.text(i.body)
                        for criterion in i.ac:
                            st.text("• " + criterion)
                        if not i.ac:
                            st.caption("No acceptance criteria")
                        st.text("Links · " + ", ".join(filter(None, [i.epic, i.req] + i.deps)))
                        if i.reason:
                            st.text(i.reason)
                        if i.history:
                            st.text("\n".join(i.history[-5:]))


def delivery():
    fs = findings(P)
    st.subheader("Delivery checks")
    st.caption(
        "Scope includes open development activity and project blockers. Missing activity can reflect incomplete links or work outside the repository."
    )
    a, b = st.columns([3, 1])
    severity = a.segmented_control(
        "Severity",
        ["All", "High", "Medium", "Info"],
        default="All",
        required=True,
        label_visibility="collapsed",
    )
    if b.button("Analyze delivery"):
        S.delivery = (V, S.engine, run("delivery"))
    if S.get("delivery", ())[:2] == (V, S.engine):
        provenance(S.delivery[-1])
        st.text(S.delivery[-1]["summary"])
    alerts([f for f in fs if severity in ("All", f["severity"])])
    st.subheader("Pull requests")
    st.dataframe(
        [
            {
                "ID": k,
                "Title": r.title,
                "Linked work": ", ".join(r.issues),
                "State": r.state,
                "Review": r.review,
                "Checks": r.ci,
                "Opened": r.opened,
            }
            for k, r in P.prs.items()
        ],
        hide_index=True,
    )
    with st.expander("Commit references"):
        st.json(P.commits)


def intake(change=False):
    if not change:
        st.subheader("Traceability")
        cov = coverage(P)
        evidence = implementation(P)
        st.dataframe(
            [
                {
                    "ID": k,
                    "Requirement": v,
                    "Linked items": ", ".join(cov[k]) or "Gap",
                    "Implementation evidence": evidence[k]["state"],
                    "Merged PRs": ", ".join(evidence[k]["merged"]),
                }
                for k, v in P.reqs.items()
            ],
            hide_index=True,
            width="stretch",
        )
        st.caption(
            "A backlog link records scope. Merged PRs and passing checks provide implementation evidence. Product acceptance still requires verification."
        )
        if P.repo_data.get("recheck"):
            st.warning(
                "Changed policy requires fresh verification · " + ", ".join(P.repo_data["recheck"])
            )
        kind = st.selectbox(
            "Input type",
            ["New requirement", "Product specification", "Stakeholder request", "Uncovered requirement"],
        )
        if kind == "Uncovered requirement":
            gaps = [k for k, x in cov.items() if not x]
            if not gaps:
                st.info("No uncovered requirements.")
                return
            seed = st.selectbox("Select gap", gaps)
            text = P.reqs[seed]
            st.text(text)
        else:
            file = st.file_uploader(
                "Import text, Markdown or JSON", type=["txt", "md", "json"], max_upload_size=1
            )
            text = st.text_area(
                "Request",
                value="",
                placeholder="Describe the outcome or paste one requirement per line.",
                max_chars=24000,
            )
            if not file and not text:
                return
            lines = specifications(
                file.getvalue().decode("utf-8-sig") if file else text, file.name if file else "input.txt"
            )
            text = st.selectbox("Extracted requirement to review", lines) if len(lines) > 1 else lines[0]
            seed = ""
    else:
        st.caption("Check a proposed policy against current requirements, linked work and releases.")
        text = st.text_area("Proposed change", EXAMPLE, max_chars=3000, height=105)
        seed = ""
    matches = related(P, text)
    if matches:
        st.caption("Possible matches · " + "   /   ".join(matches))
    opts = ["New"] + list(P.reqs)
    chosen = st.selectbox(
        "Requirement to update",
        opts,
        index=opts.index(seed or (matches[0] if change and matches else "New")),
        format_func=lambda x: "Create a new requirement" if x == "New" else x + "  ·  " + P.reqs[x],
    )
    stamp = (V, text, chosen, change, S.engine)
    if st.button(
        "Analyze impact" if change else "Prepare proposal", type="primary", icon=":material/hub:"
    ):
        S.impact = (stamp, run("impact" if change else "requirement", text, chosen))
    if S.get("impact") and S.impact[0] == stamp:
        preview(S.impact[1])


def graph_page():
    g = build(P)
    if not g:
        st.info("No connected artifacts yet.")
        return
    opts = sorted(g)
    k = st.selectbox(
        "Inspect artifact",
        opts,
        index=opts.index("BOOK-103") if "BOOK-103" in opts else 0,
        format_func=lambda a: f"{a}  ·  {g.nodes[a]['label'][:80]}",
    )
    mode = st.segmented_control(
        "Neighborhood",
        ["Direct links", "Downstream impact", "Two hops"],
        default="Direct links",
        required=True,
    )
    import networkx as nx

    root = k.removeprefix("RISK-")
    ids = (
        impact(P, root)["nodes"]
        if mode == "Downstream impact" and (root in P.issues or root in P.reqs)
        else list(
            nx.single_source_shortest_path_length(
                g.to_undirected(), k, cutoff=2 if mode == "Two hops" else 1
            )
        )
    )
    if len(ids) > 60:
        st.info("Showing the first 60 nodes. Narrow the selection for details.")
    graph_view(P, [k] + ids[:60], k, "network" + k + mode)
    if root in P.issues:
        info = trace(P, root)
        for field in ["direct", "prerequisites", "downstream"]:
            st.text(field.capitalize() + " · " + (", ".join(info[field]) or "None"))
    d = diagnostics(P)
    if d["cycle"]:
        st.warning("Dependency cycle · " + " → ".join(d["cycle"]))
    else:
        st.caption(
            "Longest dependency chain by hops · "
            + " → ".join(d["longest"])
            + ". This is not a duration forecast."
        )


def copilot():
    st.caption("Ask about the selected snapshot. Answers are limited to imported project evidence.")
    prompts = [
        "What should I focus on today?",
        "Why is BOOK-104 blocked?",
        "Which requirements are not covered by the backlog?",
        "What could prevent us from completing the sprint?",
        "Which pull requests require review?",
        "What changed since the last synchronization?",
        "What would be affected by a change to REQ-006?",
        "Which stories are not ready for development?",
    ]
    sample = st.selectbox("Try a question", prompts)
    ask = st.button("Ask copilot", type="primary")
    if S.get("chat_v") != V:
        S.chat = []
        S.chat_v = V
        S.last = ""
    question = st.chat_input("Ask about issues, requirements or risks", max_chars=1200)
    if ask or question:
        q = question or sample
        prior = S.get("impact")
        context = S.last
        if (
            prior
            and prior[0][0] == V
            and any(x in q.lower() for x in ("this change", "this requirement", "that change"))
        ):
            context = prior[1]["draft"]["requirement_id"]
        a = run("copilot", q, context, DB.current(snaps[1]["id"])[1] if len(snaps) > 1 else None)
        S.chat.append((q, a))
        S.last = next((k for k in a["refs"] if k in P.issues or k in P.reqs), S.last)
    for q, a in S.chat[-8:]:
        with st.chat_message("user"):
            st.text(q)
        with st.chat_message("assistant"):
            provenance(a)
            st.text(a["summary"])
            st.caption(a["confidence"] + "  /  " + a["tool"] + "  ·  " + ", ".join(a["refs"]))


def approvals():
    queue = [q for q in DB.rows("queue") if q["status"] == "Pending"]
    if queue:
        q = st.selectbox(
            "Pending proposal",
            queue,
            format_func=lambda x: f"#{x['id']}  ·  " + json.loads(x["draft"])["title"],
        )
        draft = json.loads(q["draft"])
        qid = q["id"]
        evidence = json.loads(q["evidence"])
        st.caption(f"Snapshot #{q['version']}  ·  {q['stamp']}  ·  {evidence['mode']}")
        with st.expander("Supporting evidence"):
            st.json(evidence)
        stale = V != q["version"]
        if stale:
            st.warning(
                "The snapshot changed. Reject this proposal and regenerate it against the latest data."
            )
        with st.expander("Edit proposed changes"):
            for field in ["title", "body", "requirement", "epic_title", "ac", "deps"]:
                if field in ("epic_title", "requirement") and not draft[field]:
                    continue
                old = draft[field]
                val = st.text_area(
                    {
                        "ac": "Acceptance criteria, one per line",
                        "deps": "Dependencies, one ID per line",
                    }.get(field, field.title()),
                    "\n".join(old) if isinstance(old, list) else old,
                    key=f"{qid}_{field}",
                )
                draft[field] = (
                    [x.strip() for x in val.splitlines() if x.strip()] if isinstance(old, list) else val
                )
        diff(json.loads(q["old"]), draft)
        rationale = st.text_input(
            "Decision rationale",
            key=f"why{qid}",
            placeholder="Explain why you accept or reject this proposal.",
        )
        left, right = st.columns(2)
        approve = left.button(
            "Approve locally" if DB.demo else "Record approval only",
            type="primary",
            disabled=stale,
            width="stretch",
        )
        reject = right.button("Reject", width="stretch")
        if approve or reject:
            S.flash = DB.decide(qid, "Approve" if approve else "Reject", rationale, draft)
            st.rerun()
    else:
        st.info(
            "No proposals awaiting review. Create one in Story review, Requirements or Change Impact."
        )
    st.subheader("Decision history")
    for item in DB.rows("audit"):
        with st.expander(
            f"#{item['proposal']}  ·  {item['action']}  ·  {item['result']}  /  {item['stamp']}"
        ):
            st.text(item["reason"])
            st.json({k: json.loads(item[k]) for k in ["old", "submitted", "final"]})


def settings():
    st.subheader("Workspace")
    st.caption(
        "Credentials are read from the local environment. External changes are disabled in both modes."
    )
    if st.button("Switch to demo" if S.connected else "Switch to connected mode"):
        S.connected = not S.connected
        S.engine = "Deterministic"
        clean()
        jump(9)
    if S.connected:
        st.caption(
            "Read Jira Cloud and GitHub using the configured project and repository. Synchronization is manual."
        )
        if st.button("Sync Jira and GitHub", type="primary"):
            try:
                from productops.integrations.remote import Connected

                with st.spinner("Reading both sources…"):
                    DB.sync(Connected())
                S.flash = "New connected snapshot saved."
                st.rerun()
            except Exception as exc:
                st.error(
                    f"Sync failed ({type(exc).__name__}). Check credentials, configuration, permissions and source formats. Prior data preserved."
                )
    else:
        if st.checkbox("Clear demo decisions, proposals, runs and snapshots"):
            if st.button("Reset demo", type="primary"):
                DB.reset()
                clean()
                S.engine = "Replay"
                S.flash = "BookFlow reset to the original snapshots."
                jump(0)
    if P:
        st.json(P.provenance)
        with st.expander("Synchronization history"):
            st.dataframe(snaps, hide_index=True)
    st.subheader("Reasoning provider")
    st.caption(
        "Replay uses authored examples with a deterministic fallback. Live sends selected project text and evidence to OpenAI and may incur charges."
    )
    options = ["Deterministic", "Replay", "Live"]
    mode = st.radio("Execution mode", options, index=options.index(S.engine), horizontal=True)
    allow = mode != "Live" or st.checkbox("Allow paid model calls with scoped project evidence")
    if st.button("Apply provider", disabled=not allow):
        if mode == "Live" and not all(
            os.getenv(x) for x in ["OPENAI_API_KEY", "OPENAI_FAST_MODEL", "OPENAI_REASONING_MODEL"]
        ):
            st.error("Set API key and both model IDs in .env first.")
        else:
            S.engine = mode
            S.flash = "Provider set to " + mode
            st.rerun()
    if S.engine == "Live" and P:
        if st.button("Compare up to 100 issue titles with embeddings"):
            from time import perf_counter

            start = perf_counter()
            stats = {"workflow": "duplicates", "mode": "Live"}
            try:
                matches = Live().similar({k: P.issues[k].title for k in list(P.issues)[:100]}, stats)
                st.write(matches or "No pairs above threshold.")
                stats["validated"] = True
            except Exception as exc:
                stats.update(validated=False, errors=[type(exc).__name__])
                st.error("Embedding call failed. Check model access.")
            stats["elapsed_ms"] = round((perf_counter() - start) * 1000)
            DB.log(stats)
    st.subheader("Workflow runs")
    runs = [dict(time=r["stamp"], **json.loads(r["details"])) for r in DB.rows("runs")[:30]]
    if runs:
        st.dataframe(runs, hide_index=True)
    else:
        st.caption("No workflows have run in this workspace.")


def main():
    global DB, V, P, snaps
    st.set_page_config(
        page_title="ProductOps AI",
        page_icon=":material/hub:",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    style()
    S.setdefault("page", 0)
    S.setdefault("connected", False)
    S.setdefault("engine", "Replay")
    DB = Store(
        Path(os.getenv("PRODUCTOPS_HOME", ".runtime"))
        / ("connected.sqlite" if S.connected else "demo.sqlite"),
        not S.connected,
    )
    snaps = DB.rows("snapshots")
    V, P = DB.current() if snaps else (None, None)
    if not P:
        S.page = 9
    sidebar(P, pending_count())
    top = st.columns([3, 2], vertical_alignment="center")
    if P:
        top[0].html(
            f'<div class="crumb"><b>{h(P.name)}</b> &nbsp; / &nbsp; {h(P.sprint)} &nbsp; / &nbsp; {P.asof:%A, %d %B %Y}</div>'
        )
        top[1].html(
            f'<div class="crumb" style="text-align:right">● &nbsp; {"Demo data" if DB.demo else "Synced " + snaps[0]["stamp"][:16] + " UTC"} &nbsp; · &nbsp; Snapshot #{V} &nbsp; · &nbsp; {h(S.engine)}</div>'
        )
    st.title(PAGES[S.page])
    if "flash" in S:
        st.success(S.pop("flash"))
    if S.page == 0 and P.repo_data.get("recheck"):
        st.warning("Policy revision awaiting verification · " + ", ".join(P.repo_data["recheck"]))
    try:
        [
            overview,
            briefing,
            backlog,
            delivery,
            intake,
            graph_page,
            lambda: intake(True),
            copilot,
            approvals,
            settings,
        ][S.page]()
    except (ValueError, UnicodeError) as exc:
        st.error(
            str(exc)[:250]
            if type(exc) is ValueError
            else "Check the input format, criteria and required fields."
        )
