"""Read-only Jira Cloud + GitHub.com adapters. No arbitrary URLs or redirects."""

import os
import re
from datetime import date, datetime, timezone

import httpx

from productops.domain.schema import Issue, Project, Pull


def day(value):
    return date.fromisoformat(value[:10]) if value else None


def plain(x):
    if x is None:
        return ""
    if isinstance(x, str):
        return x.strip()[:6000]
    if isinstance(x, list):
        return "\n".join(plain(part) for part in x)[:6000]
    if isinstance(x, dict):
        return plain(x.get("text") or x.get("content") or "")
    return ""


def ids(text):
    return sorted(set(re.findall(r"\b[A-Z][A-Z0-9_]+-\d+\b", text or "")))


class Reader:
    def __init__(self, client):
        self.client = client

    def get(self, path, **params):
        response = self.client.get(path, params=params)
        response.raise_for_status()
        if response.is_redirect:
            raise ValueError("Redirect refused")
        if len(response.content) > 20_000_000:
            raise ValueError("Payload too large")
        return response.json()

    def pages(self, path, key=None, **params):
        for page in range(1, 101):
            data = self.get(path, per_page=100, page=page, **params)
            rows = data[key] if key else data
            if not isinstance(rows, list):
                raise ValueError("Expected page of records")
            yield from rows
            if len(rows) < 100:
                return
        raise ValueError("Page budget reached. Narrow scope.")


class Jira(Reader):
    def fetch(self, project, cfg):
        if not re.fullmatch("[A-Z][A-Z0-9_]+", project):
            raise ValueError("Project key")
        meta = self.get("project/" + project)
        versions = {}
        offset = 0
        for _ in range(100):
            page = self.get(f"project/{project}/version", startAt=offset, maxResults=100)
            for v in page["values"]:
                if v.get("releaseDate"):
                    versions[v["name"]] = day(v["releaseDate"])
            if page.get("isLast", True):
                break
            offset += len(page["values"])
        else:
            raise ValueError("Too many releases")
        sf = cfg.get("JIRA_SPRINT_FIELD", "customfield_10020")
        pf = cfg.get("JIRA_POINTS_FIELD", "customfield_10016")
        af = cfg.get("JIRA_AC_FIELD", "")
        fields = "summary,description,status,priority,issuetype,issuelinks,parent,assignee,duedate,components,fixVersions,resolutiondate,labels"
        fields += ",".join([""] + [v for v in [sf, pf, af] if v])
        params = {
            "jql": f"project = {project} ORDER BY key ASC",
            "fields": fields,
            "expand": "changelog",
            "maxResults": 100,
        }
        records = []
        for _ in range(100):
            page = self.get("search/jql", **params)
            records += page["issues"]
            if not page.get("nextPageToken"):
                break
            params["nextPageToken"] = page["nextPageToken"]
        else:
            raise ValueError("Jira page limit")
        epics = {
            r["key"]: r["fields"]["summary"]
            for r in records
            if r["fields"]["issuetype"]["name"].lower() == "epic"
        }
        work = {}
        active = {}
        external = {}
        reqs = {}
        for r in records:
            k = r["key"]
            f = r["fields"]
            if k in epics:
                continue
            sprints = f.get(sf) or []
            if not isinstance(sprints, list):
                sprints = [sprints]
            sprint = next(
                (s for s in sprints if s.get("state") == "active"), sprints[-1] if sprints else {}
            )
            if sprint.get("state") == "active":
                active[sprint["name"]] = sprint
            status = f["status"]
            name = status["name"]
            status = (
                "Blocked"
                if "block" in name.lower() and "unblock" not in name.lower()
                else {"done": "Done", "indeterminate": "In progress"}.get(
                    status["statusCategory"]["key"], "To do"
                )
            )
            priority = (f.get("priority") or {}).get("name", "Medium")
            priority = {"Highest": "Critical", "Lowest": "Low"}.get(priority, priority)
            deps = [
                v["inwardIssue"]["key"]
                for v in f.get("issuelinks", [])
                if "inwardIssue" in v and v["type"]["inward"].lower() in ("is blocked by", "depends on")
            ]
            parent = (f.get("parent") or {}).get("key", "")
            ac = plain(f.get(af))
            body = plain(f.get("description"))
            if not ac and "acceptance criteria" in body.lower():
                ac = re.split("acceptance criteria[: ]*", body, flags=re.I)[-1].strip()
            changes = []
            added = None
            for event in r.get("changelog", {}).get("histories", []):
                for change in event["items"]:
                    if change["field"].lower() in ("status", "priority", "sprint"):
                        changes.append(
                            f"{event['created'][:10]} {change['field']} → {change.get('toString')}"
                        )
                        if (
                            change["field"].lower() == "sprint"
                            and sprint.get("name")
                            and sprint["name"] in str(change.get("toString"))
                        ):
                            added = day(event["created"])
            req = next((x for x in ids(body) if x.startswith("REQ-")), "")
            if req:
                reqs.setdefault(req, "Referenced in Jira · " + req)
            work[k] = Issue(
                title=f["summary"],
                kind=f["issuetype"]["name"],
                body=body,
                ac=[v for v in ac.splitlines() if v],
                sprint=sprint.get("name", "Backlog"),
                status=status,
                points=f.get(pf) or 0,
                priority=priority if priority in ("Critical", "High", "Medium", "Low") else "Medium",
                owner=(f.get("assignee") or {}).get("displayName", ""),
                epic=parent if parent in epics else "",
                req=req,
                deps=deps,
                component=next((c["name"] for c in f.get("components", [])), ""),
                due=day(f.get("duedate")),
                done=day(f.get("resolutiondate")),
                release=next((v["name"] for v in f.get("fixVersions", [])), ""),
                history=changes,
                added=added,
            )
        for k, i in work.items():
            missing = [d for d in i.deps if d not in work]
            if missing:
                external[k] = missing
            i.deps = [d for d in i.deps if d in work]
        today = datetime.now(timezone.utc).date()
        s = next(iter(active.values()), {})
        return Project(
            name=meta["name"],
            asof=today,
            sprint=s.get("name", "No active sprint"),
            start=day(s.get("startDate")) or today,
            end=day(s.get("endDate")) or today,
            goal=s.get("goal") or "No sprint goal supplied",
            epics=epics,
            reqs=reqs,
            issues=work,
            prs={},
            releases=versions,
            repo_data={"external_dependencies": external},
            provenance={"Jira": project, "Requirements": "REQ references in imported descriptions only"},
        )


class GitHub(Reader):
    def fetch(self, p):
        repo = self.get("")
        p.provenance["GitHub"] = repo["full_name"]
        p.repo_data.update(
            branches=[b["name"] for b in self.pages("branches")],
            issues={
                str(i["number"]): i["title"]
                for i in self.pages("issues", state="all")
                if "pull_request" not in i
            },
        )
        p.commits = {c["sha"]: c["commit"]["message"][:2000] for c in self.pages("commits")}
        for r in self.pages("pulls", state="all"):
            n = r["number"]
            sha = r["head"]["sha"]
            branch = r["head"]["ref"]
            state = "merged" if r.get("merged_at") else r["state"]
            review = "Unknown"
            ci = "Unknown"
            if state == "open":
                reviews = [
                    v["state"]
                    for v in self.pages(f"pulls/{n}/reviews")
                    if v["state"] in ("APPROVED", "CHANGES_REQUESTED")
                ]
                review = reviews[-1].replace("_", " ").capitalize() if reviews else "Pending"
                if not re.fullmatch("[a-f0-9]{7,64}", sha):
                    raise ValueError("Malformed commit SHA")
                try:
                    checks = [
                        v.get("conclusion") or v["status"]
                        for v in self.pages("commits/" + sha + "/check-runs", "check_runs")
                    ]
                    ci = next(
                        (v for v in checks if v in ("failure", "timed_out", "cancelled")),
                        next((v for v in checks if v != "success"), "Passed" if checks else "Unknown"),
                    )
                except httpx.HTTPStatusError as exc:
                    if exc.response.status_code not in (403, 404):
                        raise
            p.prs["PR-" + str(n)] = Pull(
                title=r["title"],
                state=state,
                review=review,
                ci=ci,
                branch=branch,
                sha=sha,
                opened=day(r["created_at"]),
                merged=day(r.get("merged_at")),
                issues=ids(" ".join([branch, r["title"], r.get("body") or ""])),
            )
        return Project.model_validate(p.model_dump())


class Connected:
    def __init__(self, cfg=None, transport=None):
        self.cfg = cfg if cfg is not None else os.environ
        self.transport = transport

    def fetch(self):
        c = self.cfg
        site = c["JIRA_SITE"].rstrip("/")
        repo = c["GITHUB_REPO"]
        if (
            not re.fullmatch(r"https://[A-Za-z0-9-]+\.atlassian\.net", site)
            or not re.fullmatch(r"[\w-]+/[\w.-]+", repo)
            or ".." in repo
        ):
            raise ValueError("Check project addresses")
        if not all(c[k] for k in ["JIRA_EMAIL", "JIRA_TOKEN", "GITHUB_TOKEN"]):
            raise ValueError("Missing credentials")
        with httpx.Client(
            base_url=site + "/rest/api/3/",
            auth=(c["JIRA_EMAIL"], c["JIRA_TOKEN"]),
            timeout=15,
            transport=self.transport,
            follow_redirects=False,
        ) as j:
            project = Jira(j).fetch(c["JIRA_PROJECT"], c)
        with httpx.Client(
            base_url="https://api.github.com/repos/" + repo + "/",
            headers={
                "Authorization": "Bearer " + c["GITHUB_TOKEN"],
                "Accept": "application/vnd.github+json",
            },
            timeout=15,
            transport=self.transport,
            follow_redirects=False,
        ) as g:
            return GitHub(g).fetch(project)
