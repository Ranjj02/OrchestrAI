import asyncio
from typing import Any, Dict, List

from app.agents.base_agent import UNTRUSTED, BaseAgent, data
from app.schemas.agents import FactCheck
from app.services.llm import Usage

BATCH = 15


class FactChecker(BaseAgent):
    """Compares every sourced claim with the text of the sources it cites."""

    name = "fact_checker"

    async def check(
        self, claims: List[Dict[str, Any]], sources: List[Dict[str, Any]], usage: Usage
    ) -> Dict[int, Dict[str, Any]]:
        """`claims`: id, claim, source_ids. Returns {id: {"supported_by", "problem"}}."""
        batches = [claims[i:i + BATCH] for i in range(0, len(claims), BATCH)]
        replies = await asyncio.gather(*(self._batch(b, sources, usage) for b in batches))
        known = {c["id"] for c in claims}
        return {
            c.id: {"supported_by": c.supported_by, "problem": c.problem}
            for reply in replies for c in reply.checks if c.id in known
        }

    async def _batch(self, claims, sources, usage: Usage) -> FactCheck:
        cited = {n for c in claims for n in c["source_ids"]}
        texts = [
            {"source_id": s["n"], "title": s["title"], "text": " ... ".join(s["evidence"])}
            for s in sources if s["n"] in cited
        ]
        return await self.llm.structured(
            f"""You are a strict fact checker. {UNTRUSTED}
For every claim, read the text of each source it cites and list in "supported_by" the ids of those
that really support it. Use only the text given here, never your own knowledge.
- A source supports a claim if its text states it or clearly implies it. Rounding is fine.
- A source does not support a claim if its text is about another company, product, industry, place
  or period than the claim says, if a number differs, or if the text does not mention it.
- If no source supports a claim, leave "supported_by" empty and say why in "problem", in one short
  sentence for a reader who has not seen the source.
Return one check for every claim.

{data("claims", claims)}
{data("source_texts", texts)}""",
            FactCheck, self.name, usage, fast=True,
        )
