import asyncio
import os
from uuid import uuid4

os.environ["MONGODB_URI"] = os.getenv("TEST_MONGODB_URI", "mongodb://localhost:27017")
os.environ["DATABASE_NAME"] = f"orchestrai_test_{uuid4().hex[:8]}"  # never the real one
os.environ["GEMINI_API_KEY"] = "test"
os.environ["TAVILY_API_KEY"] = ""
os.environ["RUN_WORKER"] = "false"

import httpx
import pytest
from pymongo.errors import PyMongoError

from app.config import settings
from app.database import db, ensure_indexes
from app.jobs import store
from app.main import app
from app.worker import Worker
from tests.fake_llm import FakeLLM

PASSWORD = "correct horse battery"


@pytest.fixture(autouse=True)
def quick(monkeypatch):
    monkeypatch.setattr(settings, "LLM_BACKOFF_SECONDS", 0.001)
    monkeypatch.setattr(settings, "LLM_REQUESTS_PER_MINUTE", 0)


@pytest.fixture
async def database():
    try:
        await db.ping()
    except PyMongoError:
        await db.close()
        if os.getenv("CI"):
            raise
        pytest.skip("MongoDB is not running")
    await ensure_indexes()
    yield db
    await db.client.drop_database(settings.DATABASE_NAME)
    await db.close()


@pytest.fixture
def llm(quick):
    fake = FakeLLM()
    app.state.llm = fake
    return fake


def browser() -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test/api")


async def sign_up(client: httpx.AsyncClient, email: str) -> None:
    reply = await client.post("/auth/register", json={"email": email, "password": PASSWORD})
    assert reply.status_code == 201, reply.text


@pytest.fixture
async def client(database, llm):
    async with browser() as c:
        await sign_up(c, "ana@example.com")
        yield c


@pytest.fixture
def work(llm):
    """Process every queued job, like the background worker does."""

    async def run():
        worker = Worker(llm)
        while job := await store.claim("w"):
            await asyncio.wait_for(worker.process(job, "w"), 30)

    return run


@pytest.fixture
def research(client, work):
    """Submit a question, process it, and return the job as the API shows it."""

    async def run(query="Should Starbucks expand in Tier-2 India?", **body):
        reply = await client.post("/research", json={"query": query, **body})
        assert reply.status_code == 202, reply.text
        await work()
        return (await client.get(f"/research/{reply.json()['id']}")).json()

    return run
