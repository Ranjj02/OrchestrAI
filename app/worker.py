"""
Takes research jobs from the queue. Runs inside the API process by default, or
on its own with "python -m app.worker" when RUN_WORKER=false.
"""
import asyncio
import logging
import signal
import time
from typing import Any, Dict
from uuid import uuid4

from pymongo.errors import PyMongoError

from app.config import settings
from app.database import db, ensure_indexes, now
from app.jobs import store
from app.observability import JOBS, configure_logging, job_id_var
from app.orchestrator import JobFailed, Orchestrator
from app.services.llm import GeminiLLM

logger = logging.getLogger(__name__)


class Worker:
    def __init__(self, llm: GeminiLLM):
        self.llm = llm
        self.owner = uuid4().hex
        self._loops: list[asyncio.Task] = []

    def start(self) -> None:
        self._loops = [asyncio.create_task(self._housekeeping())] + [
            asyncio.create_task(self._loop(f"{self.owner}:{n}"))
            for n in range(settings.WORKER_CONCURRENCY)
        ]

    async def stop(self) -> None:
        for loop in self._loops:
            loop.cancel()
        await asyncio.gather(*self._loops, return_exceptions=True)

    async def _housekeeping(self) -> None:
        indexed = False
        while True:
            try:
                if not indexed:
                    await ensure_indexes()
                    indexed = True
                removed = await store.delete_expired()
                if removed:
                    logger.info("Deleted %d expired reports", removed)
            except PyMongoError as exc:
                logger.error("MongoDB is not available: %s", str(exc)[:300])
            await asyncio.sleep(3600 if indexed else 10)

    async def _loop(self, owner: str) -> None:
        pause = settings.WORKER_POLL_SECONDS
        while True:
            try:
                job = await store.claim(owner)
                pause = settings.WORKER_POLL_SECONDS
                if job:
                    await self.process(job, owner)
                    continue
            except PyMongoError as exc:
                pause = min(pause * 2, 30)
                logger.warning("Queue unavailable, next try in %.0fs: %s", pause, str(exc)[:200])
            except Exception:
                logger.exception("Worker loop error")
            await asyncio.sleep(pause)

    async def process(self, job: Dict[str, Any], owner: str) -> None:
        token = job_id_var.set(str(job["_id"]))
        work = asyncio.create_task(self._run(job, owner))
        watch = asyncio.create_task(self._watch(job, owner))
        try:
            await asyncio.wait({work, watch}, return_when=asyncio.FIRST_COMPLETED)
            if work.done():
                return work.result()
            work.cancel()
            await asyncio.gather(work, return_exceptions=True)
            if watch.exception() is None:  # it ends normally only on a cancel request
                await self._finish(job, owner, store.CANCELLED, "Cancelled")
        except asyncio.CancelledError:
            # The server is shutting down: hand the job back at once
            work.cancel()
            await asyncio.gather(work, return_exceptions=True)
            try:
                await store.save(
                    job["_id"], owner, {"status": store.QUEUED, "runs": max(job["runs"] - 1, 0)},
                    "Paused because the server stopped", release=True,
                )
            except (PyMongoError, store.LeaseLost):
                pass
            raise
        except store.LeaseLost:
            logger.warning("Lost the job to another worker, or it was deleted")
        finally:
            watch.cancel()
            await asyncio.gather(watch, return_exceptions=True)
            job_id_var.reset(token)

    async def _watch(self, job: Dict[str, Any], owner: str) -> None:
        """Keep the lease alive. Returns when the user cancels."""
        renewed = time.monotonic()
        while True:
            await asyncio.sleep(min(2, settings.JOB_LEASE_SECONDS / 4))
            try:
                if await store.renew(job["_id"], owner):
                    return
                renewed = time.monotonic()
            except PyMongoError:
                if time.monotonic() - renewed > settings.JOB_LEASE_SECONDS:
                    raise store.LeaseLost

    async def _run(self, job: Dict[str, Any], owner: str) -> None:
        try:
            if job["runs"] > settings.JOB_MAX_RUNS:
                raise JobFailed("The research was interrupted too many times.")
            status = await Orchestrator(self.llm, job, owner).run()
            if status in store.FINISHED:
                JOBS.labels(status).inc()
            logger.info("Job ended as %s", status)
        except JobFailed as exc:
            await self._finish(job, owner, store.FAILED, str(exc))
        except (store.LeaseLost, PyMongoError):
            raise  # nothing can be saved; the lease expires and the job resumes
        except Exception:
            logger.exception("Job crashed")
            await self._finish(job, owner, store.FAILED, "Something went wrong on our side.")

    @staticmethod
    async def _finish(job: Dict[str, Any], owner: str, status: str, message: str) -> None:
        JOBS.labels(status).inc()
        logger.info("Job ended as %s: %s", status, message)
        await store.save(
            job["_id"], owner,
            {"status": status, "stage": "done", "finished_at": now(),
             "error": message if status == store.FAILED else None},
            message, release=True,
        )


async def main() -> None:
    configure_logging()
    worker = Worker(GeminiLLM())
    worker.start()
    stop = asyncio.Event()
    for name in ("SIGINT", "SIGTERM"):
        try:
            asyncio.get_running_loop().add_signal_handler(getattr(signal, name), stop.set)
        except NotImplementedError:  # Windows: Ctrl+C raises KeyboardInterrupt instead
            pass
    try:
        await stop.wait()
    finally:
        await worker.stop()
        await db.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
