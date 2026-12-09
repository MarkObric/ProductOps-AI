# Architecture and verification boundaries

## Design goal

Make one product decision reproducible from its inputs. The operator can see what changed, trace the relevant records, compare two versions and choose whether a proposed change should take effect.

## Module map

| Package under `src/productops` | Responsibility |
|---|---|
| domain | Pydantic contracts for project, issue, pull request and draft. Reject unknown fields, negative estimates and invalid backlog references. |
| integrations | Common source interface for fixtures and connected snapshots. Text, Markdown and JSON requirement extraction. HTTPS GET clients for Jira and GitHub. |
| storage | SQLite snapshots, proposals, decisions and workflow diagnostics. Parameterized values and transactional execution. |
| graph | Directed dependency graph and typed NetworkX multigraph. Compute exposure, evidence and cycle diagnostics. |
| metrics and services | Scope, velocity, dates, snapshot deltas, delivery findings, readiness, ranking and duplicate indicators. |
| agents | Requirements and risk analyst, story refinement and evidence-based answers. These are functions called by the coordinator. |
| workflows | Typed LangGraph state, conditional validation retry, deterministic fallback and result presentation. |
| models and validation | Replay lookup, configurable OpenAI tool call and strict JSON response. Validate IDs, field bounds, potential links and cutoff presence. |
| ui | Ten Streamlit views and interactive Plotly figures. Draft review and decisions call the same storage layer used in tests. |

## Analytical contracts

**Sprint scope.** Count items assigned to the selected sprint. Credit Done points. Progress is credited points divided by current estimated scope. The chart reconstructs the remaining scope from known entry and completion dates, assuming undated entries were present at start. Current story point estimates are used for all historical dates. The scope is bounded to 180 days. Velocity counts Done points for other named imported sprints. Blocker counts use saved snapshots. No finish forecast is made.

**Delivery.** An open PR aged at least four calendar days is flagged. An overdue item has a due date earlier than the snapshot day and remains open. Missing linked activity is a prompt to investigate. It has no employee-performance interpretation. A sprint with blocked work triggers a risk indicator. The check does not estimate probability.

**Story quality.** Definition of Ready flags missing description, criteria or estimate, ambiguous wording, duplicate candidates, unresolved or undeclared links, large scope and blockers. INVEST displays six independent heuristics. Duplicate detection uses title-token Jaccard similarity of at least 0.70 with two shared tokens. Optional live embeddings compare up to 100 titles by normalized-vector dot product at 0.85. No automatic merging takes place.

**Prioritization.** Score = twice the product value + priority weight (1–4) + twice the number of unique unfinished downstream items + 3 if overdue. Imported work defaults to neutral value 3. Teams should replace these example weights with their own policy.

**Graph.** An edge A DEPENDS_ON B means B must precede A. Descendants of A are its prerequisites. Ancestors of B are exposed downstream. Change analysis starts with issues linked to the chosen requirement and expands downstream, then attaches the requirements, components, releases, PRs and risks directly touching those issues. Shared releases do not fan out into unrelated work. Every edge carries its source key. Passed CI is modeled as a verification edge for the PR. An acyclic graph supports a longest chain by hop count. The result is a planning aid without time estimates. A cycle suppresses the longest chain. Coverage requires a backlog link. Implementation evidence is a separate proxy based on completed work, linked PRs and CI.

## Models and decisions

The coordinator selects a bounded read operation. Deterministic outputs contain all metrics, impacted IDs and delivery rules. Live mode sends a scoped request, forces one zero-argument `read_evidence` call, and validates the structured advice. The provider cannot choose a database operation. Numeric recommendations, unknown citations and unrecognized relationship candidates are refused. Model text and proposed criteria still need semantic review. Evidence existence alone does not prove a claim. Missing evidence causes abstention or local fallback.

The graph keeps an in-memory checkpoint for the duration of a request. Human review is persisted outside that graph. A queue entry contains the snapshot ID, original values, proposed values and evidence. An immediate SQLite transaction checks that the proposal is pending and the snapshot is still current. An edit may change content and dependencies but cannot redirect the identifiers. A successful demo approval saves a new snapshot and audit record together. Policy revisions mark the requirement for renewed verification. The local tool cannot certify a retest. A connected approval records only the decision. Rejection preserves the snapshot. Demo reset erases demo audit history by design.

See [execution diagrams](../diagrams/WORKFLOWS.md).
