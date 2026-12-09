# ProductOps AI

A local workspace for a technical product owner. Start with the sprint goal, inspect a delivery risk, follow its dependencies and review a proposed change before committing it to the demo.

![ProductOps AI running with BookFlow](docs/demo/overview.png)

**The five-minute path** goes from Overview to Daily Briefing, Backlog → Story review, Change Impact and Approvals. [Open the interview script](docs/demo/WALKTHROUGH.md) for the exact inputs and expected results.

## Start locally

Use 64-bit **Python 3.12**, a browser and an internet connection for the first dependency installation. Extract the full ZIP and open a terminal in the folder containing `app.py`. The seed data and authored examples ship with the project. Demo sessions require no account, key or model payment.

**Windows** users with the Python launcher can double-click `Start-Windows.cmd`. It creates a local virtual environment, installs dependencies once and starts Streamlit. The equivalent PowerShell commands are below.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe -m streamlit run app.py
```

**macOS and Linux**

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
python -m pip check
streamlit run app.py
```

Open [127.0.0.1:8501](http://127.0.0.1:8501). Use the printed port if 8501 is occupied. Stop with Ctrl+C. The app listens on loopback. In a terminal with another active Python environment, use the explicit environment path as shown for Windows.

## What to try

| View | Question to answer |
|---|---|
| Overview | How many points are done, and what puts the goal at risk? |
| Daily Briefing | Which blocker appeared, which cleared, and which PR lacks a ticket? |
| Backlog | Which work needs clarification? Compare BOOK-107 with BOOK-113. |
| Sprint and Delivery | Why does a Done issue still have an open change? |
| Requirements | What lacks a backlog link or a merged change? Import Markdown, text or JSON. |
| Dependency Graph | How many stories rely on BOOK-103? Click a node to inspect its evidence. |
| Change Impact | Which work is exposed if cancellation closes a day earlier? |
| AI Copilot | Ask “Why is BOOK-104 blocked?” or use one of the suggested questions. |
| Approvals | Edit the candidate, give a rationale and approve or reject it. |
| Integrations and Settings | Change providers, inspect runs, sync configured sources or reset the demo. |

**Reset.** In Integrations and Settings, select the checkbox to clear demo data, then Reset demo. This clears local demo history, decisions and queued proposals. It restores the two seed snapshots. Connected records are isolated. Snapshot numbers can increase across resets.

## Evidence and operating modes

- **Demo** seeds SQLite from the two BookFlow snapshots of 8–9 December 2026. Project dates are fixed. Processing and audit timestamps use UTC.
- **Deterministic** uses rules and graph algorithms. **Replay** adds five authored examples keyed by a hash of the workflow, request and evidence. A miss falls back to local analysis. Replay is the initial demo setting.
- **Live** uses the OpenAI API only after configuration and explicit opt-in. Responses carry their actual execution mode. Review draft content before accepting it.
- **Connected** performs manual read-only imports. It starts with no BookFlow data. Approval records a decision only. No Jira or GitHub write client is provided.

See [configuration and private deployment](docs/architecture/OPERATIONS.md). Shared production hosting would need authentication, access controls and a retention policy.

## Verify

Run these commands from the repository root with the virtual environment active. In PowerShell you can substitute `.\.venv\Scripts\python.exe` for `python`.

```bash
python -m pytest -q
python -m evaluations.run
python -m ruff check .
python -m ruff format --check .
```

The evaluation runner replaces `evaluations/observed.json`. Tests use isolated databases. The [observed report](evaluations/observed.json) separates local runs, authored replays, HTTP or provider doubles and unexecuted live checks. [Project status](PROJECT_STATUS.md) includes verification scope and limitations.

Optional browser regression in a separate test environment with the application dependencies installed. This starts an isolated local server on an ephemeral port, runs the demo and refreshes the screenshots in `docs/demo`.

```bash
python -m pip install playwright
python -m playwright install chromium
python scripts/browser_smoke.py
```

For an already installed Chromium binary set `CHROME` to its path. Set `APP_PYTHON` to the application interpreter if Playwright runs in another environment.

## Project guide

- [BookFlow product brief and traceability](docs/product/BOOKFLOW.md) and [OPS engineering backlog](docs/backlog/OPS.md)
- [Architecture and validation](docs/architecture/DESIGN.md), [workflow diagrams](docs/diagrams/WORKFLOWS.md) and [decision record](docs/decisions/001.md)
- [Portfolio and CV wording](docs/product/PORTFOLIO.md) and [five-minute interview walkthrough](docs/demo/WALKTHROUGH.md)

The source archive contains no local database, credentials, virtual environment or Git history. Initialize a private repository if desired. Publication and external changes are separate decisions.
