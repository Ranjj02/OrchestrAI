import json
import logging
import time
from contextvars import ContextVar
from uuid import uuid4

from prometheus_client import Counter, Histogram

from app.config import settings

request_id_var: ContextVar[str] = ContextVar("request_id", default="")
job_id_var: ContextVar[str] = ContextVar("job_id", default="")
task_id_var: ContextVar[str] = ContextVar("task_id", default="")

HTTP_SECONDS = Histogram(
    "orchestrai_http_request_seconds", "HTTP latency", ["method", "route", "status"]
)
JOBS = Counter("orchestrai_jobs_total", "Finished research jobs", ["status"])
TASKS = Counter("orchestrai_tasks_total", "Finished agent tasks", ["agent", "status"])
TASK_SECONDS = Histogram(
    "orchestrai_task_seconds", "Agent task duration", ["agent"],
    buckets=(1, 5, 10, 30, 60, 120, 300, 600),
)
LLM_CALLS = Counter("orchestrai_llm_calls_total", "Gemini calls", ["agent", "outcome"])
LLM_TOKENS = Counter("orchestrai_llm_tokens_total", "Gemini tokens", ["direction"])


class JsonFormatter(logging.Formatter):
    """One JSON object per line, tagged with the request and job it belongs to."""

    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "time": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for key, var in (
            ("request_id", request_id_var), ("job_id", job_id_var), ("task_id", task_id_var),
        ):
            if var.get():
                entry[key] = var.get()
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry, ensure_ascii=False)


def configure_logging() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger("app")
    root.handlers = [handler]
    root.setLevel(settings.LOG_LEVEL)
    root.propagate = False


class RequestMiddleware:
    """
    Request id, latency metric, security headers, and a same-origin check on
    writes. Plain ASGI so that it does not buffer the live progress stream.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope["headers"]}
        request_id = uuid4().hex[:16]
        token = request_id_var.set(request_id)
        started = time.perf_counter()
        status = 500

        async def send_with_headers(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                extra = {
                    "X-Request-ID": request_id,
                    "X-Content-Type-Options": "nosniff",
                    "X-Frame-Options": "DENY",
                    "Referrer-Policy": "strict-origin-when-cross-origin",
                }
                if settings.COOKIE_SECURE:
                    extra["Strict-Transport-Security"] = "max-age=31536000"
                if scope["path"].startswith("/api"):
                    extra["Cache-Control"] = "no-store"
                message["headers"] = [
                    *message.get("headers", []),
                    *((k.encode(), v.encode()) for k, v in extra.items()),
                ]
            await send(message)

        try:
            if not self._same_origin(scope, headers):
                await send_with_headers({
                    "type": "http.response.start", "status": 403,
                    "headers": [(b"content-type", b"application/json")],
                })
                await send({"type": "http.response.body",
                            "body": b'{"detail":"Cross-origin request refused."}'})
                return
            await self.app(scope, receive, send_with_headers)
        finally:
            route = getattr(scope.get("route"), "path", "other")
            HTTP_SECONDS.labels(scope["method"], route, status).observe(
                time.perf_counter() - started
            )
            request_id_var.reset(token)

    @staticmethod
    def _same_origin(scope, headers) -> bool:
        origin = headers.get("origin")
        if scope["method"] in ("GET", "HEAD", "OPTIONS") or not origin:
            return True
        return origin in settings.ALLOWED_ORIGINS or origin.split("://")[-1] == headers.get("host")
