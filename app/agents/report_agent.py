from typing import Any, Dict, List

from app.agents.base_agent import UNTRUSTED, BaseAgent, data, today
from app.schemas.agents import ReportOutput
from app.services.llm import Usage


class ReportAgent(BaseAgent):
    """Turns the findings into one report, and revises it after review."""

    name = "report"

    async def write(
        self, query: str, assumptions: List[str], results: List[Dict[str, Any]],
        missing: List[str], contradictions: List[Dict[str, Any]], sources: str, usage: Usage,
        previous: Dict[str, Any] | None = None, issues: List[str] | None = None,
    ) -> ReportOutput:
        revision = ""
        if previous is not None:
            revision = (
                "\nRevise your previous report and fix every issue.\n"
                f"{data('previous_report', previous)}\n{data('issues', issues or [])}"
            )
        return await self.llm.structured(
            f"""You are a business strategy consultant writing for an executive.
{today()} {UNTRUSTED}
Use only the findings. Do not add facts, companies or risks.
- Answer the question directly in the executive summary and give a clear recommendation.
- After each fact, cite its sources by number, like [2] or [2][5].
- A finding without source_ids is unverified. Word it as an estimate or assumption, and list the
  important ones under "assumptions".
- State contradictions openly. If work is missing, say so in the section it affects.
- Leave a section empty if there are no findings for it.
- Write plain paragraphs without markdown.
- Then write the short answer that the reader sees first, in everyday words and with the same care
  about sources. It must say the same as the recommendation.
  headline: the answer in at most 10 words, without a citation.
  why: the main reason, in one sentence of at most 30 words.
  reason_for and reason_against: the strongest finding for and against going ahead, one short
  sentence each. Leave one empty if there is none.
  next_step: the first thing to do now, in one short sentence.

{data("question", query)}
{data("assumptions_made", assumptions)}
{data("findings", results)}
{data("work_that_failed", missing)}
{data("contradictions", contradictions)}
{data("numbered_sources", sources)}{revision}""",
            ReportOutput, self.name, usage, essential=True,
        )
