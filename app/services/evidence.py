from typing import Any, Dict, List

from app.services.source_quality import trust
from app.services.sources import is_recent

# name, weight
WEIGHTS = {
    "coverage": 30, "quality": 25, "completeness": 15, "agreement": 10, "consistency": 10,
    "variety": 5, "freshness": 5,
}


def usable(output: Dict[str, Any]) -> Dict[str, Any]:
    """An agent's result without the claims that the fact checker rejected."""
    return {**output, "findings": [f for f in output["findings"] if not f.get("rejected")]}


def evidence_score(
    tasks: List[Dict[str, Any]], sources: List[Dict[str, Any]],
    contradictions: List[Dict[str, Any]], approved: bool | None,
) -> Dict[str, Any]:
    """
    How well a report is backed by evidence, from things that can be counted.
    It is not the probability that the recommendation is right.
    """
    done = [t for t in tasks if t["status"] == "completed"]
    findings = [f for t in done for f in usable(t["output"])["findings"]]
    sourced = sum(1 for f in findings if f["source_ids"])
    cited = {n for f in findings for n in f["source_ids"]}
    used = [s for s in sources if s["n"] in cited]
    publishers = {s["publisher"] for s in used}
    good = sum(1 for s in used if trust(s) >= 0.9)
    publisher_of = {s["n"]: s["publisher"] for s in sources}
    agreed = sum(
        1 for f in findings if len({publisher_of.get(n) for n in f["source_ids"]}) >= 2
    )
    recent = sum(1 for s in used if is_recent(s["published"]))
    open_conflicts = sum(1 for c in contradictions if not c["resolved"])

    parts = {
        "coverage": (
            sourced / len(findings) if findings else 0,
            f"{sourced} of {len(findings)} findings are backed by a source",
        ),
        "quality": (
            sum(trust(s) for s in used) / len(used) if used else 0,
            f"{good} of {len(used)} cited sources are official, established news or your own files",
        ),
        "completeness": (
            len(done) / len(tasks) if tasks else 0,
            f"{len(done)} of {len(tasks)} research tasks were completed",
        ),
        "agreement": (
            agreed / sourced if sourced else 0,
            f"{agreed} of {sourced} sourced findings are confirmed by a second publisher",
        ),
        "variety": (
            min(len(publishers) / 6, 1),
            f"{len(publishers)} different publishers were cited",
        ),
        "freshness": (
            recent / len(used) if used else 0,
            f"{recent} of {len(used)} cited sources are known to be from the last 2 years",
        ),
        "consistency": (
            max(1 - 0.34 * open_conflicts - (0 if approved else 0.33), 0),
            f"{open_conflicts} unresolved contradictions; "
            + ("the reviewer approved the report" if approved
               else "the reviewer still has concerns" if approved is False
               else "the report was not reviewed"),
        ),
    }
    return {
        "score": round(sum(WEIGHTS[name] * value for name, (value, _) in parts.items())),
        "indicators": [
            {"name": name, "value": round(value * 100), "weight": WEIGHTS[name], "detail": detail}
            for name, (value, detail) in parts.items()
        ],
    }
