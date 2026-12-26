"""Web search with Tavily (https://tavily.com), for real sources without paid Gemini."""
import asyncio
import logging
from typing import Any, Dict, List
from urllib.parse import urlsplit

import httpx

from app.config import settings
from app.services.source_quality import classify, excluded_domains

logger = logging.getLogger(__name__)

URL = "https://api.tavily.com/search"
MAX_QUERY = 380  # characters
MAX_EXCERPT = 1500


def _unwanted(url: str) -> bool:
    return classify(urlsplit(url).hostname or "") == "social"


class SearchUnavailable(Exception):
    """`pause`: seconds before it is worth trying again."""

    def __init__(self, message: str, pause: float):
        super().__init__(message)
        self.pause = pause


class Tavily:
    def __init__(self, transport: httpx.AsyncBaseTransport | None = None):
        self._transport = transport  # replaced in tests

    async def search(self, queries: List[str]) -> List[Dict[str, Any]]:
        """Pages for all queries, each page once: url, title, content, published."""
        async with httpx.AsyncClient(transport=self._transport, timeout=30) as client:
            found = await asyncio.gather(
                *(self._one(client, q) for q in queries), return_exceptions=True
            )
        failures = [f for f in found if isinstance(f, BaseException)]
        for failure in failures:
            if not isinstance(failure, SearchUnavailable):
                raise failure
        if len(failures) == len(found):
            raise failures[0]

        pages: Dict[str, Dict[str, Any]] = {}
        for results in found:
            if isinstance(results, BaseException):
                logger.warning("One of the searches failed: %s", results)
                continue
            for item in results:
                url, content = item.get("url"), " ".join((item.get("content") or "").split())
                if url and content and url not in pages and not _unwanted(url):
                    pages[url] = {
                        "url": url,
                        "title": item.get("title") or "",
                        "content": content[:MAX_EXCERPT],
                        "published": item.get("published_date"),
                    }
        return list(pages.values())

    async def _one(self, client: httpx.AsyncClient, query: str) -> List[Dict[str, Any]]:
        error = SearchUnavailable("Tavily did not answer.", 60)
        for attempt in range(3):
            if attempt:
                await asyncio.sleep(settings.LLM_BACKOFF_SECONDS * 2 ** attempt)
            try:
                reply = await client.post(
                    URL,
                    headers={"Authorization": f"Bearer {settings.TAVILY_API_KEY}"},
                    json={"query": query[:MAX_QUERY], "search_depth": "basic",
                          "max_results": settings.SEARCH_RESULTS_PER_QUERY,
                          "exclude_domains": excluded_domains()},
                )
            except httpx.TransportError:
                error = SearchUnavailable("Could not reach Tavily.", 60)
                continue
            if reply.status_code == 200:
                try:
                    return reply.json().get("results") or []
                except (ValueError, AttributeError):
                    error = SearchUnavailable("Tavily sent an unreadable answer.", 60)
                    continue
            if reply.status_code in (401, 403):
                raise SearchUnavailable("Tavily refused the key. Check TAVILY_API_KEY.", 600)
            if reply.status_code in (432, 433):
                raise SearchUnavailable("The Tavily plan's credits are used up.", 3600)
            if reply.status_code == 429:
                error = SearchUnavailable("Tavily's rate limit was reached.", 60)
            elif reply.status_code >= 500:
                error = SearchUnavailable(f"Tavily error {reply.status_code}.", 60)
            else:
                raise SearchUnavailable(f"Tavily rejected the search ({reply.status_code}).", 0)
        raise error
