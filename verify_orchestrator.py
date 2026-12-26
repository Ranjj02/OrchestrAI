import asyncio
import json

from app.orchestrator import Orchestrator


async def main():
    orchestrator = Orchestrator()

    result = await orchestrator.execute(
        "Should Netflix enter the gaming market?"
    )

    print("\n===== Orchestrator Output =====\n")
    print(json.dumps(result, indent=4))


if __name__ == "__main__":
    asyncio.run(main())