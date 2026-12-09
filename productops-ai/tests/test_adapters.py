import httpx
import pytest

from productops.integrations.remote import Connected, Reader, plain
from productops.storage.store import Store

CFG = dict(
    JIRA_SITE="https://sample.atlassian.net",
    JIRA_EMAIL="local@example.invalid",
    JIRA_TOKEN="test-only",
    GITHUB_REPO="example/project",
    GITHUB_TOKEN="test-only",
    JIRA_PROJECT="ABC",
)


def test_read_only_transport():
    calls = []

    def handle(r):
        assert r.method == "GET"
        path = r.url.path.rstrip("/")
        calls.append(path)

        def reply(value):
            return httpx.Response(200, json=value)

        if path.endswith("/project/ABC"):
            return reply({"name": "Example"})
        if path.endswith("/version"):
            return reply({"values": [{"name": "Pilot", "releaseDate": "2027-01-10"}]})
        if path.endswith("search/jql"):
            if "nextPageToken" not in r.url.params:
                return reply(
                    {
                        "issues": [
                            {
                                "key": "ABC-1",
                                "fields": {"summary": "Account", "issuetype": {"name": "Epic"}},
                            }
                        ],
                        "nextPageToken": "second",
                    }
                )
            f = {
                "summary": "Sign in",
                "issuetype": {"name": "Story"},
                "parent": {"key": "ABC-1"},
                "status": {"name": "Resolved", "statusCategory": {"key": "done"}},
                "description": {
                    "content": [{"text": "REQ-020 acceptance criteria: Valid users sign in."}]
                },
                "customfield_10020": [{"state": "active", "name": "Sprint B"}],
            }
            return reply({"issues": [{"key": "ABC-2", "fields": f}]})
        if path.endswith("/example/project"):
            return reply({"full_name": "example/project"})
        if path.endswith("/pulls"):
            return reply(
                [
                    dict(
                        title="ABC-2 sign in",
                        state="open",
                        number=7,
                        head={"sha": "012abcd", "ref": "feature"},
                        created_at="2026-11-30",
                    )
                ]
            )
        if path.endswith("/reviews"):
            return reply([{"state": "APPROVED"}])
        if path.endswith("/check-runs"):
            return reply({"check_runs": [{"conclusion": "success"}]})
        if path.endswith(("/branches", "/issues", "/commits")):
            return reply([])
        raise AssertionError(path)

    p = Connected(CFG, httpx.MockTransport(handle)).fetch()
    assert p.issues["ABC-2"].epic == "ABC-1" and p.issues["ABC-2"].ac == ["Valid users sign in."]
    assert p.prs["PR-7"].review == "Approved" and p.prs["PR-7"].ci == "Passed"
    assert p.prs["PR-7"].issues == ["ABC-2"] and p.sprint == "Sprint B"
    assert calls.count("/rest/api/3/search/jql") == 2


def test_pages():
    with httpx.Client(
        base_url="https://api.github.com",
        transport=httpx.MockTransport(
            lambda req: httpx.Response(200, json=[0] * 100 if req.url.params["page"] == "1" else [1])
        ),
    ) as client:
        assert len(list(Reader(client).pages("issues"))) == 101


@pytest.mark.parametrize("status", [401, 403, 429, 503])
def test_no_partial_sync(tmp_path, status):
    db = Store(tmp_path / "real.db", False)
    with pytest.raises(httpx.HTTPStatusError):
        db.sync(Connected(CFG, httpx.MockTransport(lambda r: httpx.Response(status))))
    assert db.rows("snapshots") == []


def test_untrusted_host():
    with pytest.raises(ValueError):
        Connected({**CFG, "JIRA_SITE": "https://example.org"}).fetch()


def test_flatten():
    assert plain({"content": [{"text": "a"}, {"content": [{"text": "b"}]}]}) == "a\nb"
