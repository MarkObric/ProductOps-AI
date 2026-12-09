from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, allow_inf_nan=False)


class Issue(Strict):
    title: str = Field(min_length=1, max_length=500)
    kind: str = "Story"
    body: str = ""
    ac: list[str] = []
    status: Literal["To do", "In progress", "Blocked", "Done"] = "To do"
    priority: Literal["Critical", "High", "Medium", "Low"] = "Medium"
    points: float = Field(default=0, ge=0)
    sprint: str = "Backlog"
    epic: str = ""
    req: str = ""
    deps: list[str] = []
    component: str = ""
    release: str = ""
    owner: str = ""
    added: date | None = None
    due: date | None = None
    done: date | None = None
    blocked: date | None = None
    reason: str = ""
    value: int = Field(default=3, ge=1, le=5)
    history: list[str] = []


class Pull(Strict):
    title: str
    issues: list[str] = []
    state: Literal["open", "merged", "closed"]
    opened: date
    review: str = "Pending"
    ci: str = "Unknown"
    branch: str = ""
    merged: date | None = None
    sha: str = ""


class Project(Strict):
    name: str
    asof: date
    sprint: str
    start: date
    end: date
    goal: str
    goals: dict[str, str] = {}
    reqs: dict[str, str] = {}
    epics: dict[str, str] = {}
    issues: dict[str, Issue]
    prs: dict[str, Pull]
    releases: dict[str, date] = {}
    commits: dict[str, str] = {}
    provenance: dict[str, str] = {}
    repo_data: dict = {}

    @model_validator(mode="after")
    def integrity(self):
        if self.start > self.end:
            raise ValueError("Invalid sprint range")
        for key, i in self.issues.items():
            if (
                set(i.deps) - self.issues.keys()
                or i.req
                and i.req not in self.reqs
                or i.epic
                and i.epic not in self.epics
            ):
                raise ValueError("Unresolved reference in " + key)
        return self


class Draft(Strict):
    key: str
    requirement_id: str = ""
    requirement: str = ""
    epic_id: str = ""
    epic_title: str = ""
    title: str = Field(min_length=4, max_length=240)
    body: str = Field(min_length=8, max_length=4000)
    ac: list[str] = Field(min_length=1, max_length=12)
    deps: list[str] = []

    @field_validator("ac")
    @classmethod
    def concrete(cls, values):
        if any(len(x.strip()) < 10 or len(x) > 800 for x in values):
            raise ValueError("Specify a testable outcome in each criterion")
        return [x.strip() for x in values]
