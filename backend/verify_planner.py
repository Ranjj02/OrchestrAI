import asyncio
import json

from app.agents import PlannerAgent


async def main():
    planner = PlannerAgent()

    result = await planner.execute(
        {
            "query": "Should Netflix enter the gaming market?"
        }
    )

    print("\n===== Planner Agent Output =====\n")
    print(json.dumps(result, indent=4))


if __name__ == "__main__":
    asyncio.run(main())