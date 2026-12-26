import asyncio
import json
from app.agents import PlannerAgent

class MockGeminiService:
    async def generate_response(self, prompt: str) -> str:
        return json.dumps({
            "summary": "Comprehensive plan for evaluating Netflix entry into gaming",
            "tasks": [
                {
                    "id": "task-1",
                    "category": "Market Research",
                    "title": "Gaming Industry Overview",
                    "description": "Analyze market size and demographic growth",
                    "priority": "high"
                },
                {
                    "id": "task-2",
                    "category": "Competitor Analysis",
                    "title": "Evaluate Rivals",
                    "description": "Analyze Sony, Microsoft Game Pass, Apple Arcade",
                    "priority": "high"
                },
                {
                    "id": "task-3",
                    "category": "Risk Assessment",
                    "title": "Technical & Operational Risks",
                    "description": "Assess game development costs and user retention challenges",
                    "priority": "medium"
                },
                {
                    "id": "task-4",
                    "category": "Financial Analysis",
                    "title": "Revenue & Cost Modeling",
                    "description": "Calculate unit economics and ROI projections",
                    "priority": "medium"
                }
            ]
        })

async def main():
    agent = PlannerAgent(service=MockGeminiService())

    # Test 1: Invalid input
    res_err = await agent.execute({})
    assert res_err["status"] == "error", "Expected error status for empty input"
    print("✅ Test 1 Passed (Invalid input correctly handled)")

    # Test 2: Valid execution & schema verification
    res_ok = await agent.execute({"query": "Should Netflix enter the gaming market?"})
    assert res_ok["agent"] == "planner", f"Expected agent 'planner', got '{res_ok.get('agent')}'"
    assert res_ok["status"] == "success", f"Expected status 'success', got '{res_ok.get('status')}'"
    assert res_ok["confidence"] is None, f"Expected confidence None, got '{res_ok.get('confidence')}'"
    assert len(res_ok["data"]["tasks"]) == 4, f"Expected 4 tasks, got {len(res_ok['data']['tasks'])}"
    
    print("✅ Test 2 Passed (Contract schema & tasks generated correctly)")
    print("\nSample Agent Output Payload:")
    print(json.dumps(res_ok, indent=2))

if __name__ == "__main__":
    asyncio.run(main())
