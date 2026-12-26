from typing import Any, Dict, List, Type

from app.agents.base_agent import UNTRUSTED, BaseAgent, data, today
from app.config import settings
from app.schemas.agents import (
    CompetitorOutput,
    FinancialOutput,
    ResearchOutput,
    RiskOutput,
    SpecialistOutput,
)
from app.services.files import FileLibrary
from app.services.llm import Usage
from app.services.sources import SourceRegistry


class SpecialistAgent(BaseAgent):
    """
    Works in a loop: search the web, write down findings, judge whether the
    evidence is good enough, and if not, choose what to search for next.
    """

    role = ""
    output: Type[SpecialistOutput] = SpecialistOutput

    async def run(
        self, query: str, task: Dict[str, Any], context: List[Dict[str, Any]],
        sources: SourceRegistry, usage: Usage, cache_scope: str, files: FileLibrary | None = None,
    ) -> Dict[str, Any]:
        brief = (
            data("overall_question", query)
            + "\n" + data("your_task", {k: task[k] for k in ("title", "description")})
        )
        if context:
            brief += "\nResults of earlier tasks you can build on:\n" + data("context", context)

        notes: List[str] = []
        if files and files.parts:
            about = f"{query} {task['title']} {task['description']}"
            notes.append(sources.add_files(files.find(about)))
        focus = ""
        searches = 0
        while True:
            focus_text = f"\nNow look specifically for:\n{data('focus', focus)}" if focus else ""
            response = await self.llm.search(
                f"{self.role} {today()} {UNTRUSTED}\nSearch the web and collect facts and figures "
                "for the task. Prefer recent, authoritative sources and give the publication date "
                f"of each when you can see it. Say where sources disagree.\n{brief}{focus_text}",
                self.name, usage, cache_scope, topic=brief, focus=focus,
            )
            searches += 1
            notes.append(sources.add(response))

            last = searches >= settings.MAX_SEARCH_ROUNDS
            result = await self._write_up(brief, notes, sources, last, usage)
            if last or result.enough_evidence or not result.next_search.strip():
                break
            focus = result.next_search

        return self._finish(result, sources, searches)

    async def _write_up(
        self, brief: str, notes: List[str], sources: SourceRegistry, last: bool, usage: Usage
    ) -> SpecialistOutput:
        judge = (
            "This is the final round, so set enough_evidence to true."
            if last else
            "Set enough_evidence to false if an important part of the task is still unsupported, "
            "and put the single most useful thing to search for in next_search."
        )
        return await self.llm.structured(
            f"""{self.role} {today()} {UNTRUSTED}
Write up the task using only the notes. One finding is one checkable claim. In source_ids give the
numbers of the sources whose text directly supports it, and leave it empty for your own estimate or
for anything no source supports. A page about a different company, product or place does not support a
claim about this one. Prefer official, news and the user's own sources to other websites, and name
two independent sources for an important number if you can. In source_dates give publication dates
that the notes state.
{judge}

{brief}
{data("notes", notes)}
{data("numbered_sources", sources.listing())}""",
            self.output, self.name, usage, fast=True,
        )

    def _finish(
        self, result: SpecialistOutput, sources: SourceRegistry, searches: int
    ) -> Dict[str, Any]:
        for finding in result.findings:
            finding.source_ids = sorted(set(finding.source_ids) & sources.ids)
        sources.set_dates({d.source_id: d.published for d in result.source_dates})
        return result.model_dump(
            exclude={"enough_evidence", "next_search", "source_dates"}
        ) | {"searches": searches}


class ResearchAgent(SpecialistAgent):
    name = "research"
    role = "You are a market research analyst."
    output = ResearchOutput


class CompetitorAgent(SpecialistAgent):
    name = "competitor"
    role = "You are a competitive intelligence analyst."
    output = CompetitorOutput


class RiskAgent(SpecialistAgent):
    name = "risk"
    role = "You are a business risk analyst."
    output = RiskOutput


class FinancialAgent(SpecialistAgent):
    name = "financial"
    role = (
        "You are a financial analyst who judges feasibility. Where the notes allow it, give up to 3 "
        "scenarios with estimated amounts in full units, not millions. Do not calculate profit or "
        "payback, because that is done for you. If the notes allow it, also fill in price_per_sale and "
        "sales_per_year, and split the yearly cost into its main items under costs, such as Rent and "
        "Staff."
    )
    output = FinancialOutput

    def _finish(self, result, sources, searches):
        output = super()._finish(result, sources, searches)
        for scenario in output["scenarios"]:
            scenario.update(scenario_metrics(scenario))
        return output


def scenario_metrics(scenario: Dict[str, Any]) -> Dict[str, Any]:
    """Arithmetic is done in code, because language models get it wrong."""
    price, sales = scenario.get("price_per_sale"), scenario.get("sales_per_year")
    costs = scenario.get("costs")
    revenue = round(price * sales, 2) if price and sales else scenario["annual_revenue"]
    cost = round(sum(c["annual_amount"] for c in costs), 2) if costs else scenario["annual_cost"]
    profit = revenue - cost
    return {
        "annual_revenue": revenue,
        "annual_cost": cost,
        "annual_profit": round(profit, 2),
        "margin_percent": round(profit / revenue * 100, 1) if revenue else None,
        "payback_years": (
            round(scenario["upfront_investment"] / profit, 1) if profit > 0 else None
        ),
    }


SPECIALISTS: Dict[str, Type[SpecialistAgent]] = {
    agent.name: agent for agent in (ResearchAgent, CompetitorAgent, RiskAgent, FinancialAgent)
}
