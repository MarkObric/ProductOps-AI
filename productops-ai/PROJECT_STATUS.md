# ProductOps AI | Implementation report

**9 December 2026 · Phase 6 · Offline interview demo verified**

The application supports the five-minute walkthrough from a clean demo seed through local approval, audit review and reset. Six desktop captures are in the demo guide. No remote project was created or changed. No model fees were incurred by the application during verification.

## Delivered

- Ten English-language Streamlit views with Plotly charts, Kanban filters, snapshot comparison, graph inspection and a contextual copilot.
- BookFlow fixtures with two snapshots, 14 requirements, 6 epics, 23 work items, three sprints, seven pull requests and two milestones. OPS remains separate with 18 engineering items.
- LangGraph coordinator with typed request and state, scoped tools, validation, bounded retries and local fallback. SQLite persists proposals and decisions. The reviewer can edit content, approve or reject, and inspect the actual applied version.
- API readers, a configurable OpenAI provider and an optional embedding scan. External execution is disabled. The connected workspace records decisions without mutating source systems.

## Observed verification

| Check | Result | Boundary |
|---|---|---|
| Dependency lock | Installed in a fresh CPython 3.12 environment, pip check passed | Linux x86-64 |
| Pytest | 58 passed, 0 failed, 0 skipped | Unit, adapter doubles, workflow, SQLite concurrency and Streamlit AppTest |
| Evaluation suite | 59 passed, 0 failed, 0 skipped | Deterministic cases, authored replay and doubles |
| Live provider or external tenant tests | Unexecuted | No account credentials or paid authorization used |
| Desktop Chromium | Passed | Overview → briefing → board and story review → impact → approval → requirements → graph → copilot → reset |
| Lint and formatting | Ruff checks passed | Repository Python source |

The two suites exercise overlapping behavior and should be reported separately. Five authored replays validated, 10 of 10 cited identifiers existed, and 10 of 10 predefined finding categories had their expected evidence. The requirement links covered 12 of 14 baseline requirements. Issue-impact precision and recall were both 1.00 on **three predefined cases only**, including one empty reference set. The six decision-policy checks passed. Unsupported factual claim rate, generalization, live latency and cost remain unmeasured. See [machine-readable observations](evaluations/observed.json).

## Product findings

The controlled project exhibits four completed sprint items, 13 of 34 points earned, two blocked items and one overdue item. BOOK-103 is the first item to investigate because it blocks BOOK-104 and downstream work. The cancellation policy change exposes five issues and two releases. REQ-007 is flagged as a possible policy interaction only. Approving the new rule marks REQ-006 for retesting. Existing merge and Done records remain historical evidence.

## Decisions and limitations

Use a local modular monolith and fixed project clock for reproducibility. Keep graph results and numeric indicators independent of provider output. Retain an in-memory checkpoint during analysis and an explicit SQLite decision boundary afterward. Generic offline requirements are parsed one per line and reviewed one at a time. The first linked issue is the default revision target. English rules and authored outputs cover a narrower range than unrestricted natural language. The board supports filtering and inspection. State changes go through the approval queue. No delivery forecast or automatic ticket write is implemented.

The app is single-operator software. It has no multi-user authentication, encrypted database or tamper-proof audit. Restrict local access. Snapshot import is manual, may be rate limited and depends on Jira field mappings. See [operations](docs/architecture/OPERATIONS.md) for additional caveats. Windows and macOS installation, actual GitHub Actions execution and mobile layouts were not independently tested.

## Remaining work in order

1. With authorization, exercise OPS-013 against a small Jira Cloud sandbox and GitHub repository. Confirm field mappings, review state, branch links and behavior when access expires.
2. With a defined spend limit and permission to transmit the selected data, run OPS-014 on a redacted holdout set. Compare live claims against human labels. Check structured output and embedding support on the selected account.
3. Rehearse on the interview computer. For shared deployment, add identity, permissions, per-project storage, retention and security review first.
