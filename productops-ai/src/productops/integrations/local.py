import json
import re
from pathlib import Path
from typing import Protocol

from productops.domain.schema import Project


class Source(Protocol):
    def fetch(self) -> Project: ...


class Fixture:
    def __init__(self, when="today"):
        self.when = when

    def fetch(self):
        return Project.model_validate_json(
            (Path(__file__).resolve().parents[3] / "data/demo" / f"{self.when}.json").read_bytes()
        )


def specifications(text, filename="input.txt"):
    if len(text) > 24000 or not text.strip() or "\x00" in text:
        raise ValueError("Expected 1–24000 text characters")
    if filename.lower().endswith(".json"):
        obj = json.loads(text)
        if isinstance(obj, dict):
            obj = obj.get("requirements", list(obj.values()))
        if not isinstance(obj, list):
            raise ValueError("Expected requirements array")
        rows = [x.get("text") if isinstance(x, dict) else x for x in obj]
    else:
        rows = [
            re.sub(r"^[-*#\s]+", "", v).strip()
            for v in text.splitlines()
            if v.strip() and not v.startswith("#")
        ]
    if (
        not rows
        or any(not isinstance(x, str) or not 4 <= len(x) <= 3000 for x in rows)
        or len(rows) > 100
    ):
        raise ValueError("Provide up to 100 requirements, one per line, 4–3000 characters each")
    return rows
