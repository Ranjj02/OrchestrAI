import asyncio
import json

from app.agents import ResearchAgent


async def main():
    agent = ResearchAgent()

    result = await agent.execute(
        {
    "tasks": [
        {
            "category": "Market Research",
            "title": "Global Gaming Market",
            "description": "Analyze the global gaming market and growth trends.",
            "priority": "high"
        },
        {
            "category": "Customer Demand Analysis",
            "title": "Subscriber Demand",
            "description": "Analyze whether Netflix subscribers are interested in gaming.",
            "priority": "high"
        },
        {
            "category": "Financial Analysis",
            "title": "Revenue Potential",
            "description": "Identify financial opportunities related to gaming.",
            "priority": "medium"
        }
    ]
}
    )

    print("\n===== Research Agent Output =====\n")
    print(json.dumps(result, indent=4))


if __name__ == "__main__":
    asyncio.run(main())