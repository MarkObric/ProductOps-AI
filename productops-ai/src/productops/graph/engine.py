import networkx as nx

from productops.domain.schema import Project


def dependency(p: Project):
    g = nx.DiGraph()
    g.add_nodes_from(p.issues)
    g.add_edges_from((key, d) for key, i in p.issues.items() for d in i.deps)
    return g


def build(p: Project):
    g = nx.MultiDiGraph()

    def node(k, t, label):
        g.add_node(k, kind=t, label=label)

    def link(a, b, t, source):
        if a in g and b in g:
            g.add_edge(a, b, key=t, relation=t, evidence=source)

    for kind, items in [
        ("Goal", p.goals),
        ("Requirement", p.reqs),
        ("Epic", p.epics),
        ("Release", p.releases),
    ]:
        for k, v in items.items():
            node(k, kind, str(v))
    for k, i in p.issues.items():
        node(k, i.kind, i.title)
    for k, i in p.issues.items():
        link(k, i.req, "IMPLEMENTS", k)
        link(k, i.epic, "BELONGS_TO", k)
        link(k, i.release, "TARGETS_RELEASE", k)
        if i.component:
            c = "COMP · " + i.component
            node(c, "Component", i.component)
            link(k, c, "IMPACTS", k)
        for d in i.deps:
            link(k, d, "DEPENDS_ON", k)
            if p.issues[d].status == "Blocked":
                link(d, k, "BLOCKS", d)
        if i.status == "Blocked":
            node("RISK-" + k, "Risk", i.reason or "Blocked")
            link("RISK-" + k, k, "IMPACTS", k)
    for k, r in p.prs.items():
        node(k, "Pull request", r.title)
        for a in r.issues:
            link(k, a, "IMPLEMENTS", k)
        if r.ci == "Passed":
            node("CI-" + k, "Check", "Passed · " + r.sha)
            link(k, "CI-" + k, "VERIFIED_BY", k)
    for req, goal in p.repo_data.get("goal_links", {}).items():
        link(req, goal, "DERIVES_FROM", req)
    return g


def trace(p, key):
    g = dependency(p)
    if key not in g:
        return {}
    return dict(
        direct=sorted(g.successors(key)),
        prerequisites=sorted(nx.descendants(g, key) - {key}),
        downstream=sorted(nx.ancestors(g, key) - {key}),
        paths=[nx.shortest_path(g, a, key) for a in sorted(nx.ancestors(g, key) - {key})[:25]],
    )


def diagnostics(p):
    d = dependency(p)
    if not nx.is_directed_acyclic_graph(d):
        return {"cycle": [x for x, _ in nx.find_cycle(d)], "longest": []}
    return {"cycle": [], "longest": nx.dag_longest_path(d.reverse())}


def coverage(p):
    return {r: [k for k, i in p.issues.items() if i.req == r] for r in p.reqs}


def impact(p, key):
    g = build(p)
    roots = coverage(p).get(key, []) if key in p.reqs else [key] if key in p.issues else []
    affected = set(roots)
    for k in roots:
        affected.update(trace(p, k)["downstream"])
    ids = set(affected) | ({key} if key in g else set())
    for k in affected:
        ids.update(
            v for v in g.successors(k) if g.nodes[v]["kind"] in ("Component", "Release", "Requirement")
        )
        ids.update(v for v in g.predecessors(k) if g.nodes[v]["kind"] in ("Pull request", "Risk"))
    return {
        "roots": sorted(roots),
        "issues": sorted(affected),
        "nodes": sorted(ids),
        "components": sorted(v for v in ids if g.nodes[v]["kind"] == "Component"),
        "releases": sorted(ids & p.releases.keys()),
        "prs": sorted(ids & p.prs.keys()),
        "requirements": sorted(ids & p.reqs.keys()),
    }


def implementation(p):
    """Strict proxy for implementation evidence, never a production certification."""
    rows = {}
    for req, keys in coverage(p).items():
        merged = [
            pid for pid, pr in p.prs.items() if pr.state == "merged" and set(keys) & set(pr.issues)
        ]
        completed = [k for k in keys if p.issues[k].status == "Done"]
        if not keys:
            state = "Backlog gap"
        elif req in p.repo_data.get("recheck", []):
            state = "Policy changed · retest"
        elif not completed:
            state = "No completed work"
        elif len(completed) < len(keys):
            state = "Partial completion"
        elif not merged:
            state = "Done · merge evidence missing"
        elif any(pr.state == "open" and set(keys) & set(pr.issues) for pr in p.prs.values()):
            state = "Open PR · verify scope"
        elif all(
            any(k in p.prs[pid].issues and p.prs[pid].ci == "Passed" for pid in merged) for k in keys
        ):
            state = "Done · linked merges and CI"
        else:
            state = "Partial merge or CI evidence"
        rows[req] = dict(state=state, merged=merged)
    return rows
