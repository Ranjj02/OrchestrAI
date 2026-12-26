import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Dict, List, Optional, Set
from urllib.parse import urlsplit

from app.database import now
from app.services.llm import RawResponse
from app.services.source_quality import KINDS, classify


class SourceRegistry:
    """
    Every web page used in one research job, numbered once, so that [3] means
    the same page in every finding and in the report.
    """

    def __init__(self, existing: List[Dict[str, Any]] | None = None):
        self.items: List[Dict[str, Any]] = existing or []
        self._by_url = {s["url"]: s for s in self.items}

    @property
    def ids(self) -> set[int]:
        return {s["n"] for s in self.items}

    def add(self, response: RawResponse) -> str:
        """Register the pages behind a search and return its text as numbered notes."""
        numbers: Dict[int, int] = {}
        for index, page in enumerate(response.web_sources):
            url = page["url"]
            if urlsplit(url).scheme not in ("http", "https"):
                continue
            source = self._by_url.get(url)
            if source is None:
                host = (urlsplit(url).hostname or "").removeprefix("www.")
                title = page["title"] or host
                if host == "vertexaisearch.cloud.google.com":
                    host = title  # unresolved redirect: the title is the site
                source = {
                    "n": len(self.items) + 1, "url": url, "title": title, "publisher": host,
                    "published": None, "retrieved_at": now(), "evidence": [], "kind": classify(host),
                }
                self.items.append(source)
                self._by_url[url] = source
            if page.get("published") and not source["published"]:
                self.set_dates({source["n"]: _iso_date(page["published"])})
            numbers[index] = source["n"]

        lines = []
        for support in response.supports:
            cited = sorted({numbers[i] for i in support["sources"] if i in numbers})
            if not cited:
                continue
            lines.append(f"- {support['text']} {''.join(f'[{n}]' for n in cited)}")
            for n in cited:
                evidence = self.items[n - 1]["evidence"]
                if len(evidence) < 5 and support["text"] not in evidence:
                    evidence.append(support["text"][:1500])

        notes = response.text
        if lines:
            notes += "\n\nStatements backed by a source:\n" + "\n".join(lines)
        return notes

    def add_files(self, parts: List[Dict[str, Any]]) -> str:
        """Register parts of the user's files, each as its own source."""
        lines = []
        for part in parts:
            source = self._by_url.get(part["key"])
            if source is None:
                source = {
                    "n": len(self.items) + 1, "url": part["key"], "title": part["title"],
                    "publisher": part["file"], "published": None, "retrieved_at": now(),
                    "evidence": [part["text"]], "kind": "file",
                }
                self.items.append(source)
                self._by_url[part["key"]] = source
            lines.append(f"[{source['n']}] {part['title']}:\n{part['text']}")
        return "From files the user supplied:\n" + "\n\n".join(lines)

    def set_dates(self, dates: Dict[int, str]) -> None:
        for n, date in dates.items():
            if n in self.ids and re.fullmatch(r"(19|20)\d\d(-\d\d){0,2}", date or ""):
                if int(date[:4]) <= now().year:
                    self.items[n - 1]["published"] = date

    def listing(self, only: Optional[Set[int]] = None) -> str:
        return "\n".join(
            f"[{s['n']}] {s['title']} ({s['publisher']}, "
            f"{KINDS[s.get('kind') or classify(s['publisher'])][1]}, "
            f"published {s['published'] or 'unknown'})"
            for s in self.items if only is None or s["n"] in only
        ) or "None. No web sources were found."


def _iso_date(value: str) -> str:
    """Search services send either 2026-05-01T... or "Fri, 01 May 2026 ..."."""
    if re.match(r"\d{4}-\d\d-\d\d", value):
        return value[:10]
    try:
        return f"{parsedate_to_datetime(value):%Y-%m-%d}"
    except ValueError:
        return ""


def is_recent(published: str | None, years: int = 2) -> bool:
    if not published:
        return False
    return int(published[:4]) >= datetime.now(timezone.utc).year - years


def clean_citations(text: str, valid: set[int]) -> str:
    """Remove citation numbers that do not belong to a real source."""

    def fix(match: re.Match) -> str:
        numbers = [int(x) for x in re.findall(r"\d+", match.group(0))]
        return "".join(f"[{n}]" for n in numbers if n in valid)

    return re.sub(r"\s*\[\d+(?:\s*,\s*\d+)*\]",
                  lambda m: (" " if m.group(0)[0].isspace() and fix(m) else "") + fix(m), text)


def cited_numbers(text: str) -> set[int]:
    return {int(n) for group in re.findall(r"\[(\d+(?:\s*,\s*\d+)*)\]", text) for n in group.split(",")}


def cited_sentences(text: str) -> List[str]:
    """The sentences that carry a citation, exactly as they are in the text."""
    parts = re.split(r"(?<=[.!?])(?<!Rs\.)(?<!No\.)(?<!vs\.)\s+(?=[^\s\[a-z])|\n+", text)
    return list(dict.fromkeys(p for p in parts if cited_numbers(p)))
