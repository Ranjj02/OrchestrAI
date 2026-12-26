from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

# Project root, so .env is found whatever folder the server is started from
BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """
    Application settings, read from environment variables or .env.
    Every limit that bounds time, cost or retries lives here.
    """

    TITLE: str = "OrchestrAI Backend"
    VERSION: str = "2.0.0"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    # Extra origins allowed to call the API from a browser. The website itself
    # is served from the same origin and does not need to be listed.
    ALLOWED_ORIGINS: List[str] = ["http://localhost:8080"]

    # Gemini
    GEMINI_API_KEY: str = ""
    # The free plan allows far more requests a day for Flash-Lite than for Flash.
    MODEL_NAME: str = "gemini-flash-lite-latest"
    # Cheaper model for assessing, critiquing and extracting. Empty = MODEL_NAME.
    FAST_MODEL_NAME: str = ""
    # Take over while the first model is overloaded, slow or out of quota. Each
    # model has its own quota. Separated by commas; empty = no other model.
    FALLBACK_MODEL_NAMES: str = "gemini-flash-lite-latest,gemini-flash-latest"
    WEB_SEARCH_ENABLED: bool = True
    # With a key from tavily.com, Tavily does the web searches. Without one,
    # Gemini's own search is used, which many free plans do not include.
    TAVILY_API_KEY: str = ""
    SEARCH_QUERIES_PER_ROUND: int = 2  # each one costs 1 Tavily credit
    SEARCH_RESULTS_PER_QUERY: int = 5
    # Blogs, social media and upload sites, where anyone can write anything.
    # Never searched with Tavily, and hardly trusted if they turn up elsewhere.
    EXCLUDED_DOMAINS: str = (
        "linkedin.com,medium.com,quora.com,reddit.com,facebook.com,instagram.com,x.com,twitter.com,"
        "youtube.com,pinterest.com,tiktok.com,slideshare.net,scribd.com,blogspot.com,wordpress.com,"
        "substack.com,tumblr.com,issuu.com,coursehero.com,brainly.in"
    )
    SEARCH_CACHE_HOURS: int = 24
    LLM_TIMEOUT_SECONDS: float = 60
    LLM_MAX_ATTEMPTS: int = 5
    LLM_BACKOFF_SECONDS: float = 2
    LLM_MAX_CONCURRENCY: int = 4
    LLM_REQUESTS_PER_MINUTE: int = 10  # 0 = no limit
    LLM_MAX_CORRECTIONS: int = 2

    # Limits for one research job
    MAX_PLAN_TASKS: int = 6
    MAX_PLAN_REVISIONS: int = 1
    MAX_PARALLEL_TASKS: int = 3
    MAX_SEARCH_ROUNDS: int = 2
    TASK_MAX_ATTEMPTS: int = 2
    TASK_TIMEOUT_SECONDS: float = 300
    MAX_GAP_ROUNDS: int = 1
    MAX_GAP_TASKS: int = 2
    MAX_REPORT_REVISIONS: int = 1
    JOB_TIMEOUT_SECONDS: float = 1200
    JOB_MAX_CALLS: int = 60
    JOB_MAX_TOKENS: int = 600_000

    # Files that users add
    MAX_FILE_MB: int = 10
    MAX_FILES_PER_USER: int = 20
    MAX_FILES_PER_JOB: int = 5
    MAX_FILE_PAGES: int = 200
    MAX_FILE_ROWS: int = 5000
    MAX_FILE_CHARS: int = 300_000
    FILE_PARTS_PER_TASK: int = 8  # how much of the files one agent reads

    # Background worker
    RUN_WORKER: bool = True  # False = run "python -m app.worker" separately
    WORKER_CONCURRENCY: int = 2
    WORKER_POLL_SECONDS: float = 1
    JOB_LEASE_SECONDS: float = 60
    JOB_MAX_RUNS: int = 3

    # MongoDB
    MONGODB_URI: str = "mongodb://localhost:27017"
    DATABASE_NAME: str = "orchestrai"
    REPORT_RETENTION_DAYS: int = 0  # 0 = keep forever

    # Accounts
    ALLOW_REGISTRATION: bool = True
    COOKIE_SECURE: bool = False  # set to true when served over HTTPS
    SESSION_DAYS: int = 14
    RESEARCH_DAILY_LIMIT: int = 20
    MAX_ACTIVE_JOBS_PER_USER: int = 3

    # Prometheus metrics at /api/metrics, only when a token is set
    METRICS_TOKEN: str = ""

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()
