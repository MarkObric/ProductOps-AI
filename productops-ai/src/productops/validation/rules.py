import re
from copy import deepcopy

from productops.models.provider import Advice
from productops.storage.store import validate_change


def validate(p, base, raw, context):
    result = deepcopy(base)
    if raw is not None:
        a = Advice.model_validate(raw)
        if not a.citations or not set(a.citations) <= set(context["refs"]):
            raise ValueError("Unsupported citation")
        if not set(a.potential_ids) <= set(context["candidates"]):
            raise ValueError("Unsupported proposed link")
        if re.search(r"\d", a.recommendation):
            raise ValueError("Metrics belong to deterministic tools")
        result.update(
            advice=a.recommendation,
            citations=a.citations,
            questions=a.questions or base.get("questions", []),
            possible=sorted(set(a.potential_ids + base.get("possible", []))),
        )
        if "draft" in base:
            result["draft"].update(title=a.title, body=a.story, ac=a.criteria)
            if "hours" in base.get("source", "").lower():
                hours = re.findall(r"\b(\d+)\s+hours?", base["source"], re.I)
                if hours and not all(h in " ".join(a.criteria) for h in hours):
                    raise ValueError("Missing requested boundary")
    if "draft" in result:
        validate_change(p, result["draft"])
    return result
