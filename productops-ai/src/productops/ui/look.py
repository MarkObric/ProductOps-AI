from collections import defaultdict
from html import escape as h

import networkx as nx
import plotly.graph_objects as go
import streamlit as st

from productops.graph.engine import build
from productops.metrics.core import history

TEAL = "#07877D"
BLUE = "#5073DA"
CORAL = "#DC674F"
GOLD = "#DB9B2F"
GRAY = "#96A8BD"
COLORS = [TEAL, BLUE, GOLD, CORAL, GRAY]


def style():
    st.html("""<style>
    .stMainBlockContainer{padding-top:2.1rem;max-width:1500px;padding-bottom:4rem}
    header[data-testid=stHeader]{background:transparent;height:2rem}
    [data-testid=stSidebar]{min-width:248px!important;max-width:248px!important}
    [data-testid=stSidebarContent]{padding:0 5px!important}
    [data-testid=stSidebarUserContent]{padding:0 10px 1rem}
    [data-testid=stSidebar] [data-testid=stVerticalBlock]{gap:.28rem}
    [data-testid=stSidebar] button{justify-content:flex-start;min-height:2.48rem;padding-left:.8rem;border-radius:8px;font-size:14px}
    [data-testid=stSidebar] button > div{justify-content:flex-start!important;width:100%}
    [data-testid=stSidebar] button p{font-weight:500;font-size:14px}
    [data-testid=stSidebar] button[kind=primary]{background:#21435A;border-color:#275067;color:#8EF2D9}
    [data-testid=stSidebar] button[kind=tertiary]:hover{background:#1C344C}
    .brand{display:flex;align-items:center;gap:11px;font-size:20px;color:white;font-weight:700;letter-spacing:-.6px;padding:2px 6px 19px}
    .brand .mark{display:inline-block;width:30px;height:30px;border-radius:9px;color:#102238;background:#63E2C2;text-align:center;font-size:22px;line-height:29px}.brand b{color:#6FE1C6}.cap{font-weight:650;font-size:11px;letter-spacing:1.4px;text-transform:uppercase;color:#7F96AD;margin:18px 10px 6px}
    .project{background:#1A324B;padding:12px;border-radius:10px;margin:0 3px 4px;color:white;font-weight:600;font-size:15px}
    .project small{color:#A9C0D5;display:block;margin-top:3px;font-weight:400}
    .crumb{color:#697B91;font-size:13px;font-weight:500;margin:2px 0 0}.crumb b{color:#0B7469}
    h1{font-size:31px!important;letter-spacing:-1.05px;padding:0!important;font-weight:700!important}
    h2{font-size:21px!important;letter-spacing:-.55px;padding:.45rem 0!important}
    h3{font-size:17px!important;padding:.12rem 0!important;letter-spacing:-.25px}
    [data-testid=stMain] [data-testid=stLayoutWrapper] > [data-testid=stVerticalBlock]{background:white}
    .st-key-topline [data-testid=stHorizontalBlock]{align-items:center}
    .card,.goal,.notice{background:white;border:1px solid #DFE6ED;border-radius:13px;padding:17px 19px}
    .card .label{font-size:13px;color:#52657D;font-weight:550}.card .num{font-size:30px;font-weight:680;letter-spacing:-1px;line-height:1.45;margin:4px 0}
    .muted{color:#62758A;font-size:13px;line-height:1.55}.goal{display:flex;align-items:center;justify-content:space-between;gap:15px;flex-wrap:wrap;padding:18px 22px;background:linear-gradient(110deg,#E2F4F0,#F1F9F7);border-color:#C9E6E0}
    .goal strong{font-size:17px;font-weight:600;display:block;margin-top:6px;letter-spacing:-.15px}
    .pill{display:inline-block;border-radius:6px;background:#E6F4F1;color:#087366;padding:3px 8px;font-size:12px;font-weight:600}
    .high{background:#FEEDE8;color:#AF432E}.medium{background:#FFF3D9;color:#87590C}.info{background:#EAF0FF;color:#4162AF}
    .rule{height:6px;border-radius:20px;background:#E5EBF1;overflow:hidden;margin:10px 0 4px}.rule div{height:100%;border-radius:inherit}
    .finding{padding:13px 0;border-bottom:1px solid #E7ECF1}.finding:last-child{border:0}.finding strong{font-size:14px;display:block;margin:6px 0 3px}
    .kicker{font-size:12px;letter-spacing:.9px;font-weight:700;text-transform:uppercase;color:#167B70}
    .st-key-page [data-testid=stVerticalBlock]{gap: .8rem}
    @media(max-width:740px){.stMainBlockContainer{padding:3rem 1rem 2rem}.card{padding:13px} h1{font-size:27px!important}}
    </style>""")


def metric(label, val, sub, color=TEAL, progress=None):
    line = (
        ""
        if progress is None
        else f'<div class="rule"><div style="background:{color};width:{max(0, min(100, progress))}%"></div></div>'
    )
    st.html(
        f'<div class="card"><div class="label">{h(label)}</div><div class="num" style="color:{color}">{h(str(val))}</div><div class="muted">{h(sub)}</div>{line}</div>'
    )


def chip(s, kind=""):
    return f'<span class="pill {kind}">{h(str(s))}</span>'


def graph_view(p, keys, focus, widget):
    g = build(p).subgraph(keys).copy()
    if not g or focus not in g:
        st.info("No confirmed links in this selection.")
        return
    distances = nx.single_source_shortest_path_length(g.to_undirected(), focus)
    tiers = defaultdict(list)
    for k in sorted(g):
        tiers[distances.get(k, 4)].append(k)
    pos = {}
    n = max(map(len, tiers.values()))
    for col, level in enumerate(sorted(tiers)):
        for row, k in enumerate(tiers[level]):
            pos[k] = (col, (row - (len(tiers[level]) - 1) / 2))
    fig = go.Figure()
    x = []
    y = []
    for a, b in g.edges():
        x.extend([pos[a][0], pos[b][0], None])
        y.extend([pos[a][1], pos[b][1], None])
    fig.add_trace(
        go.Scatter(
            x=x,
            y=y,
            mode="lines",
            line=dict(color="#C0CCD9", width=1.4),
            hoverinfo="skip",
            showlegend=False,
        )
    )
    colors = {
        "Requirement": TEAL,
        "Release": "#8658C5",
        "Component": "#C4881C",
        "Pull request": BLUE,
        "Risk": CORAL,
    }
    for kind in sorted({g.nodes[k]["kind"] for k in g}):
        ids = [k for k in g if g.nodes[k]["kind"] == kind]
        fig.add_trace(
            go.Scatter(
                x=[pos[k][0] for k in ids],
                y=[pos[k][1] for k in ids],
                text=[h(k.replace("COMP · ", ""))[:23] for k in ids],
                customdata=ids,
                hovertext=[h(g.nodes[k]["label"])[:100] for k in ids],
                hovertemplate="%{customdata}<br>%{hovertext}<extra></extra>",
                name=kind,
                mode="markers+text",
                textposition="bottom center",
                marker=dict(
                    size=[23 if k == focus else 15 for k in ids],
                    color=colors.get(kind, "#294563"),
                    line=dict(width=2, color="white"),
                ),
            )
        )
    fig.update_layout(
        height=max(390, 80 * n + 110),
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin=dict(t=12, b=35, l=65, r=75),
        xaxis=dict(visible=False, range=[-0.32, len(tiers) - 0.68]),
        yaxis=dict(visible=False, range=[-n / 2 - 0.25, n / 2 + 0.1]),
        legend=dict(orientation="h", y=-0.03),
        font=dict(size=12, color="#233950"),
    )
    selection = st.plotly_chart(
        fig,
        key=widget,
        on_select="rerun",
        selection_mode="points",
        theme=None,
        alt="Connected nodes by number of hops from " + focus,
    )
    pts = selection.selection.points
    selected = pts[-1].get("customdata") if pts else focus
    if selected not in g:
        selected = focus
    st.text(f"{selected}  ·  {g.nodes[selected]['label']}")
    with st.expander("Inspect relationship evidence"):
        st.dataframe(
            [
                {"From": a, "Relationship": d["relation"], "To": b, "Evidence": d["evidence"]}
                for a, b, d in g.edges(data=True)
                if selected in (a, b)
            ],
            hide_index=True,
        )


def plot(fig, height=255):
    fig.update_layout(
        height=height,
        margin=dict(l=36, r=20, t=15, b=5),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(size=12, color="#63768B"),
        legend=dict(orientation="h", y=-0.19),
        hovermode="closest",
        bargap=0.43,
    )
    fig.update_yaxes(gridcolor="#E8EDF2", rangemode="tozero", zeroline=False)
    fig.update_xaxes(showgrid=False)
    st.plotly_chart(fig, theme=None, config={"displayModeBar": False})


def bars(data, color=TEAL):
    plot(
        go.Figure(
            go.Bar(
                x=list(data),
                y=list(data.values()),
                marker_color=color,
                text=list(data.values()),
                textposition="auto",
            )
        ),
        218,
    )


def trend(p, activity=False):
    rows = history(p)
    if not rows:
        st.info("No sprint history available.")
        return
    fig = go.Figure()
    for name, col in zip(["Opened", "Merged"] if activity else ["Remaining", "Scope"], [TEAL, BLUE]):
        fig.add_trace(
            go.Scatter(
                x=[r["Date"] for r in rows],
                y=[r[name] for r in rows],
                mode="lines+markers",
                name=name,
                line=dict(color=col, width=2.7, dash="dash" if name == "Scope" else "solid"),
                marker=dict(size=6),
                fill="tozeroy" if name == "Remaining" else None,
                fillcolor="rgba(8,135,125,.08)",
            )
        )
    fig.update_xaxes(tickformat="%b %d", nticks=6)
    plot(fig, 260)
