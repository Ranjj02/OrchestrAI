import json
import logging
from typing import Any, Dict, Optional

from app.agents.base_agent import BaseAgent
from app.services import GeminiService, gemini_service

logger = logging.getLogger(__name__)


class CompetitorAgent(BaseAgent):
    """
    Performs competitor analysis for a given business problem.
    """

    def __init__(self, service: Optional[GeminiService] = None):
        self.gemini_service = service or gemini_service

    def _build_prompt(self, competitor_task: Dict[str, Any]) -> str:
        category = competitor_task.get("category", "Competitor Analysis")
        title = competitor_task.get("title", "")
        description = competitor_task.get("description", "")
        priority = competitor_task.get("priority", "medium")

        return f"""
You are an expert Competitive Intelligence Analyst.

Your ONLY responsibility is competitor analysis.

DO NOT perform:
- Market Research
- Risk Analysis
- Financial Analysis
- Report Writing

Analyze ONLY the task below.

Category: {category}
Title: {title}
Description: {description}
Priority: {priority}

CRITICAL INSTRUCTIONS

Return ONLY valid JSON.

Do NOT use markdown.
Do NOT wrap inside ```json.
Do NOT include explanations.

If you cannot complete the task return:

{{
    "summary": "",
    "competitors": []
}}

Return exactly:

{{
    "summary": "Short summary",
    "competitors": [
        {{
            "name": "",
            "strengths": [],
            "weaknesses": [],
            "market_position": ""
        }}
    ]
}}
"""

    def _clean_json_text(self, text: str) -> str:
        cleaned = text.strip()

        if cleaned.startswith("```"):
            lines = cleaned.splitlines()

            if lines and lines[0].startswith("```"):
                lines = lines[1:]

            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]

            cleaned = "\n".join(lines).strip()

        return cleaned

    async def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:

        if (
            not isinstance(task, dict)
            or "task" not in task
            or not isinstance(task["task"], dict)
        ):
            return {
                "agent": "competitor",
                "status": "error",
                "summary": "Invalid input.",
                "data": {"competitors": []},
                "confidence": None,
            }

        try:
            prompt = self._build_prompt(task["task"])

            response = await self.gemini_service.generate_response(prompt)

            cleaned = self._clean_json_text(response)

            parsed = json.loads(cleaned)

            competitors = parsed.get("competitors", [])

            if not isinstance(competitors, list):
                raise ValueError("Invalid competitors format.")

            return {
                "agent": "competitor",
                "status": "success",
                "summary": parsed.get("summary", ""),
                "data": {
                    "competitors": competitors
                },
                "confidence": None,
            }

        except json.JSONDecodeError as e:
            logger.error("CompetitorAgent JSON parsing failed: %s", e)

            return {
                "agent": "competitor",
                "status": "error",
                "summary": str(e),
                "data": {"competitors": []},
                "confidence": None,
            }

        except Exception as e:
            logger.error("CompetitorAgent execution failed: %s", e)

            return {
                "agent": "competitor",
                "status": "error",
                "summary": str(e),
                "data": {"competitors": []},
                "confidence": None,
            }