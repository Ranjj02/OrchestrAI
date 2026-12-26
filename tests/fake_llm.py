"""
A stand-in for Gemini. Only GeminiLLM._send is replaced, so retries, budgets,
validation, the queue and the database are all the real ones.
"""
import asyncio
import json
import re
from collections import Counter

from app.services.llm import GeminiLLM, RawResponse

TASKS = [
    {"id": "a", "agent_type": "research", "title": "Demand", "description": "Size the demand"},
    {"id": "b", "agent_type": "competitor", "title": "Rivals", "description": "Map the rivals"},
    {"id": "c", "agent_type": "risk", "title": "Risks", "description": "List the risks",
     "depends_on": ["a"]},
]
FINDINGS = {
    "summary": "Summary", "findings": [
        {"claim": "Demand is growing", "source_ids": [1, 99]}, {"claim": "A guess"},
    ],
    "source_dates": [{"source_id": 1, "published": "2026-05"}],
}
REPORT = {
    "executive_summary": "Yes, expand [1][77].", "market_analysis": "Growing [1].",
    "recommendation": "Expand carefully.",
    "headline": "Yes, start small", "why": "Demand is growing [1][77].",
}


class FakeLLM(GeminiLLM):
    def __init__(self):
        super().__init__()
        self.replies = {
            "Assessment": {"verdict": "ready", "industry": "Coffee"},
            "Plan": {"summary": "Plan", "tasks": TASKS},
            "PlanReview": {"approved": True},
            "ResearchOutput": FINDINGS, "CompetitorOutput": FINDINGS,
            "RiskOutput": FINDINGS, "FinancialOutput": FINDINGS,
            "GapAnalysis": {"sufficient": True},
            "FactCheck": {"checks": []},
            "ReportOutput": REPORT,
            "ReportReview": {"approved": True},
            "FollowUpAnswer": {"answer": "Because of demand [1]."},
        }
        self.seen = Counter()
        self.prompts = []
        self.delay = 0.0
        self.active = self.most_active = 0

    async def _send(self, prompt, model, search):
        if search:
            kind = "search"
        else:
            title = re.findall(r'"title": "(\w+)", "type": "object"\}', prompt)
            kind = title[-1] if title else "no_search"
        self.seen[kind] += 1
        self.prompts.append((kind, prompt))
        self.active += 1
        self.most_active = max(self.most_active, self.active)
        try:
            await asyncio.sleep(self.delay)
            reply = self.replies.get(kind)
            # A list is used up one reply at a time; its last item repeats
            if isinstance(reply, list):
                reply = reply.pop(0) if len(reply) > 1 else reply[0]
            if callable(reply):
                reply = reply(prompt)
            if isinstance(reply, Exception):
                raise reply
            if kind == "search" and reply is None:
                return RawResponse(
                    "Notes", 10, 5,
                    [{"url": "https://example.com/coffee", "title": "Coffee report"},
                     {"url": "javascript:alert(1)", "title": "bad"}],
                    [{"text": "Demand is growing", "sources": [0]}],
                )
            if isinstance(reply, RawResponse):
                return reply
            text = reply if isinstance(reply, str) else json.dumps(reply or {"notes": "Memory"})
            return RawResponse(text, 10, 5)
        finally:
            self.active -= 1
