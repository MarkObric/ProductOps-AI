# ProductOps AI development backlog

OPS is the engineering plan for this repository. BOOK is the fictional backlog managed by the application. No remote project is synchronized.

**Shared Definition of Done** requires implementation, the per-item acceptance check, verification evidence, and a stated limitation. Source paths below are relative to src/productops unless they name a repository directory. Evidence names refer to tests, evaluation cases or captured views. Two integration items remain open for credentialed validation.

## OPS-001 · Define product scope

**P0 · Done · local acceptance passed**

- **Objective** — Separate operator and managed product goals.
- **Implementation** — Defined BookFlow's user needs, delivery gates and changes.
- **Acceptance** — BookFlow spec includes personas and release gates.
- **Dependencies** — None.
- **Files** — docs/product/BOOKFLOW.md.
- **Verification** — Manual spec review and test_coverage.
- **Limitation** — The managed product is fictional.

## OPS-002 · Validate snapshots

**P0 · Done · local acceptance passed**

- **Objective** — Reject broken references.
- **Implementation** — Implemented strict project models and cross-reference checks.
- **Acceptance** — A missing issue dependency fails import.
- **Dependencies** — OPS-001.
- **Files** — domain/schema.py.
- **Verification** — test_broken_reference.
- **Limitation** — External links outside Jira project scope remain metadata.

## OPS-003 · Seed BookFlow

**P0 · Done · local acceptance passed**

- **Objective** — Model everyday delivery work.
- **Implementation** — Created 23 work items and two dated snapshots.
- **Acceptance** — Three sprints, unplanned work, open and closed reviews.
- **Dependencies** — OPS-002.
- **Files** — data/demo, scripts/seed.py.
- **Verification** — test_scope, test_compare.
- **Limitation** — Historical dates are illustrative.

## OPS-004 · Persist changes

**P0 · Done · local acceptance passed**

- **Objective** — Record full immutable snapshot history.
- **Implementation** — Implemented snapshot seeding, immutable reads, local reset and UTC audit events.
- **Acceptance** — Reset reproduces the base pair.
- **Dependencies** — OPS-002, OPS-003.
- **Files** — storage/store.py.
- **Verification** — test_reject_reset, test_concurrent.
- **Limitation** — Reset clears local demo history.

## OPS-005 · Calculate indicators

**P0 · Done · local acceptance passed**

- **Objective** — Drive dashboard from snapshot history.
- **Implementation** — Calculated status, point history, velocity, progress and coverage.
- **Acceptance** — Point totals, status and scope changes reconcile.
- **Dependencies** — OPS-003.
- **Files** — metrics/core.py.
- **Verification** — test_scope, EV-25 to EV-30.
- **Limitation** — Burndown reconstructs dated events.

## OPS-006 · Trace dependency exposure

**P0 · Done · local acceptance passed**

- **Objective** — Walk typed edges in both directions.
- **Implementation** — Constructed typed edges, cycle detection, propagation and longest chain.
- **Acceptance** — Cycles and downstream chains are inspectable.
- **Dependencies** — OPS-002.
- **Files** — graph/engine.py.
- **Verification** — test_graph, test_cycles, EV-22 to EV-24.
- **Limitation** — Longest chain uses hop count.

## OPS-007 · Analyze requirement changes

**P0 · Done · local acceptance passed**

- **Objective** — Propose a cancellation boundary.
- **Implementation** — Created requirements intake, policy conflict detection and proposed criteria.
- **Acceptance** — Evidence and uncertain inferences remain distinct.
- **Dependencies** — OPS-006.
- **Files** — agents/analysts.py, integrations/local.py.
- **Verification** — test_intake, test_replay, test_waitlist_gap.
- **Limitation** — Free text beyond known cases uses conservative templates offline.

## OPS-008 · Control execution

**P0 · Done · local acceptance passed**

- **Objective** — Enforce versioned manual decisions.
- **Implementation** — Implemented a transactional queue with rationale, edit, stale-version and target checks.
- **Acceptance** — Rejection never mutates work and stale approval fails.
- **Dependencies** — OPS-004, OPS-007.
- **Files** — storage/store.py.
- **Verification** — test_approval, test_stale_and_redirect, test_external_guard.
- **Limitation** — Single trusted operator.

## OPS-009 · Coordinate workflows

**P0 · Done · local acceptance passed**

- **Objective** — Route typed requests through LangGraph.
- **Implementation** — Built typed routing, checkpointed analysis, validation and fallback.
- **Acceptance** — Bound retries and validate citations.
- **Dependencies** — OPS-007, OPS-008.
- **Files** — workflows/coordinator.py, validation/rules.py.
- **Verification** — test_provider_errors, test_prompt_data.
- **Limitation** — Durable review starts at submission.

## OPS-010 · Detect delivery risk

**P0 · Done · local acceptance passed**

- **Objective** — Compare Jira and GitHub evidence.
- **Implementation** — Implemented ten rule categories with supporting records and actions.
- **Acceptance** — Done/open and orphan reviews appear with next steps.
- **Dependencies** — OPS-003.
- **Files** — services/analysis.py.
- **Verification** — test_delivery, test_no_false_commit_link.
- **Limitation** — A missing activity link is inconclusive.

## OPS-011 · Review backlog

**P0 · Done · local acceptance passed**

- **Objective** — Apply quality and dependency checks.
- **Implementation** — Added INVEST, duplicate, dependency, split and priority checks.
- **Acceptance** — Incomplete stories have editable proposed criteria.
- **Dependencies** — OPS-006.
- **Files** — services/analysis.py, agents/analysts.py.
- **Verification** — test_invest, test_priority.
- **Limitation** — Weights and thresholds need team calibration.

## OPS-012 · Brief the owner

**P0 · Done · local acceptance passed**

- **Objective** — Show changes and prioritized actions.
- **Implementation** — Built selectable snapshot comparison, changes and action lists.
- **Acceptance** — Compare two snapshots and list time-sensitive findings.
- **Dependencies** — OPS-005, OPS-010.
- **Files** — ui/app.py, services/analysis.py.
- **Verification** — test_compare, test_five_minutes, briefing.png.
- **Limitation** — Manual refresh and sync.

## OPS-013 · Connect sources

**P1 · Offline acceptance passed · live check pending**

- **Objective** — Read paginated project and repository records.
- **Implementation** — Implemented authenticated Jira Cloud and GitHub GET readers, pagination and error isolation.
- **Acceptance** — Test normalized results and errors with HTTP doubles.
- **Dependencies** — OPS-002.
- **Files** — integrations/remote.py.
- **Verification** — test_read_only_transport, test_pages, test_no_partial_sync.
- **Limitation** — No tenant or repository credentials used.

## OPS-014 · Route providers

**P1 · Offline acceptance passed · live check pending**

- **Objective** — Support live, local and replay modes.
- **Implementation** — Added strict OpenAI calls, run diagnostics, local rules, embeddings and replay.
- **Acceptance** — Validate model access and capture usage or errors.
- **Dependencies** — OPS-009.
- **Files** — models/provider.py, data/demo/replay.json.
- **Verification** — test_live_double, test_verified_access, test_replay_miss.
- **Limitation** — Paid calls, real access, embedding accuracy and fees unverified.

## OPS-015 · Build workspace

**P0 · Done · local acceptance passed**

- **Objective** — Expose ten functional views.
- **Implementation** — Built ten navigable views, board filters and interactive charts.
- **Acceptance** — Demo path renders charts and submits proposals.
- **Dependencies** — OPS-005, OPS-008, OPS-009, OPS-012.
- **Files** — ui/app.py, ui/look.py.
- **Verification** — test_navigation, test_five_minutes, browser_smoke.py.
- **Limitation** — Desktop browser tested. Mobile layouts not certified.

## OPS-016 · Ground copilot

**P1 · Done · local acceptance passed**

- **Objective** — Select scoped read tools.
- **Implementation** — Implemented evidence-based routing and abstention.
- **Acceptance** — Answer known questions with evidence or abstain.
- **Dependencies** — OPS-009, OPS-010, OPS-011.
- **Files** — agents/analysts.py, workflows/coordinator.py.
- **Verification** — test_copilot, test_unknown.
- **Limitation** — Local question routing is English and rule-based.

## OPS-017 · Evaluate system

**P0 · Done · local acceptance passed**

- **Objective** — Measure correctness against fixed expectations.
- **Implementation** — Recorded offline contract, graph and governance checks.
- **Acceptance** — Run at least thirty named cases and record outcomes.
- **Dependencies** — OPS-015, OPS-016.
- **Files** — evaluations/run.py, tests/.
- **Verification** — evaluations/observed.json, 59 cases.
- **Limitation** — Live semantic quality has no measured score.

## OPS-018 · Package portfolio

**P0 · Done · local acceptance passed**

- **Objective** — Document setup, limitations and presentation.
- **Implementation** — Assembled source, environment lock, screenshots, launchers and interview material.
- **Acceptance** — Verify fresh archive and five-minute walkthrough.
- **Dependencies** — OPS-017.
- **Files** — README.md, scripts/browser_smoke.py, docs/demo.
- **Verification** — Local Chromium walkthrough and clean environment check.
- **Limitation** — Windows launcher and hosted CI not executed here.

