import asyncio
from datetime import timedelta

import pytest
from bson import ObjectId
from google.genai import errors

from app.config import settings
from app.database import db
from app.jobs import store
from app.worker import Worker
from tests.fake_llm import FINDINGS, REPORT, TASKS


def api_error(code):
    return errors.APIError(code, {"error": {"code": code, "message": "boom", "status": "X"}})


def by_title(job):
    return {t["title"]: t for t in job["tasks"]}


async def test_complete_run(research, llm):
    job = await research()
    assert job["status"] == "completed"
    assert [t["status"] for t in job["tasks"]] == ["completed"] * 3
    # Made-up source numbers are removed everywhere
    assert job["report"]["executive_summary"] == "Yes, expand [1]."
    assert job["report"]["why"] == "Demand is growing [1]."
    assert job["tasks"][0]["output"]["findings"][0]["source_ids"] == [1]
    # Only real web links are kept, once each
    assert [s["url"] for s in job["sources"]] == ["https://example.com/coffee"]
    assert job["sources"][0]["published"] == "2026-05"
    assert job["sources"][0]["evidence"] == ["Demand is growing"]
    assert job["evidence"]["indicators"][0]["value"] == 50
    assert job["usage"]["total_tokens"] > 0 and job["duration_ms"] >= 0
    assert job["industry"] == "Coffee"
    assert "user_id" not in job and "lease_owner" not in job


async def test_independent_tasks_run_together_and_dependent_ones_wait(research, llm):
    llm.delay = 0.03
    job = await research()
    tasks = by_title(job)
    assert llm.most_active >= 2
    assert tasks["Rivals"]["started_at"] < tasks["Demand"]["finished_at"]
    assert tasks["Risks"]["started_at"] >= tasks["Demand"]["finished_at"]
    # ...and get the result they waited for
    risk_searches = [p for k, p in llm.prompts if k == "search" and "List the risks" in p]
    assert "Demand is growing" in risk_searches[0]


async def test_parallel_limit(research, llm, monkeypatch):
    monkeypatch.setattr(settings, "MAX_PARALLEL_TASKS", 1)
    llm.delay = 0.01
    await research()
    assert llm.most_active == 1


async def test_critic_has_the_plan_revised(research, llm):
    llm.replies["PlanReview"] = {"approved": True, "missing": ["Financial feasibility"]}
    money = {"id": "d", "agent_type": "financial", "title": "Money", "description": "Costs"}
    llm.replies["Plan"] = [
        {"summary": "First", "tasks": TASKS}, {"summary": "Second", "tasks": [*TASKS, money]},
    ]
    job = await research()
    assert "Money" in by_title(job)
    assert job["plan_problems"] == ["Missing: Financial feasibility"]


async def test_gap_creates_an_extra_task_once(research, llm):
    llm.replies["GapAnalysis"] = {
        "sufficient": False, "gaps": ["Costs unknown"],
        "contradictions": [{"description": "Growth figures differ"}],
        "new_tasks": [{"agent_type": "financial", "title": "Feasibility",
                       "description": "Check costs", "depends_on": ["t1", "nonsense"]}],
    }
    job = await research()
    extra = by_title(job)["Feasibility"]
    assert (extra["origin"], extra["status"], extra["depends_on"]) == ("gap", "completed", ["t1"])
    assert llm.seen["GapAnalysis"] == 1
    assert job["contradictions"][0]["description"] == "Growth figures differ"


async def test_agent_searches_again_when_evidence_is_thin(research, llm):
    llm.replies["RiskOutput"] = [
        {**FINDINGS, "enough_evidence": False, "next_search": "rent levels in Indore"}, FINDINGS,
    ]
    job = await research()
    assert by_title(job)["Risks"]["output"]["searches"] == 2
    assert any("rent levels in Indore" in p for k, p in llm.prompts if k == "search")


async def test_one_failed_task_gives_a_partial_report(research, llm, client, work):
    llm.replies["CompetitorOutput"] = "not json"
    job = await research()
    assert job["status"] == "partial"
    assert by_title(job)["Rivals"]["status"] == "failed"
    assert by_title(job)["Rivals"]["attempts"] == settings.TASK_MAX_ATTEMPTS
    assert "Rivals" in job["report"]["missing_work"][0]

    # Retrying runs only what failed
    llm.replies["CompetitorOutput"] = FINDINGS
    before = llm.seen["ResearchOutput"]
    assert (await client.post(f"/research/{job['id']}/retry")).status_code == 202
    await work()
    job = (await client.get(f"/research/{job['id']}")).json()
    assert job["status"] == "completed" and job["report"]["missing_work"] == []
    assert llm.seen["ResearchOutput"] == before


async def test_invalid_output_is_sent_back_for_correction(research, llm):
    llm.replies["ReportOutput"] = [{"executive_summary": " "}, REPORT]
    assert (await research())["status"] == "completed"
    retry = [p for k, p in llm.prompts if k == "ReportOutput"][1]
    assert "recommendation: Field required" in retry


async def test_temporary_gemini_errors_are_retried(research, llm):
    llm.replies["Plan"] = [api_error(503), api_error(429), {"summary": "P", "tasks": TASKS}]
    assert (await research())["status"] == "completed"
    assert llm.seen["Plan"] == 3


async def test_bad_key_stops_at_once_with_a_clear_message(research, llm):
    llm.replies["Assessment"] = api_error(403)
    job = await research()
    assert job["status"] == "failed" and "API key" in job["error"]
    assert llm.seen["Assessment"] == 1


async def test_without_web_search_findings_are_unverified(research, llm):
    llm.replies["search"] = api_error(429)
    job = await research()
    assert job["status"] == "completed" and job["sources"] == []
    assert all(not f["source_ids"] for t in job["tasks"] for f in t["output"]["findings"])
    assert job["report"]["executive_summary"] == "Yes, expand."


async def test_all_tasks_failing_fails_the_job(research, llm):
    for kind in ("ResearchOutput", "CompetitorOutput", "RiskOutput"):
        llm.replies[kind] = "nope"
    job = await research()
    assert job["status"] == "failed" and "report" not in job


async def test_budget_leaves_room_for_the_report(research, llm, monkeypatch):
    monkeypatch.setattr(settings, "JOB_MAX_CALLS", 10)
    job = await research()
    assert job["status"] == "partial" and job["usage"]["calls"] <= 10


async def test_slow_tasks_are_cut_off(research, llm, monkeypatch):
    monkeypatch.setattr(settings, "JOB_TIMEOUT_SECONDS", 2)

    async def send(prompt, model, search, real=llm._send):
        if search and "Map the rivals" in prompt:
            await asyncio.sleep(30)
        return await real(prompt, model, search)

    monkeypatch.setattr(llm, "_send", send)
    job = await research()
    assert job["status"] == "partial"
    assert by_title(job)["Rivals"]["error"] == "Ran out of time."


async def test_report_is_revised_after_review(research, llm):
    llm.replies["ReportReview"] = [
        {"approved": False, "issues": ["Say how much it costs"]}, {"approved": True},
    ]
    job = await research()
    assert llm.seen["ReportOutput"] == 2 and job["report"]["reviewer_issues"] == []


async def test_vague_question_asks_then_continues(client, research, work, llm):
    llm.replies["Assessment"] = {"verdict": "needs_clarification", "questions": ["Which market?"]}
    job = await research("Research the market")
    assert job["status"] == "needs_clarification" and job["questions"] == ["Which market?"]
    await client.post(f"/research/{job['id']}/clarify", json={"answer": "Coffee in India"})
    await work()  # still "needs_clarification" from the model, but it may ask only once
    job = (await client.get(f"/research/{job['id']}")).json()
    assert job["status"] == "completed" and "Coffee in India" in job["query"]


async def test_plan_approval_and_feedback(client, research, work, llm):
    job = await research(review_plan=True)
    assert job["status"] == "awaiting_approval" and job["tasks"] == []
    url = f"/research/{job['id']}"
    await client.post(f"{url}/plan", json={"approved": False, "feedback": "Look at rents"})
    await work()
    assert (await client.get(url)).json()["status"] == "awaiting_approval"
    assert "Look at rents" in [p for k, p in llm.prompts if k == "Plan"][-1]
    await client.post(f"{url}/plan", json={"approved": True})
    await work()
    assert (await client.get(url)).json()["status"] == "completed"


async def test_earlier_reports_are_remembered(research, llm):
    await research("Should Starbucks expand in Jaipur?")
    job = await research("Should Starbucks expand in Indore?")
    assert [m["query"] for m in job["memory"]] == ["Should Starbucks expand in Jaipur?"]


@pytest.mark.parametrize("graceful", [True, False])
async def test_interrupted_job_resumes_where_it_stopped(client, work, llm, monkeypatch, graceful):
    reached = asyncio.Event()

    async def send(prompt, model, search, real=llm._send):
        if search and "List the risks" in prompt:
            reached.set()
            await asyncio.sleep(30)
        return await real(prompt, model, search)

    monkeypatch.setattr(llm, "_send", send)
    job_id = (await client.post("/research", json={"query": "Should we expand?"})).json()["id"]
    running = asyncio.create_task(Worker(llm).process(await store.claim("old"), "old"))
    await asyncio.wait_for(reached.wait(), 10)
    while (await client.get(f"/research/{job_id}")).json()["tasks"][1]["status"] != "completed":
        await asyncio.sleep(0.01)
    if graceful:
        running.cancel()
        await asyncio.gather(running, return_exceptions=True)
    else:  # the process is gone: nobody renews the lease
        with monkeypatch.context() as m:
            m.setattr(store, "save", None)
            running.cancel()
            await asyncio.gather(running, return_exceptions=True)
        await db["research_jobs"].update_one(
            {"_id": ObjectId(job_id)}, {"$set": {"lease_expires": store.now() - timedelta(seconds=1)}}
        )
    monkeypatch.undo()
    done_before = llm.seen["ResearchOutput"], llm.seen["Plan"]
    await work()
    job = (await client.get(f"/research/{job_id}")).json()
    assert job["status"] == "completed"
    assert (llm.seen["ResearchOutput"], llm.seen["Plan"]) == done_before


async def test_old_worker_cannot_overwrite(client):
    await client.post("/research", json={"query": "Should we expand?"})
    job = await store.claim("old")
    await db["research_jobs"].update_one({"_id": job["_id"]}, {"$set": {"lease_owner": "new"}})
    with pytest.raises(store.LeaseLost):
        await store.save(job["_id"], "old", {"status": "failed"})


async def test_cancel_while_running(client, llm):
    llm.delay = 20
    job_id = (await client.post("/research", json={"query": "Should we expand?"})).json()["id"]
    running = asyncio.create_task(Worker(llm).process(await store.claim("w"), "w"))
    await asyncio.sleep(0.1)
    await client.post(f"/research/{job_id}/cancel")
    await asyncio.wait_for(running, 10)
    assert (await client.get(f"/research/{job_id}")).json()["status"] == "cancelled"
