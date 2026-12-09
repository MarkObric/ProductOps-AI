# Configuration and private operation

## Local deployment

Follow the root README on a private workstation. Keep Streamlit bound to 127.0.0.1. Browser traffic and model settings belong to one trusted operator. The data directory defaults to `.runtime` and can be set with `PRODUCTOPS_HOME`. Stop the process before copying that directory for backup. Databases contain project text in plaintext. Keep backups private and apply operating-system permissions. Use a separate directory for each project or tenant. The app does not provide login, user isolation, tamper-proof auditing, or automatic data expiry.

## Connect a small project

1. Copy `.env.example` to `.env` in the project root and fill in only the services you are authorized to use. Restart Streamlit after changes. Do not paste secrets into a requirement or issue.
2. For Jira Cloud set `JIRA_SITE` to an HTTPS tenant origin ending in `.atlassian.net`, `JIRA_EMAIL`, `JIRA_TOKEN` and `JIRA_PROJECT` to an uppercase project key. Map the sprint, points and acceptance field IDs to the tenant. Empty acceptance field falls back to an “Acceptance criteria” description section. The GET reader uses email/token basic authentication. Use a credential compatible with tenant URLs.
3. For GitHub.com set `GITHUB_REPO` to `owner/repository` and `GITHUB_TOKEN` to a token with read access to repository contents, pull requests, issues, metadata and checks. Only grant access to the intended repository.
4. In Integrations and Settings choose **Switch to connected mode**, then **Sync Jira and GitHub**. Both sources must validate before a snapshot is saved. Inspect provenance and synchronization history. Repeat after authorized changes to compare the two captures. An error preserves the prior snapshot. For a first test use a sandbox with a known issue key in a PR title.
5. Connected decisions stay in the local log. There is no write path. To return to the demonstration use **Switch to demo**.

**Scope limits.** Jira mapping assumes English epic names and standard link labels. The first active sprint is selected. Only embedded issue history is processed, which can omit older changes. Only the first component, dated release match and first referenced REQ identifier are used for primary traceability. External dependencies are retained as metadata. Jira requirement references are placeholders unless the demo product specification is loaded. GitHub scans paginated repository records and retrieves current checks and the latest decisive review for open PRs. This is a review signal, not a merge authorization. Checks inaccessible with 403 or 404 appear as unknown. The reader stops at its page budget and can encounter rate limits on large repositories. The combined snapshot is written only after both readers return. No scheduler, webhook or incremental sync is included.

## Live model opt-in

Supply `OPENAI_API_KEY` and the configured model IDs. The example uses `gpt-5.4-mini` for routine advice, `gpt-5.4` for complex reasoning and `text-embedding-3-small` for the optional duplicate scan. Catalog presence does not guarantee account access. The adapter checks the account model list before use. Select Live, check the consent box and apply the provider. New runs can incur fees. Each reasoning attempt may use two completion requests. The coordinator permits at most two retries beyond the first attempt and the SDK's automatic retries are disabled. The embedding scan is a separate action.

Only submit data that may be sent to the provider. The live workflow includes the question, selected findings, candidate requirements and a draft when present. It excludes authentication headers, environment settings and the full raw snapshot. Do not assume automatic redaction of arbitrary secrets inside project text. The model call requests `store=False`. Review your organization's data policies independently.

Diagnostics contain model, workflow, execution mode, duration, attempts, validation status, error classes and available token counts. The optional `MODEL_PRICES` value is a JSON object keyed by exact model ID. Set each value to an array containing your verified input and output USD rates per million tokens. Cost stays blank without rates. This estimate excludes discounts and special billing tiers. Confirm charges in the provider account.

## Reproducible fixture changes

From the repository root on Linux or macOS, run `PYTHONPATH=src python scripts/seed.py` followed by `PYTHONPATH=src python scripts/replays.py`. Under PowerShell set `$env:PYTHONPATH = "src"` before running both Python scripts. These commands overwrite the tracked seed files. Reset the demo to load them. Update reference tests intentionally when changing the baseline.

## Interface references

- [Jira enhanced issue search](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-search/) and [project versions](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-project-versions/)
- [GitHub pull request reviews](https://docs.github.com/en/rest/pulls/reviews) and [check runs](https://docs.github.com/en/rest/checks/runs)
- [OpenAI model catalog](https://developers.openai.com/api/docs/models/all) and [model discovery](https://platform.openai.com/docs/api-reference/models/list)
