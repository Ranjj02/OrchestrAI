import logging
from typing import Any, Dict

from app.agents import (
    PlannerAgent,
    ResearchAgent,
    CompetitorAgent,
    RiskAgent,
    ReportAgent,
)

logger = logging.getLogger(__name__)


class Orchestrator:
    """
    Coordinates all agents to answer a business research query.
    """

    def __init__(self):
        self.planner = PlannerAgent()
        self.research = ResearchAgent()
        self.competitor = CompetitorAgent()
        self.risk = RiskAgent()
        self.report = ReportAgent()

        # Exact mappings
        self.agent_registry = {
        "research": self.research,
        "competitor": self.competitor,
        "risk": self.risk,
    }

    # def _route_task(self, category: str):
    #     """
    #     Route planner-generated tasks to the appropriate agent.

    #     First attempts an exact registry lookup.
    #     If that fails, falls back to keyword matching.

    #     This design allows the Planner to use descriptive
    #     category names while keeping routing flexible.
    #     """

    #     # Exact match
    #     agent = self.agent_registry.get(category)
    #     if agent:
    #         return agent

    #     category = category.lower()

    #     if "market" in category:
    #         return self.research

    #     if "competitor" in category:
    #         return self.competitor

    #     if "risk" in category:
    #         return self.risk

    #     if "financial" in category:
    #         logger.info(
    #             "Financial Analysis task detected but no FinancialAgent is implemented yet."
    #         )
    #         return None

    #     if "strategic" in category:
    #         return self.research

    #     if "technical" in category:
    #         return self.risk

    #     if "operational" in category:
    #         return self.risk

    #     if "synergy" in category:
    #         return self.research

    #     if "ip" in category:
    #         return self.research

    #     return None

    async def execute(self, query: str) -> Dict[str, Any]:
        """
        Execute the complete multi-agent workflow.
        """

        planner_result = await self.planner.execute(
            {"query": query}
        )

        if planner_result["status"] != "success":
            return planner_result

        tasks = planner_result["data"].get("tasks", [])

        research_outputs = []
        competitor_outputs = []
        risk_outputs = []

        for task in tasks:

            agent_type = task.get("agent_type")

            agent = self.agent_registry.get(agent_type)

            if agent is None:
                logger.warning(
                    "No agent registered for category: %s",
                    agent_type,
                )
                continue

                

            result = await agent.execute({"task": task})

            if isinstance(agent, ResearchAgent):
                research_outputs.append(result)

            elif isinstance(agent, CompetitorAgent):
                competitor_outputs.append(result)

            elif isinstance(agent, RiskAgent):
                risk_outputs.append(result)
                            

        report_result = await self.report.execute(
    {
        "planner": planner_result,
        "research": research_outputs,
        "competitor": competitor_outputs,
        "risk": risk_outputs,
    }
)

        return {
    "query": query,
    "planner": planner_result,
    "research": research_outputs,
    "competitor": competitor_outputs,
    "risk": risk_outputs,
    "report": report_result,
}