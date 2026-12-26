import json
import logging
from typing import Any, Dict, Optional
from app.services import GeminiService, gemini_service

logger = logging.getLogger(__name__)


from app.agents.base_agent import BaseAgent

class PlannerAgent(BaseAgent):
    """
    PlannerAgent is responsible for analyzing user queries and decomposing them
    into a structured set of research tasks (e.g., Market Research, Competitor Analysis,
    Risk Assessment, Financial Analysis) without performing the actual research.
    """

    def __init__(self, service: Optional[GeminiService] = None):
        """
        Initialize PlannerAgent with a GeminiService instance.

        Args:
            service (Optional[GeminiService]): Service instance for LLM interaction.
                Defaults to the global gemini_service singleton.
        """
        self.gemini_service: GeminiService = service or gemini_service

    def _build_prompt(self, query: str) -> str:
        """
        Construct a strict system prompt instructing Gemini to return valid JSON only.

        Args:
            query (str): User research request or topic.

        Returns:
            str: System prompt text for Gemini API.
        """
        return f"""You are an expert Strategic Research Planner AI.
Your task is to break down the user query into a structured research plan.
Identify distinct, high-level research tasks needed to evaluate the request (such as Market Research, Competitor Analysis, Risk Assessment, Financial Analysis, etc.).
Do NOT execute or perform the research tasks. Only define the plan.

CRITICAL INSTRUCTION: You MUST return ONLY a valid JSON object.

Do NOT include markdown code blocks.
Do NOT wrap the JSON inside ```json.
Do NOT include explanations.
Do NOT include commentary.
Do NOT include reasoning.

If you cannot produce valid JSON, return exactly:

{{
  "summary": "",
  "tasks": []
}}

Return the JSON with the following exact structure:
{{
  "summary": "Brief high-level strategy overview for researching this query",
  "tasks": [
    {{
  "id": "task-1",
  "agent_type": "research",
  "category": "Market Research",
  "title": "...",
  "description": "...",
  "priority": "high"
}}
  ]
}}

IMPORTANT

Each task MUST include an "agent_type" field.

Allowed values are ONLY:

- research
- competitor
- risk

Routing Rules:

Market Research -> research
Customer Demand Analysis -> research
Strategic Analysis -> research
Strategic Alignment -> research
Synergy & IP Assessment -> research
Financial Analysis -> research
Competitor Analysis -> competitor
Risk Assessment -> risk
Technical & Operational Feasibility -> risk
Operational Analysis -> risk

Never invent a new agent_type.

Always use one of:

research
competitor
risk

User Query: "{query}"
"""

    def _clean_json_text(self, text: str) -> str:
        """
        Helper method to clean raw response text and extract JSON content.

        Args:
            text (str): Raw string response from Gemini.

        Returns:
            str: Cleaned JSON string.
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
        Execute the planning agent workflow for a given input task.

        Args:
            task (dict): Input dictionary expected to contain a "query" key.
                Example: {"query": "Should Netflix enter the gaming market?"}

        Returns:
            dict: Standardized agent contract payload:
                {{
                    "agent": "planner",
                    "status": "success" | "error",
                    "summary": str,
                    "data": {{"tasks": list}},
                    "confidence": float | None
                }}
        """
        if not isinstance(task, dict) or "query" not in task or not str(task.get("query", "")).strip():
            return {
                "agent": "planner",
                "status": "error",
                "summary": "Invalid task input. 'query' string field is required.",
                "data": {"tasks": []},
                "confidence": None,
            }

        query = str(task["query"]).strip()

        try:
            prompt = self._build_prompt(query)
            response_text = await self.gemini_service.generate_response(prompt)
            cleaned_json = self._clean_json_text(response_text)

            parsed_data = json.loads(cleaned_json)

            summary = parsed_data.get(
            "summary",
            f"Research plan generated for query: {query}"
        )

            tasks = parsed_data.get("tasks", [])

            if not isinstance(tasks, list):
                raise ValueError("Gemini returned an invalid tasks format.")

            confidence = parsed_data.get("confidence", None)

            return {
                "agent": "planner",
                "status": "success",
                "summary": summary,
                "data": {
                    "tasks": tasks
                },
                "confidence": confidence,
            }

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response from Gemini: {e}")
            return {
                "agent": "planner",
                "status": "error",
                "summary": f"Failed to parse research plan JSON output: {str(e)}",
                "data": {"tasks": []},
                "confidence": None,
            }
        except Exception as e:
            logger.error(f"PlannerAgent execution error: {e}")
            return {
                "agent": "planner",
                "status": "error",
                "summary": f"PlannerAgent execution failed: {str(e)}",
                "data": {"tasks": []},
                "confidence": None,
            }
