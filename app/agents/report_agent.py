from typing import Any, Dict, List

from app.agents.base_agent import UNTRUSTED, BaseAgent, data, today
from app.schemas.agents import ComparisonReport, ReportOutput
from app.services.llm import Usage


class ReportAgent(BaseAgent):
    """Turns the findings into one report, and revises it after review."""

    name = "report"

    async def write(
        self, query: str, assumptions: List[str], results: List[Dict[str, Any]],
        missing: List[str], contradictions: List[Dict[str, Any]], sources: str, usage: Usage,
        previous: Dict[str, Any] | None = None, issues: List[str] | None = None,
        options: List[str] | None = None, rejected: List[str] | None = None,
        earlier: Dict[str, Any] | None = None,
    ) -> ReportOutput:
        extra = ""
        if options:
            extra += (
                "\nThe user is choosing between options. Judge all by the same criteria in "
                "\"comparison\", with short values and citations, write \"not found\" where there is "
                "no finding, and name the winner that the recommendation argues for.\n"
                + data("options", options)
            )
        if rejected:
            extra += (
                "\nA fact checker found that no source supports these claims. Do not repeat them, even "
                f"if a summary mentions them.\n{data('rejected_claims', rejected)}"
            )
        if earlier:
            extra += (
                "\nThe same question was researched before. In \"what_changed\" list up to 5 differences "
                "that matter between then and now, each in one short sentence, or say that nothing "
                "important changed. The old report is not evidence for the new one.\n"
                + data("old_report", earlier)
            )
        else:
            extra += '\nLeave "what_changed" empty.'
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
- Amounts in scenarios, and their profit, margin and payback, are the team's own estimates. Call
  them estimates, never put a citation on them, and keep them in a different sentence from sourced
  facts. Say what they rest on, for example that every option is assumed to sell the same.
- If an important number has only one source, say so, like "one report estimates".
- State contradictions openly. If work is missing, say so in the section it affects.
- Leave a section empty if there are no findings for it.
- Write plain paragraphs without markdown.
- Then write the short answer that the reader sees first, in everyday words and with the same care
  about sources. It must say the same as the recommendation.
  headline: the answer in at most 10 words, without a citation.
  why: the main reason, in one sentence of at most 30 words.
  reason_for and reason_against: the strongest finding for and against going ahead, one short
  sentence each. The strongest risk or biggest untested assumption counts as a reason against.
  next_step: the first thing to do now, in one short sentence.

{data("question", query)}
{data("assumptions_made", assumptions)}
{data("findings", results)}
{data("work_that_failed", missing)}
{data("contradictions", contradictions)}
{data("numbered_sources", sources)}{extra}{revision}""",
            ComparisonReport if options else ReportOutput, self.name, usage, essential=True,
        )
