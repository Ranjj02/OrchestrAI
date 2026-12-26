from app.agents.base_agent import UNTRUSTED, BaseAgent, data, today
from app.schemas.agents import Assessment
from app.services.llm import Usage


class QueryAssessor(BaseAgent):
    """Decides whether a question is clear enough to research."""

    name = "assessor"

    async def assess(self, query: str, clarified: bool, usage: Usage) -> Assessment:
        rule = (
            'The user already answered your questions, so never return "needs_clarification" now. '
            "Fill remaining holes with reasonable assumptions."
            if clarified else
            'Use "needs_clarification" only if you cannot tell which market, product or decision '
            "is meant, and ask at most 2 short questions."
        )
        result = await self.llm.structured(
            f"""You check business research requests before a research team starts work.
{today()} {UNTRUSTED}

Choose a verdict:
- "ready": the subject and the decision are clear.
- "proceed_with_assumptions": small details are missing. List the assumptions to make.
- "needs_clarification": essential information is missing. List questions.
{rule}
Also name the industry in one or two words, for example "Automotive".
If the user wants to choose between 2 to 5 options that they name, such as "Indore, Jaipur or
Kochi?", list them in "options". Otherwise leave it empty.

{data("request", query)}""",
            Assessment, self.name, usage, fast=True,
        )
        if result.verdict == "needs_clarification" and (clarified or not result.questions):
            result.verdict = "proceed_with_assumptions"
        result.questions = result.questions[:2]
        options = list(dict.fromkeys(o.strip() for o in result.options if o.strip()))
        result.options = options if 2 <= len(options) <= 5 else []
        return result
