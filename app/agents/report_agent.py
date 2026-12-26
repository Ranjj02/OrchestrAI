import json
import logging
from typing import Any, Dict, Optional

from app.agents.base_agent import BaseAgent
from app.services import GeminiService, gemini_service

logger = logging.getLogger(__name__)


class ReportAgent(BaseAgent):
    """
    Combines the outputs of the specialized agents into a
    professional business report.
    """

    def __init__(self, service: Optional[GeminiService] = None):
        self.gemini_service: GeminiService = service or gemini_service

    def _build_prompt(self, agent_outputs: Dict[str, Any]) -> str:
        """
        Build the report generation prompt.
        """

        planner = json.dumps(
            agent_outputs.get("planner", {}),
            indent=2
        )

        research = json.dumps(
            agent_outputs.get("research", []),
            indent=2
        )

        competitors = json.dumps(
            agent_outputs.get("competitor", []),
            indent=2
        )

        risks = json.dumps(
            agent_outputs.get("risk", []),
            indent=2
        )

        return f"""
You are an expert Business Strategy Consultant.

Your ONLY responsibility is to generate a professional business report.

Do NOT invent new research.
Do NOT invent competitors.
Do NOT invent risks.

Only use the information provided below.

Some sections may contain multiple outputs from different executions of the same specialist agent.

Your job is to synthesize them into one coherent report.

Do not repeat information.

Merge similar findings.

Highlight conflicting findings if they exist.

If a section is empty, explicitly mention that no information was available.Only use the information provided below.


Planner Output

{planner}

Research Output

{research}

Competitor Output

{competitors}

Risk Output

{risks}

CRITICAL INSTRUCTIONS

Return ONLY valid JSON.

Do NOT use markdown.
Do NOT wrap inside ```json.
Do NOT include explanations.

If information is missing, state that clearly instead of inventing facts.

If you cannot generate a report return:

{{
    "executive_summary": "",
    "market_analysis": "",
    "competitor_landscape": "",
    "risk_analysis": "",
    "recommendation": "",
    "confidence": null
}}

Return exactly this structure:

{{
    "executive_summary": "",
    "market_analysis": "",
    "competitor_landscape": "",
    "risk_analysis": "",
    "recommendation": "",
    "confidence": null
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

        required = ["planner", "research", "competitor", "risk"]

        if not isinstance(task, dict):
            return {
                "agent": "report",
                "status": "error",
                "summary": "Invalid input.",
                "data": {},
                "confidence": None,
            }

        for item in required:
            if item not in task:
                return {
                    "agent": "report",
                    "status": "error",
                    "summary": f"Missing '{item}' output.",
                    "data": {},
                    "confidence": None,
                }
        if not isinstance(task["research"], list):
            return {
                    "agent": "report",
                    "status": "error",
                    "summary": "'research' must be a list.",
                    "data": {},
                    "confidence": None,
            }

        if not isinstance(task["competitor"], list):
            return {
                    "agent": "report",
                    "status": "error",
                    "summary": "'competitor' must be a list.",
                    "data": {},
                    "confidence": None,
            }

        if not isinstance(task["risk"], list):
            return {
                    "agent": "report",
                    "status": "error",
                    "summary": "'risk' must be a list.",
                    "data": {},
                    "confidence": None,
            }

        try:
            prompt = self._build_prompt(task)

            response = await self.gemini_service.generate_response(prompt)

            cleaned = self._clean_json_text(response)

            report = json.loads(cleaned)

            confidence = report.pop("confidence", None)

            return {
                "agent": "report",
                "status": "success",
                "summary": "Business report generated successfully.",
                "data": report,
                "confidence": confidence,
            }

        except json.JSONDecodeError as e:
            logger.error("ReportAgent JSON parsing failed: %s", e)

            return {
                "agent": "report",
                "status": "error",
                "summary": f"Failed to parse report JSON: {e}",
                "data": {},
                "confidence": None,
            }

        except Exception as e:
            logger.error("ReportAgent execution failed: %s", e)

            return {
                "agent": "report",
                "status": "error",
                "summary": f"ReportAgent execution failed: {e}",
                "data": {},
                "confidence": None,
            }