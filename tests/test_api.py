import json
from datetime import datetime, timedelta

from bson import ObjectId

from app.config import settings
from app.database import db, now
from app.jobs import store
from tests.conftest import PASSWORD, browser, sign_up


async def test_everything_needs_a_login(database, llm):
    async with browser() as anonymous:
        for method, path in [
            ("GET", "/research"), ("POST", "/research"), ("GET", "/analytics"), ("GET", "/auth/me"),
            *((m, f"/research/{ObjectId()}{p}") for m, p in [
                ("GET", ""), ("GET", "/events"), ("GET", "/pdf"), ("DELETE", ""), ("POST", "/ask"),
                ("POST", "/retry"), ("POST", "/cancel"), ("POST", "/plan"), ("POST", "/clarify"),
            ]),
        ]:
            reply = await anonymous.request(method, path)
            assert reply.status_code == 401, (method, path)
        assert (await anonymous.get("/health")).status_code == 200


async def test_users_cannot_reach_each_others_reports(client, research):
    job = await research()
    url = f"/research/{job['id']}"
    async with browser() as other:
        await sign_up(other, "ben@example.com")
        for method, path, body in [
            ("GET", "", None), ("GET", "/events", None), ("GET", "/pdf", None),
            ("DELETE", "", None), ("POST", "/ask", {"question": "Why so?"}),
            ("POST", "/retry", None), ("POST", "/cancel", None),
            ("POST", "/plan", {"approved": True}), ("POST", "/clarify", {"answer": "Yes"}),
        ]:
            reply = await other.request(method, url + path, json=body)
            assert reply.status_code == 404, (method, path)
        assert (await other.get("/research")).json()["total"] == 0
        assert (await other.get("/analytics")).json()["total"] == 0
    assert (await client.get(url)).status_code == 200


async def test_login_logout_and_password_change(client):
    async with browser() as second:
        login = {"email": "ANA@example.com ", "password": PASSWORD}
        assert (await second.post("/auth/login", json=login)).status_code == 200
        reply = await client.post("/auth/password", json={
            "current_password": PASSWORD, "new_password": "another long one"})
        assert reply.status_code == 204
        assert (await client.get("/auth/me")).status_code == 200
        assert (await second.get("/auth/me")).status_code == 401  # signed out elsewhere
        assert (await second.post("/auth/login", json=login)).status_code == 401
    await client.post("/auth/logout")
    assert (await client.get("/auth/me")).status_code == 401


async def test_secrets_are_not_stored_in_plain_text(client):
    user, session = await db["users"].find_one(), await db["sessions"].find_one()
    assert PASSWORD not in user["password"]
    assert client.cookies["orchestrai_session"] != session["_id"]
    reply = await client.post("/auth/login", json={"email": "ana@example.com", "password": PASSWORD})
    assert "HttpOnly" in reply.headers["set-cookie"] and "SameSite=lax" in reply.headers["set-cookie"]


async def test_password_guessing_is_limited(client):
    async with browser() as attacker:
        codes = [
            (await attacker.post("/auth/login", json={
                "email": "ana@example.com", "password": "wrong password"})).status_code
            for _ in range(11)
        ]
    assert codes == [401] * 10 + [429]


async def test_other_websites_cannot_write(client):
    evil = {"Origin": "https://evil.example"}
    assert (await client.post("/auth/logout", headers=evil)).status_code == 403
    assert (await client.post("/auth/logout", headers={"Origin": "http://test"})).status_code == 204


async def test_same_request_starts_one_job(client):
    first = (await client.post("/research", json={"query": "Should we expand?"})).json()
    assert (await client.post("/research", json={"query": "Should  we expand?"})).json() == first
    key = {"Idempotency-Key": "abc"}
    second = await client.post("/research", json={"query": "Another question"}, headers=key)
    third = await client.post("/research", json={"query": "Another question!"}, headers=key)
    assert second.json()["id"] == third.json()["id"] != first["id"]


async def test_limits(client, monkeypatch):
    for n in range(settings.MAX_ACTIVE_JOBS_PER_USER):
        assert (await client.post("/research", json={"query": f"Question {n}"})).status_code == 202
    assert (await client.post("/research", json={"query": "One more"})).status_code == 429
    await db["research_jobs"].update_many({}, {"$set": {"status": "failed"}})
    monkeypatch.setattr(settings, "RESEARCH_DAILY_LIMIT", settings.MAX_ACTIVE_JOBS_PER_USER)
    assert "daily" in (await client.post("/research", json={"query": "One more"})).json()["detail"]
    assert (await client.post("/research", json={"query": "a"})).status_code == 422


async def test_list_pages_filters_and_search(client, research):
    for n in range(3):
        await research(f"Question number {n}")
    page = (await client.get("/research?page=2&page_size=2")).json()
    assert page["total"] == 3 and [i["query"] for i in page["items"]] == ["Question number 0"]
    assert (await client.get("/research?search=NUMBER 1")).json()["total"] == 1
    assert (await client.get("/research?search=.*")).json()["total"] == 0  # not a pattern
    assert (await client.get("/research?status=reports")).json()["total"] == 3
    assert (await client.get("/research?status=failed")).json()["total"] == 0


async def test_live_progress(client, research):
    job = await research()
    reply = await client.get(f"/research/{job['id']}/events")
    assert reply.headers["content-type"].startswith("text/event-stream")
    snapshot = json.loads(reply.text.removeprefix("data: "))
    assert snapshot["status"] == "completed" and len(snapshot["tasks"]) == 3
    assert "output" not in snapshot["tasks"][0]


async def test_ask_pdf_analytics_delete(client, research, llm):
    llm.replies["ReportOutput"] = {
        "executive_summary": "Costs < ₹5 & more <b>[1]", "recommendation": "Go"}
    job = await research()
    url = f"/research/{job['id']}"

    answer = await client.post(f"{url}/ask", json={"question": "Why expand?"})
    assert answer.json()["answer"] == "Because of demand [1]."
    assert (await client.get(url)).json()["followups"][0]["question"] == "Why expand?"

    pdf = await client.get(f"{url}/pdf")
    assert pdf.content.startswith(b"%PDF") and ".pdf" in pdf.headers["content-disposition"]

    figures = (await client.get("/analytics")).json()
    assert figures["success_rate"] == 100 and figures["total_tokens"] > 0
    assert {a["name"]: a["runs"] for a in figures["agents"]} == {
        "competitor": 1, "research": 1, "risk": 1}

    assert (await client.delete(url)).status_code == 204
    assert (await client.get(url)).status_code == 404
    assert await db["agent_tasks"].count_documents({}) == 0
    assert await db["sources"].count_documents({}) == 0


async def test_analytics_without_any_research(client):
    assert (await client.get("/analytics")).json()["success_rate"] is None


async def test_first_account_gets_the_old_reports(database, llm):
    await db["research_history"].insert_many([
        {"query": "Old one", "status": "completed", "timestamp": datetime(2026, 8, 1),
         "result": {"report": {"data": {"executive_summary": "Old", "recommendation": "Wait"}}}},
        {"query": "Broken", "status": "failed", "timestamp": datetime(2026, 8, 2), "error": "x"},
    ])
    async with browser() as first, browser() as second:
        await sign_up(first, "first@example.com")
        await sign_up(second, "second@example.com")
        items = (await first.get("/research")).json()["items"]
        assert [(i["query"], i["status"]) for i in items] == [
            ("Broken", "failed"), ("Old one", "completed")]
        assert (await first.get(f"/research/{items[1]['id']}/pdf")).status_code == 200
        assert (await second.get("/research")).json()["total"] == 0
    assert await db["research_history"].count_documents({}) == 2


async def test_old_reports_are_deleted_only_when_asked(research, monkeypatch):
    await research()
    await db["research_jobs"].update_many({}, {"$set": {"updated_at": now() - timedelta(days=40)}})
    assert await store.delete_expired() == 0
    monkeypatch.setattr(settings, "REPORT_RETENTION_DAYS", 30)
    assert await store.delete_expired() == 1


async def test_metrics_are_private(client, monkeypatch):
    assert (await client.get("/metrics")).status_code == 404
    monkeypatch.setattr(settings, "METRICS_TOKEN", "secret")
    reply = await client.get("/metrics", headers={"Authorization": "Bearer secret"})
    assert "orchestrai_http_request_seconds" in reply.text
