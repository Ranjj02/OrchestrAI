import asyncio
import json

from app.agents import CompetitorAgent


async def main():
    agent = CompetitorAgent()

    result = await agent.execute(
        {
            "task": {
                "category": "Competitor Analysis",
                "title": "Subscription Gaming Competitors",
                "description": "Analyze major competitors Netflix would face if it enters the gaming market.",
                "priority": "high"
            }
        }
    )

    print("\n===== Competitor Agent Output =====\n")
    print(json.dumps(result, indent=4))


if __name__ == "__main__":
    asyncio.run(main())