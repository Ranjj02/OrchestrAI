"""How far a kind of source can be trusted, judged by who publishes it."""
from typing import Dict

from app.config import settings

# kind: (trust from 0 to 1, how it is described)
KINDS: Dict[str, tuple[float, str]] = {
    "official": (1.0, "official or academic"),
    "file": (0.9, "the user's own file"),
    "news": (0.9, "established news or research firm"),
    "web": (0.5, "other website"),
    "social": (0.1, "blog or social media post"),
}
_OFFICIAL = {
    "worldbank.org", "imf.org", "oecd.org", "who.int", "un.org", "wto.org", "europa.eu", "ibef.org",
    "rbi.org.in", "sebi.gov.in", "nseindia.com", "bseindia.com", "sec.gov",
}
_OFFICIAL_PARTS = {"gov", "gob", "gouv", "nic", "edu", "ac", "mil"}
_NEWS = {
    "reuters.com", "bloomberg.com", "bbc.com", "bbc.co.uk", "ft.com", "wsj.com", "economist.com",
    "apnews.com", "cnbc.com", "nytimes.com", "theguardian.com", "forbes.com", "fortune.com",
    "businessinsider.com", "techcrunch.com", "nikkei.com", "aljazeera.com",
    "economictimes.com", "indiatimes.com", "livemint.com", "business-standard.com",
    "thehindu.com", "thehindubusinessline.com", "indianexpress.com", "financialexpress.com",
    "hindustantimes.com", "ndtv.com", "ndtvprofit.com", "moneycontrol.com", "cnbctv18.com",
    "businesstoday.in", "indiatoday.in", "theprint.in", "inc42.com", "entrackr.com", "yourstory.com",
    "mckinsey.com", "bcg.com", "bain.com", "deloitte.com", "pwc.com", "pwc.in", "kpmg.com", "ey.com",
    "statista.com", "nielseniq.com", "euromonitor.com", "crisil.com", "icra.in", "careratings.com",
}


def _in(host: str, domains) -> bool:
    return any(host == d or host.endswith("." + d) for d in domains)


def excluded_domains() -> list[str]:
    return [d.strip().lower() for d in settings.EXCLUDED_DOMAINS.split(",") if d.strip()]


def classify(host: str) -> str:
    host = host.lower().removeprefix("www.")
    if _in(host, excluded_domains()):
        return "social"
    # rbi.gov.in and ox.ac.uk, but not gov.example.com
    if _in(host, _OFFICIAL) or _OFFICIAL_PARTS & set(host.split(".")[-2:]):
        return "official"
    return "news" if _in(host, _NEWS) else "web"


def trust(source: dict) -> float:
    return KINDS[source.get("kind") or classify(source["publisher"])][0]
