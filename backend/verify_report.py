import asyncio
import json

from app.agents import ReportAgent


async def main():
    agent = ReportAgent()

    result = await agent.execute(
        {
            "planner": {
                "summary": "Research plan created.",
                "tasks": [
                    {
                        "category": "Market Research",
                        "title": "Gaming Market"
                    },
                    {
                        "category": "Competitor Analysis",
                        "title": "Gaming Competitors"
                    },
                    {
                        "category": "Risk Assessment",
                        "title": "Expansion Risks"
                    }
                ]
            },
            "research": {
                "summary": "Gaming market is growing rapidly.",
                "market_overview": "The global gaming market exceeds $200B.",
                "key_findings": [
                    "Mobile gaming dominates.",
                    "Subscription gaming continues to grow."
                ],
                "opportunities": [
                    "Leverage Netflix IP.",
                    "Cloud gaming expansion."
                ],
                "sources": [
                    "Newzoo",
                    "PwC"
                ]
            },
            "competitor": {
                "summary": "Strong competition exists.",
                "competitors": [
                    {
                        "name": "Xbox Game Pass",
                        "market_position": "Leader"
                    },
                    {
                        "name": "Apple Arcade",
                        "market_position": "Mobile Leader"
                    }
                ]
            },
            "risk": {
                "summary": "Several risks identified.",
                "risks": [
                    {
                        "category": "Financial",
                        "impact": "High"
                    },
                    {
                        "category": "Operational",
                        "impact": "Medium"
                    }
                ]
            }
        }
    )

    print("\n===== Report Agent Output =====\n")
    print(json.dumps(result, indent=4))


if __name__ == "__main__":
    asyncio.run(main())