"""
Checks the database, the Gemini key and web search, using your real .env.

    python run.py check
"""
import asyncio

from pydantic import BaseModel

from app.config import settings
from app.database import db
from app.services.llm import GeminiLLM, LLMError, Usage
from app.services.tavily import SearchUnavailable


class Ping(BaseModel):
    ok: bool


async def main() -> int:
    failed = 0
    try:
        await db.ping()
        print("OK    MongoDB")
    except Exception as exc:
        failed = 1
        print(f"FAIL  MongoDB: {str(exc)[:300]}")
        print("      Atlas: allow your IP address under Network Access. Local: start MongoDB.")
    finally:
        await db.close()

    llm = GeminiLLM()
    try:
        await llm.structured("Set ok to true.", Ping, "check", Usage())
        print(f"OK    Gemini ({settings.MODEL_NAME})")
    except LLMError as exc:
        print(f"FAIL  Gemini: {exc}")
        return 1
    if settings.WEB_SEARCH_ENABLED and settings.TAVILY_API_KEY:
        try:
            pages = await llm.tavily.search(["coffee shop market size India"])
            print(f"OK    Web search with Tavily ({len(pages)} pages)")
        except SearchUnavailable as exc:
            print(f"FAIL  Web search with Tavily: {exc}")
            return 1
    elif settings.WEB_SEARCH_ENABLED:
        try:
            reply = await llm.call(
                "Search the web for today's top business headline.", "check", Usage(), search=True
            )
            await llm._resolve_links(reply)
            if reply.web_sources:
                print(f"OK    Web search ({len(reply.web_sources)} sources, "
                      f"for example {reply.web_sources[0]['url'][:80]})")
            else:
                print("WARN  Web search answered without sources")
        except LLMError as exc:
            print(f"WARN  Web search: {exc}")
            print("      Add a free TAVILY_API_KEY from https://tavily.com to .env to get real sources.")
    return failed


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
