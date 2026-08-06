import json
import logging
from typing import Any, Dict, Optional

from app.agents.base_agent import BaseAgent
from app.services import GeminiService, gemini_service

logger = logging.getLogger(__name__)


class RiskAgent(BaseAgent):
    """
    Performs business risk analysis for a given research task.

    This agent focuses only on identifying and assessing risks.
    """

    def __init__(self, service: Optional[GeminiService] = None):
        self.gemini_service: GeminiService = service or gemini_service

    def _build_prompt(self, risk_task: Dict[str, Any]) -> str:
        category = risk_task.get("category", "Risk Assessment")
        title = risk_task.get("title", "")
        description = risk_task.get("description", "")
        priority = risk_task.get("priority", "medium")

        return f"""
You are an expert Business Risk Analyst.

Your ONLY responsibility is to identify and assess risks.

Do NOT perform:
- Market Research
- Competitor Analysis
- Report Writing
- Business Planning

Analyze ONLY the task below.

Category: {category}
Title: {title}
Description: {description}
Priority: {priority}

CRITICAL INSTRUCTIONS

Return ONLY valid JSON.

Do NOT use markdown.
Do NOT wrap the response inside ```json.
Do NOT explain your reasoning.

If you cannot produce valid JSON, return exactly:

{{
    "summary": "",
    "risks": []
}}

Return exactly this structure:

{{
    "summary": "Short overall summary",
    "risks": [
        {{
            "category": "Political",
            "description": "Risk description",
            "impact": "High",
            "likelihood": "Medium",
            "mitigation": "Suggested mitigation"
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
                "agent": "risk",
                "status": "error",
                "summary": "Invalid input. Expected {'task': {...}}.",
                "data": {"risks": []},
                "confidence": None,
            }

        try:
            prompt = self._build_prompt(task["task"])

            response = await self.gemini_service.generate_response(prompt)

            cleaned = self._clean_json_text(response)

            parsed = json.loads(cleaned)

            risks = parsed.get("risks", [])

            if not isinstance(risks, list):
                raise ValueError("Gemini returned an invalid risks format.")

            return {
                "agent": "risk",
                "status": "success",
                "summary": parsed.get("summary", ""),
                "data": {
                    "risks": risks
                },
                "confidence": None,
            }

        except json.JSONDecodeError as e:
            logger.error("RiskAgent JSON parsing failed: %s", e)

            return {
                "agent": "risk",
                "status": "error",
                "summary": f"Failed to parse Gemini JSON output: {e}",
                "data": {"risks": []},
                "confidence": None,
            }

        except Exception as e:
            logger.error("RiskAgent execution failed: %s", e)

            return {
                "agent": "risk",
                "status": "error",
                "summary": f"RiskAgent execution failed: {e}",
                "data": {"risks": []},
                "confidence": None,
            }