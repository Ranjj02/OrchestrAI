import json

import httpx
import pytest

from app.config import settings
from app.services.tavily import SearchUnavailable, Tavily
from tests.fake_llm import FINDINGS


def page(n, **extra):
    return {"url": f"https://site{n}.example/a", "title": f"Page {n}",
            "content": f"Fact\n  {n}", "score": 0.9, **extra}


def fake(handler):
    return Tavily(httpx.MockTransport(handler))


@pytest.fixture(autouse=True)
def key(monkeypatch):
    monkeypatch.setattr(settings, "TAVILY_API_KEY", "tvly-test")


async def test_request_and_result():
    sent = []

    def handler(request):
        sent.append(request)
        return httpx.Response(200, json={"results": [page(1), page(2, published_date="2026-05-01")]})

    pages = await fake(handler).search(["a" * 500, "b"])
    assert sent[0].headers["authorization"] == "Bearer tvly-test"
    assert len(json.loads(sent[0].content)["query"]) == 380
    assert [(p["url"], p["content"]) for p in pages] == [
        ("https://site1.example/a", "Fact 1"), ("https://site2.example/a", "Fact 2")]


@pytest.mark.parametrize("code, calls, message", [
    (401, 1, "TAVILY_API_KEY"), (432, 1, "used up"), (400, 1, "rejected"),
    (429, 3, "rate limit"), (500, 3, "error 500"),
])
async def test_errors(code, calls, message):
    count = []

    def handler(request):
        count.append(1)
        return httpx.Response(code, json={"detail": {"error": "x"}})

    with pytest.raises(SearchUnavailable, match=message):
        await fake(handler).search(["q"])
    assert len(count) == calls


async def test_one_failed_query_keeps_the_other():
    def handler(request):
        if b"bad" in request.content:
            return httpx.Response(400)
        return httpx.Response(200, json={"results": [page(1)]})

    assert len(await fake(handler).search(["bad", "good"])) == 1


async def test_report_uses_tavily_sources(research, llm):
    asked = []

    def handler(request):
        asked.append(json.loads(request.content)["query"])
        return httpx.Response(200, json={"results": [
            page(1, published_date="Fri, 01 May 2026 10:00:00 GMT"), page(2, url="javascript:x")]})

    llm.tavily = fake(handler)
    llm.replies["SearchQueries"] = {"queries": ["one", "two", "three"]}
    llm.replies["RiskOutput"] = [
        {**FINDINGS, "enough_evidence": False, "next_search": "rents in Indore"}, FINDINGS]
    job = await research()
    assert job["status"] == "completed"
    assert [(s["url"], s["evidence"]) for s in job["sources"]] == [
        ("https://site1.example/a", ["Fact 1"])]
    assert job["sources"][0]["published"].startswith("2026-05")
    assert "three" not in asked and "rents in Indore" in asked
    assert job["usage"]["searches"] == len(asked) == 7
    assert llm.seen["search"] == 0  # Gemini's own search is not needed
    notes = [p for k, p in llm.prompts if k == "ResearchOutput"][0]
    assert "Fact 1 [1]" in notes


async def test_falls_back_when_tavily_is_used_up(research, llm):
    count = []

    def handler(request):
        count.append(1)
        return httpx.Response(432)

    llm.tavily = fake(handler)
    llm.replies["SearchQueries"] = {"queries": ["one"]}
    job = await research()
    assert job["status"] == "completed" and job["sources"][0]["url"] == "https://example.com/coffee"
    assert len(count) <= 2  # the two parallel tasks; the later one knows already
