import asyncio
import time
from types import SimpleNamespace

import pytest
from google.genai import errors

from app.agents.planner_agent import tidy_tasks
from app.agents.specialists import scenario_metrics
from app.config import settings
from app.database import _client_options
from app.schemas.agents import TaskSpec
from app.services.evidence import evidence_score
from app.services.llm import GeminiLLM, RateLimiter, _json_part
from app.services.sources import clean_citations


def spec(id, *depends_on):
    return TaskSpec(id=id, agent_type="risk", title=id, description=id, depends_on=depends_on)


def test_dependencies_can_never_form_a_cycle():
    tasks = tidy_tasks([spec("a", "b"), spec("b", "a"), spec("c", "c", "ghost")], 5, "t", set())
    assert [(t.id, t.depends_on) for t in tasks] == [("t1", []), ("t2", ["t1"]), ("t3", [])]


@pytest.mark.parametrize("text, expected", [
    ("Growing [1].", "Growing [1]."),
    ("Growing [1, 9].", "Growing [1]."),
    ("Growing [9].", "Growing."),
    ("Growing[1][9]", "Growing[1]"),
    ("In [2025] sales", "In sales"),
])
def test_clean_citations(text, expected):
    assert clean_citations(text, {1, 2}) == expected


def test_json_is_found_inside_markdown():
    assert _json_part('```json\n{"a": {"b": 1}}\n```') == '{"a": {"b": 1}}'


def test_scenario_metrics():
    base = {"upfront_investment": 100, "annual_revenue": 80, "annual_cost": 60}
    assert scenario_metrics(base) == {
        "annual_revenue": 80, "annual_cost": 60,
        "annual_profit": 20, "margin_percent": 25.0, "payback_years": 5.0}
    assert scenario_metrics({**base, "annual_cost": 90})["payback_years"] is None
    assert scenario_metrics({**base, "annual_revenue": 0})["margin_percent"] is None


def test_evidence_score_without_evidence():
    assert evidence_score([], [], [], None)["score"] < 10


def test_atlas_gets_a_certificate_store():
    assert "tlsCAFile" in _client_options("mongodb+srv://u:p@cluster.example.net")
    assert "tlsCAFile" not in _client_options("mongodb://localhost:27017")


async def test_rate_limiter(monkeypatch):
    waits = []

    async def sleep(seconds):
        waits.append(seconds)
        clock[0] += seconds

    clock = [time.monotonic()]
    monkeypatch.setattr("app.services.llm.time.monotonic", lambda: clock[0])
    monkeypatch.setattr("app.services.llm.asyncio.sleep", sleep)
    limiter = RateLimiter(2)
    for _ in range(3):
        await limiter.wait()
    assert len(waits) == 1 and 59 < waits[0] < 61


def test_waits_as_long_as_gemini_says():
    body = {"error": {"code": 429, "message": "slow", "details": [{"retryDelay": "17s"}]}}
    assert GeminiLLM._delay(errors.APIError(429, body), 0) == 17


async def test_timeouts_are_retried(monkeypatch):
    from app.services.llm import LLMError, Usage

    monkeypatch.setattr(settings, "LLM_TIMEOUT_SECONDS", 0.01)
    llm, usage = GeminiLLM(), Usage()
    monkeypatch.setattr(llm, "_send", lambda *a: asyncio.sleep(1))
    with pytest.raises(LLMError, match="too long"):
        await llm.call("x", "test", usage)
    assert usage.calls == settings.LLM_MAX_ATTEMPTS


async def test_reading_a_real_gemini_reply(monkeypatch):
    """Uses the SDK's own types, so that a change in them is noticed."""
    from google.genai import types

    monkeypatch.setattr(settings, "GEMINI_API_KEY", "x")
    reply = types.GenerateContentResponse.model_validate({
        "candidates": [{
            "content": {"role": "model", "parts": [{"text": "Demand grows."}]},
            "groundingMetadata": {
                "groundingChunks": [{"web": {"uri": "https://a.example/x", "title": "a.example"}}],
                "groundingSupports": [
                    {"segment": {"text": "Demand grows."}, "groundingChunkIndices": [0]}],
            },
        }],
        "usageMetadata": {
            "promptTokenCount": 7, "candidatesTokenCount": 3, "thoughtsTokenCount": 2},
    })
    sent = {}

    async def generate_content(**kwargs):
        sent.update(kwargs)
        return reply

    llm = GeminiLLM()
    llm._client = SimpleNamespace(
        aio=SimpleNamespace(models=SimpleNamespace(generate_content=generate_content)))
    result = await llm._send("q", "m", search=True)
    assert sent["config"].tools[0].google_search is not None
    assert (result.text, result.input_tokens, result.output_tokens) == ("Demand grows.", 7, 5)
    assert result.web_sources == [{"url": "https://a.example/x", "title": "a.example"}]
    assert result.supports == [{"text": "Demand grows.", "sources": [0]}]


async def test_an_overloaded_model_is_replaced(monkeypatch):
    from app.services.llm import RawResponse, Usage

    monkeypatch.setattr(settings, "MODEL_NAME", "busy")
    monkeypatch.setattr(settings, "FALLBACK_MODEL_NAMES", "spare")
    used = []

    async def send(prompt, model, search):
        used.append(model)
        if model == "busy":
            raise errors.APIError(503, {"error": {"code": 503, "message": "busy"}})
        return RawResponse("ok")

    llm = GeminiLLM()
    monkeypatch.setattr(llm, "_send", send)
    assert (await llm.call("x", "test", Usage())).text == "ok"
    assert used == ["busy", "spare"]


async def test_a_used_up_model_is_skipped_by_everyone(monkeypatch):
    from app.services.llm import LLMError, RawResponse, Usage

    monkeypatch.setattr(settings, "MODEL_NAME", "empty")
    monkeypatch.setattr(settings, "FALLBACK_MODEL_NAMES", "spare")
    used, spare_works = [], True

    async def send(prompt, model, search):
        used.append(model)
        if model == "empty" or not spare_works:
            raise errors.APIError(429, {"error": {"code": 429, "details": [{"retryDelay": "77606s"}]}})
        return RawResponse("ok")

    llm = GeminiLLM()
    monkeypatch.setattr(llm, "_send", send)
    await llm.call("x", "one", Usage())
    await llm.call("x", "two", Usage())
    assert used == ["empty", "spare", "spare"]
    spare_works = False  # with nothing left it says so, instead of waiting for hours
    with pytest.raises(LLMError, match="quota is used up"):
        await llm.call("x", "three", Usage())


async def test_missing_search_quota_is_not_retried(monkeypatch):
    from app.services.llm import LLMError, Usage

    async def send(*args):
        raise errors.APIError(429, {"error": {"code": 429, "message": "quota"}})

    llm, usage = GeminiLLM(), Usage()
    monkeypatch.setattr(llm, "_send", send)
    with pytest.raises(LLMError):
        await llm.call("x", "test", usage, search=True)
    assert usage.calls == 1
