from typing import Any, Dict, List

from app.agents.base_agent import UNTRUSTED, BaseAgent, data, today
from app.config import settings
from app.schemas.agents import Plan, TaskSpec
from app.services.llm import Usage

AGENT_GUIDE = """Agent types:
- research: market size, demand, customers, trends, regulation facts
- competitor: rivals, their positions, strengths and weaknesses
- risk: political, legal, operational, technical and market risks
- financial: costs, investment, revenue, profitability, payback"""


class PlannerAgent(BaseAgent):
    """Breaks the question into tasks, and revises the plan after criticism."""

    name = "planner"

    async def plan(
        self, query: str, assumptions: List[str], memory: List[Dict[str, Any]], usage: Usage,
        previous: Plan | None = None, problems: List[str] | None = None,
    ) -> Plan:
        parts = [
            f"""You are a strategic research planner. {today()} {UNTRUSTED}
Split the question into 3 to {settings.MAX_PLAN_TASKS} distinct tasks. Do not do the research.
{AGENT_GUIDE}

Give tasks the ids "t1", "t2" and so on. Tasks run in parallel unless "depends_on" lists the ids of
tasks whose results are needed first. Use it only when a task truly needs them; a financial or
risk task often does. Each description must say what to find out and why it matters here.""",
            data("question", query),
        ]
        if assumptions:
            parts.append(data("assumptions", assumptions))
        if memory:
            parts.append(
                "The user's earlier reports, for background. They may be outdated, so do not treat "
                "them as evidence:\n" + data("earlier_reports", memory)
            )
        if previous is not None:
            parts.append(
                "Revise this plan so that every problem is fixed. Keep what is good.\n"
                + data("plan", previous.model_dump()) + "\n" + data("problems", problems or [])
            )
        plan = await self.llm.structured("\n\n".join(parts), Plan, self.name, usage)
        plan.tasks = tidy_tasks(plan.tasks, settings.MAX_PLAN_TASKS, "t", set())
        return plan


def tidy_tasks(
    tasks: List[TaskSpec], limit: int, prefix: str, existing: set[str]
) -> List[TaskSpec]:
    """
    Give tasks unique ids and keep only dependencies that make sense: on an
    existing task or on one earlier in the list, so that no cycle is possible.
    """
    renamed: Dict[str, str] = {}
    result = []
    for number, task in enumerate(tasks[:limit], start=1):
        new_id = f"{prefix}{number}"
        wanted = [renamed.get(d, d if d in existing else None) for d in task.depends_on]
        result.append(task.model_copy(update={
            "id": new_id,
            "depends_on": list(dict.fromkeys(d for d in wanted if d)),
        }))
        if task.id:
            renamed.setdefault(task.id, new_id)
    return result
