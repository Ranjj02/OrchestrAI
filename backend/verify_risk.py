import asyncio
import json

from app.agents import RiskAgent


async def main():
    agent = RiskAgent()

    result = await agent.execute(
        {
            "task": {
                "category": "Risk Assessment",
                "title": "Netflix Gaming Expansion Risks",
                "description": "Identify the strategic, operational, financial, and regulatory risks Netflix may face when expanding into the gaming industry.",
                "priority": "high"
            }
        }
    )

    print("\n===== Risk Agent Output =====\n")
    print(json.dumps(result, indent=4))


if __name__ == "__main__":
    asyncio.run(main())