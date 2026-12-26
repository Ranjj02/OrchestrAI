from typing import Any, Dict, List

from app.agents.base_agent import UNTRUSTED, BaseAgent, data, today
from app.schemas.agents import FollowUpAnswer
from app.services.llm import Usage


class FollowUpAgent(BaseAgent):
    """Answers questions about a finished report."""

    name = "follow_up"

    async def answer(
        self, question: str, query: str, report: Dict[str, Any], results: List[Dict[str, Any]],
        sources: str, earlier: List[Dict[str, Any]], usage: Usage,
    ) -> FollowUpAnswer:
        return await self.llm.structured(
            f"""You answer follow-up questions about a business report. {today()} {UNTRUSTED}
Use only the report and findings, and cite sources by number, like [2]. If they do not contain the
answer, say so, set answered_from_report to false, and suggest what to research next.

{data("original_question", query)}
{data("report", report)}
{data("findings", results)}
{data("numbered_sources", sources)}
{data("earlier_questions", earlier)}
{data("new_question", question)}""",
            FollowUpAnswer, self.name, usage,
        )
