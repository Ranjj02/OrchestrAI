from typing import Any, Dict, List

from app.agents.base_agent import UNTRUSTED, BaseAgent, data, today
from app.agents.planner_agent import AGENT_GUIDE
from app.config import settings
from app.schemas.agents import GapAnalysis, Plan, PlanReview, ReportReview
from app.services.llm import Usage


class CriticAgent(BaseAgent):
    """Reviews the plan, then the combined findings, then the report."""

    name = "critic"

    async def review_plan(self, query: str, plan: Plan, usage: Usage) -> PlanReview:
        review = await self.llm.structured(
            f"""You review a research plan before any work is done. {UNTRUSTED}
Check that every important aspect of the question is covered, including whether it is financially
feasible if money is involved; that no two tasks overlap; and that every task helps to answer the
question. Report only problems worth changing the plan for. The plan may have at most
{settings.MAX_PLAN_TASKS} tasks. Approve it if there are none.

{data("question", query)}
{data("plan", plan.model_dump())}""",
            PlanReview, self.name, usage, fast=True,
        )
        review.approved = not review.problems
        return review

    async def find_gaps(
        self, query: str, results: List[Dict[str, Any]], failed: List[str], usage: Usage
    ) -> GapAnalysis:
        return await self.llm.structured(
            f"""You check whether a research team has found enough to answer a question.
{today()} {UNTRUSTED}
List important gaps, and contradictions between findings or between sources. Set "resolved" to true
only if the findings themselves explain the difference. If more investigation would change the
answer, add up to {settings.MAX_GAP_TASKS} new tasks. "depends_on" may name the ids of finished
tasks whose results the new task needs. Do not repeat work that is already done.
{AGENT_GUIDE}

{data("question", query)}
{data("findings", results)}
{data("tasks_that_failed", failed)}""",
            GapAnalysis, self.name, usage,
        )

    async def review_report(
        self, query: str, report: Dict[str, Any], results: List[Dict[str, Any]],
        sources: str, usage: Usage,
    ) -> ReportReview:
        review = await self.llm.structured(
            f"""You review a business report before it is delivered. {UNTRUSTED}
Check that it answers the question, that the recommendation follows from the findings, that facts
are in the findings and carry the right citation, that estimates and assumptions are labelled as
such, that a reason against is given, and that
contradictions and missing work are not hidden. List only issues that must be fixed.

{data("question", query)}
{data("report", report)}
{data("findings", results)}
{data("sources", sources)}""",
            ReportReview, self.name, usage, fast=True, essential=True,
        )
        review.approved = review.answers_question and not review.issues
        return review
