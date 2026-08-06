import json
import logging
from typing import Any, Dict, Optional

from app.services import GeminiService, gemini_service

logger = logging.getLogger(__name__)


from app.agents.base_agent import BaseAgent

class ResearchAgent(BaseAgent):
    """
    ResearchAgent is responsible for conducting market and business research
    for a given research task.

    It does NOT perform:
    - Competitor analysis
    - Risk assessment
    - Report generation
    - Task planning

    It only produces market research findings.
    """

    def __init__(self, service: Optional[GeminiService] = None):
        """
        Initialize the ResearchAgent.

        Args:
            service: Optional GeminiService instance.
        """
        self.gemini_service: GeminiService = service or gemini_service

    def _build_prompt(self, formatted_tasks: str) -> str:
        """
        Build the prompt sent to Gemini.

        Args:
            research_task: Research task dictionary.

        Returns:
            Prompt string.
        """

        # category = research_task.get("category", "Market Research")
        # title = research_task.get("title", "")
        # description = research_task.get("description", "")
        # priority = research_task.get("priority", "medium")

        return f"""
You are an expert Business Research Analyst.

Your ONLY responsibility is to perform MARKET RESEARCH.

DO NOT perform:
- Competitor Analysis
- Risk Assessment
- Financial Analysis
- Report Writing

Analyze ONLY the research task below.

Research Tasks

Below is a JSON array containing all research tasks assigned to you.

Complete ALL of them in a single response.

Tasks:

{formatted_tasks}

CRITICAL INSTRUCTIONS

You MUST return ONLY valid JSON.

Do NOT use markdown.
Do NOT wrap the response inside ```json.
Do NOT explain your reasoning.
Do NOT add conversational text.

If you cannot complete the task, return exactly:

{{
    "summary": "",
    "market_overview": "",
    "key_findings": [],
    "opportunities": [],
    "sources": []
}}

Return JSON in exactly this format:

{{
    "summary": "Short summary",
    "market_overview": "Overall market overview",
    "key_findings": [
        "Finding 1",
        "Finding 2",
        "Finding 3"
    ],
    "opportunities": [
        "Opportunity 1",
        "Opportunity 2"
    ],
    "sources": [
        "Source 1",
        "Source 2"
    ]
}}
"""

    def _clean_json_text(self, text: str) -> str:
        """
        Remove markdown wrappers if Gemini returns them.
        """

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
        """
        Execute the research task.

        Expected Input:

        {
            "task": {
                ...
            }
        }

        Returns the standard agent contract.
        """

        if (
        not isinstance(task, dict)
        or "task" not in task
        or not isinstance(task["task"], dict)
    ):
            return {
                "agent": "research",
                "status": "error",
                "summary": "Invalid input. Expected {'task': {...}}.",
                "data": {"research": {}},
                "confidence": None,
            }

        research_task = task["task"]
        try:
            prompt = self._build_prompt(research_task)

            response = await self.gemini_service.generate_response(prompt)

            cleaned = self._clean_json_text(response)

            parsed = json.loads(cleaned)

            key_findings = parsed.get("key_findings", [])
            opportunities = parsed.get("opportunities", [])
            sources = parsed.get("sources", [])

            if not isinstance(key_findings, list):
                raise ValueError("Gemini returned an invalid key_findings format.")

            if not isinstance(opportunities, list):
                raise ValueError("Gemini returned an invalid opportunities format.")

            if not isinstance(sources, list):
                raise ValueError("Gemini returned an invalid sources format.")

            return {
                "agent": "research",
                "status": "success",
                "summary": parsed.get("summary", ""),
                "data": {
                    "research": {
                        "market_overview": parsed.get(
                            "market_overview",
                            ""
                        ),
                        "key_findings": key_findings,
                        "opportunities": opportunities,
                        "sources": sources,
                    }
                },
                "confidence": None,
            }

        except json.JSONDecodeError as e:
            logger.error("ResearchAgent JSON parsing failed: %s", e)

            return {
                "agent": "research",
                "status": "error",
                "summary": f"Failed to parse Gemini JSON output: {e}",
                "data": {"research": {}},
                "confidence": None,
            }

        except Exception as e:
            logger.error("ResearchAgent execution failed: %s", e)

            return {
                "agent": "research",
                "status": "error",
                "summary": f"ResearchAgent execution failed: {e}",
                "data": {"research": {}},
                "confidence": None,
            }