from typing import Any

from pydantic import BaseModel


class ResearchResponse(BaseModel):
    """
    Response returned after the orchestration completes.
    """

    query: str
    planner: dict[str, Any]
    research: Any
    competitor: Any
    risk: Any
    report: dict[str, Any]
    history_id: str | None = None