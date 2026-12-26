"""
Runs one research job:

    assess -> plan <-> critic -> [user approval] -> tasks in parallel -> check facts
           -> look for gaps -> extra tasks -> check facts -> report <-> critic
           -> check the finished text

Every step is saved. A job that is interrupted continues after the last
finished step. Every loop has a limit in the settings.
"""
import asyncio
import logging
import time
from typing import Any, Dict, List

from pymongo.errors import PyMongoError

from app.agents import SPECIALISTS, CriticAgent, FactChecker, PlannerAgent, QueryAssessor, ReportAgent
from app.agents.planner_agent import tidy_tasks
from app.config import settings
from app.database import now
from app.jobs import store
from app.observability import TASK_SECONDS, TASKS, task_id_var
from app.schemas.agents import Plan
from app.services.evidence import evidence_score, usable
from app.services.files import FileLibrary
from app.services.llm import BudgetExceeded, GeminiLLM, LLMConfigError, LLMError, Usage
from app.services.sources import SourceRegistry, cited_numbers, cited_sentences, clean_citations

logger = logging.getLogger(__name__)

SECTIONS = (
    "executive_summary", "market_analysis", "competitor_landscape",
    "financial_analysis", "risk_analysis", "recommendation",
    "headline", "why", "reason_for", "reason_against", "next_step",
)


class JobFailed(Exception):
    """Ends the job with a message for the user."""


class Orchestrator:
    def __init__(self, llm: GeminiLLM, job: Dict[str, Any], owner: str):
        self.llm = llm
        self.job = job
        self.owner = owner
        self.usage = Usage.from_dict(job.get("usage"))
        self.critic = CriticAgent(llm)
        self.tasks: List[Dict[str, Any]] = []
        self.sources = SourceRegistry()
        self.files = FileLibrary([])
        self.started = time.monotonic()
        # Working time so far, without the time spent waiting for the user
        self.earlier_ms = job.get("duration_ms", 0)

    async def run(self) -> str:
        """Run until the job is finished or needs the user. Returns its status."""
        try:
            async with asyncio.timeout(settings.JOB_TIMEOUT_SECONDS):
                return await self._run()
        except TimeoutError:
            raise JobFailed("The research took too long. Retry to continue where it stopped.")
        except LLMError as exc:
            raise JobFailed(str(exc)) from exc

    async def _run(self) -> str:
        self.sources = SourceRegistry(await store.get_sources(self.job["_id"]))
        self.files = FileLibrary(await store.get_files(self.job))

        if not self.job.get("assessed") and not await self._assess():
            return store.NEEDS_CLARIFICATION
        if not self.job.get("plan") or self.job.get("plan_feedback"):
            await self._make_plan()
        if self.job["review_plan"] and not self.job["plan_approved"]:
            await self._save(
                "Waiting for you to approve the plan", release=True,
                status=store.AWAITING_APPROVAL, stage="approval",
            )
            return store.AWAITING_APPROVAL

        await store.add_tasks(self.job, self.job["plan"]["tasks"], "plan")
        if self.job.get("gap_tasks"):  # saved just before an interruption
            await store.add_tasks(self.job, self.job["gap_tasks"], "gap")
        self.tasks = await store.get_tasks(self.job["_id"])
        await self._save("Agents started working", stage="researching")
        await self._run_tasks()
        await self._check_facts()

        while self.job["gap_rounds"] < settings.MAX_GAP_ROUNDS:
            if not await self._investigate_gaps():
                break

        if not self._completed():
            errors = {t["error"] for t in self.tasks if t["error"]}
            raise JobFailed("Every research task failed. " + " ".join(sorted(errors)))
        return await self._report()

    @property
    def question(self) -> str:
        """The question, with what the user told us about themselves."""
        parts = [self.job["query"]]
        if self.job.get("options"):
            parts.append("Options to compare: " + ", ".join(self.job["options"]))
        if self.job.get("profile"):
            details = "; ".join(f"{k}: {v}" for k, v in self.job["profile"].items())
            parts.append(
                "About the business of the person asking. Use it only if the question is about their "
                f"own business (\"we\", \"our\", \"my\"), otherwise ignore it: {details}"
            )
        if self.files.names:
            parts.append("The person supplied these files, which the team can read: " + self.files.overview())
        return "\n".join(parts)

    async def _save(self, event: str | None = None, release: bool = False, **fields) -> None:
        self.job.update(fields)
        elapsed = round((time.monotonic() - self.started) * 1000)
        await store.save(
            self.job["_id"], self.owner,
            {**fields, "usage": self.usage.to_dict(), "duration_ms": self.earlier_ms + elapsed},
            event, release,
        )

    # --- before the research ---------------------------------------------

    async def _assess(self) -> bool:
        await self._save("Checking that the question is clear", stage="assessing")
        clarified = bool(self.job.get("clarification"))
        result = await QueryAssessor(self.llm).assess(self.question, clarified, self.usage)
        if result.verdict == "needs_clarification":
            await self._save(
                "The question needs more detail", release=True,
                status=store.NEEDS_CLARIFICATION, stage="clarification",
                questions=result.questions,
            )
            return False
        await self._save(
            assessed=True, assumptions=result.assumptions, industry=result.industry[:40] or "Other",
            options=result.options,
        )
        return True

    async def _make_plan(self) -> None:
        query, assumptions = self.question, self.job["assumptions"]
        await self._save("Planning the research", stage="planning")
        planner = PlannerAgent(self.llm)
        try:
            memory = await store.related_reports(self.job)
        except PyMongoError:
            logger.warning("Could not look up earlier reports", exc_info=True)
            memory = []
        if memory:
            await self._save(
                f"Found {len(memory)} earlier report(s) on this topic",
                memory=[{k: m[k] for k in ("job_id", "query", "date")} for m in memory],
            )

        feedback = self.job.get("plan_feedback")
        previous = Plan.model_validate(self.job["plan"]) if feedback else None
        plan = await planner.plan(
            query, assumptions, memory, self.usage, previous,
            [f"The user asked for this change: {feedback}"] if feedback else None,
        )

        problems: List[str] = []
        for _ in range(settings.MAX_PLAN_REVISIONS):
            try:
                review = await self.critic.review_plan(query, plan, self.usage)
            except (LLMConfigError, BudgetExceeded):
                raise
            except LLMError as exc:
                await self._save(f"The plan could not be reviewed: {exc}")
                break
            if review.approved:
                await self._save("The critic approved the plan")
                break
            problems = review.problems
            await self._save("The critic asked for changes: " + "; ".join(problems)[:400])
            asked = problems + ([f"Keep what the user asked for: {feedback}"] if feedback else [])
            plan = await planner.plan(query, assumptions, memory, self.usage, plan, asked)
            await self._save("The plan was revised")

        await self._save(
            f"The plan has {len(plan.tasks)} tasks",
            plan=plan.model_dump(), plan_problems=problems, plan_feedback=None,
        )

    # --- the research ------------------------------------------------------

    def _completed(self) -> List[Dict[str, Any]]:
        return [t for t in self.tasks if t["status"] == "completed"]

    def _results(self, ids: List[str] | None = None) -> List[Dict[str, Any]]:
        return [
            {"task_id": t["task_id"], "agent": t["agent"], "title": t["title"], **usable(t["output"])}
            for t in self._completed() if ids is None or t["task_id"] in ids
        ]

    async def _run_tasks(self) -> None:
        """
        Run every unfinished task. A task starts once the tasks it depends on
        have ended, even if they failed: some context is better than none.
        """
        for task in self.tasks:
            if task["status"] == "running":  # was interrupted
                await store.save_task(task, status="pending")
        by_id = {t["task_id"]: t for t in self.tasks}
        waiting = [t for t in self.tasks if t["status"] == "pending"]
        running: Dict[asyncio.Task, Dict[str, Any]] = {}
        # Leave the last part of the time for writing the report
        deadline = self.started + settings.JOB_TIMEOUT_SECONDS * 0.7
        try:
            while waiting or running:
                for task in list(waiting):
                    if len(running) >= settings.MAX_PARALLEL_TASKS:
                        break
                    if all(by_id[d]["status"] in ("completed", "failed")
                           for d in task["depends_on"] if d in by_id):
                        waiting.remove(task)
                        running[asyncio.create_task(self._run_task(task))] = task
                done, _ = await asyncio.wait(
                    running, timeout=max(deadline - time.monotonic(), 0),
                    return_when=asyncio.FIRST_COMPLETED,
                )
                if not done:
                    late = [*running.values(), *waiting]
                    await self._stop(running)
                    for task in late:
                        await store.save_task(
                            task, status="failed", error="Ran out of time.", finished_at=now()
                        )
                    await self._save("Time is running out, writing the report with what we have")
                    return
                for finished in done:
                    running.pop(finished)
                    finished.result()  # raises only for errors that end the job
                await self._save()
        finally:
            await self._stop(running)

    @staticmethod
    async def _stop(running: Dict[asyncio.Task, Any]) -> None:
        for handle in running:
            handle.cancel()
        await asyncio.gather(*running, return_exceptions=True)
        running.clear()

    async def _run_task(self, task: Dict[str, Any]) -> None:
        task_id_var.set(task["task_id"])
        agent = SPECIALISTS[task["agent"]](self.llm)
        begun = time.monotonic()
        await store.save_task(task, status="running", started_at=now(), error=None)
        await self._save(f"{task['agent'].capitalize()} agent started: {task['title']}")

        error = ""
        for attempt in range(1, settings.TASK_MAX_ATTEMPTS + 1):
            await store.save_task(task, attempts=attempt)
            try:
                async with asyncio.timeout(settings.TASK_TIMEOUT_SECONDS):
                    output = await agent.run(
                        self.question, task, self._results(task["depends_on"]),
                        self.sources, self.usage, self._cache_scope, self.files,
                    )
                await store.save_sources(self.job, self.sources.items)
                await self._end_task(task, begun, "completed", output=output)
                return
            except (LLMConfigError, PyMongoError, store.LeaseLost):
                raise
            except BudgetExceeded as exc:
                error = str(exc)
                break
            except TimeoutError:
                error = "The task took too long."
            except LLMError as exc:
                error = str(exc)
            except Exception:
                logger.exception("Task %s crashed", task["task_id"])
                error = "The agent failed unexpectedly."
            logger.warning("Task %s, attempt %d failed: %s", task["task_id"], attempt, error)
        await self._end_task(task, begun, "failed", error=error)

    async def _end_task(self, task: Dict[str, Any], begun: float, status: str, **fields) -> None:
        seconds = time.monotonic() - begun
        await store.save_task(
            task, status=status, finished_at=now(), duration_ms=round(seconds * 1000), **fields
        )
        TASKS.labels(task["agent"], status).inc()
        TASK_SECONDS.labels(task["agent"]).observe(seconds)
        note = f" ({fields['error']})" if status == "failed" else ""
        await self._save(f"{task['agent'].capitalize()} agent {status}: {task['title']}{note}")

    @property
    def _cache_scope(self) -> str:
        # Checking a report again must search again
        again = f":{self.job['_id']}" if self.job.get("previous_id") else ""
        return self.job["user_id"] + again

    def _findings(self) -> List[Dict[str, Any]]:
        return [f for t in self._completed() for f in t["output"]["findings"]]

    async def _check_facts(self) -> None:
        """
        Remove citations that do not support their claim. A claim that loses
        all of them is rejected and never reaches the report.
        """
        tasks = [t for t in self._completed() if not t["output"].get("fact_checked")]
        findings = [f for t in tasks for f in t["output"]["findings"] if f["source_ids"]]
        if not findings:
            return
        await self._save("Checking facts against their sources", stage="checking_facts")
        try:
            checks = await FactChecker(self.llm).check(
                [{"id": i, "claim": f["claim"], "source_ids": f["source_ids"]}
                 for i, f in enumerate(findings)],
                self.sources.items, self.usage,
            )
        except LLMConfigError:
            raise
        except LLMError as exc:
            await self._save(f"The fact check was skipped: {exc}")
            return
        for i, finding in enumerate(findings):
            if i not in checks:
                continue
            finding["checked"] = True
            finding["source_ids"] = [n for n in finding["source_ids"] if n in checks[i]["supported_by"]]
            if not finding["source_ids"]:
                finding["rejected"] = checks[i]["problem"] or "The source does not support this."
        for task in tasks:
            await store.save_task(task, output={**task["output"], "fact_checked": True})
        rejected = sum(1 for f in findings if f.get("rejected"))
        checked = sum(1 for f in findings if f.get("checked"))
        claims = f"{checked} claim{'' if checked == 1 else 's'}"
        await self._save(
            f"The fact checker checked {claims} and removed {rejected} without real support"
            if rejected else f"The fact checker checked {claims} and removed none"
        )

    async def _investigate_gaps(self) -> bool:
        """Ask the critic what is missing and run extra tasks. False = nothing to add."""
        if not self._completed():
            return False
        await self._save("Looking for gaps and contradictions", stage="checking_gaps")
        rounds = self.job["gap_rounds"] + 1
        try:
            analysis = await self.critic.find_gaps(
                self.question, self._results(), self._missing(), self.usage
            )
        except LLMConfigError:
            raise
        except LLMError as exc:
            await self._save(f"The gap check was skipped: {exc}", gap_rounds=rounds)
            return False

        new = [] if analysis.sufficient else [
            t.model_dump() for t in tidy_tasks(
                analysis.new_tasks, settings.MAX_GAP_TASKS, f"g{rounds}-",
                {t["task_id"] for t in self.tasks},
            )
        ]
        # The tasks are saved together with the round, so that an interruption
        # here neither loses them nor repeats the analysis
        await self._save(
            ("Gaps found, adding: " + "; ".join(t["title"] for t in new))
            if new else "No further research needed",
            gap_rounds=rounds, gaps=analysis.gaps,
            contradictions=[c.model_dump() for c in analysis.contradictions],
            gap_tasks=[*self.job.get("gap_tasks", []), *new],
        )
        if not new:
            return False
        await store.add_tasks(self.job, self.job["gap_tasks"], "gap")
        known = {t["_id"] for t in self.tasks}
        self.tasks += [t for t in await store.get_tasks(self.job["_id"]) if t["_id"] not in known]
        await self._save(stage="researching")
        await self._run_tasks()
        await self._check_facts()
        return True

    # --- the report --------------------------------------------------------

    def _missing(self) -> List[str]:
        return [
            f"{t['agent'].capitalize()}: {t['title']} ({t['error']})"
            for t in self.tasks if t["status"] == "failed"
        ]

    async def _check_report(self, report: Dict[str, Any]) -> None:
        """The writer can also misplace a citation, so check the finished text as well."""
        rows = (report.get("comparison") or {}).get("rows", [])
        options = (report.get("comparison") or {}).get("options", [])
        cited = [(report, k, s, s) for k in SECTIONS for s in cited_sentences(report[k])]
        cited += [
            (row["values"], i, value, f"{options[i]}, {row['criterion']}: {value}")
            for row in rows for i, value in enumerate(row["values"]) if cited_numbers(value)
        ]
        if not cited:
            return
        await self._save("Checking the finished report against its sources")
        try:
            checks = await FactChecker(self.llm).check(
                [{"id": i, "claim": clean_citations(claim, set()), "source_ids": sorted(cited_numbers(claim))}
                 for i, (*_, claim) in enumerate(cited)],
                self.sources.items, self.usage,
            )
        except LLMConfigError:
            raise
        except LLMError as exc:
            await self._save(f"The final check was skipped: {exc}")
            return
        removed = 0
        for i, (place, key, text, _) in enumerate(cited):
            if i in checks:
                fixed = clean_citations(text, set(checks[i]["supported_by"]))
                removed += len(cited_numbers(text) - cited_numbers(fixed))
                place[key] = place[key].replace(text, fixed)
        if removed:
            await self._save(
                f"The fact checker removed {removed} citation{'' if removed == 1 else 's'} "
                "that did not support the sentence"
            )

    async def _report(self) -> str:
        await self._save("Writing the report", stage="reporting")
        agent = ReportAgent(self.llm)
        query, results, missing = self.question, self._results(), self._missing()
        # The writer may cite only what supports a finding. Otherwise it attaches
        # sources that no agent used, and that nobody checked.
        citable = {n for f in self._findings() for n in f["source_ids"]}
        listing = self.sources.listing(citable)
        rejected = [f for f in self._findings() if f.get("rejected")]
        earlier = await store.earlier_report(self.job)

        async def write(previous=None, issues=None) -> Dict[str, Any]:
            report = (await agent.write(
                query, self.job["assumptions"], results, missing, self.job["contradictions"],
                listing, self.usage, previous, issues,
                self.job.get("options"), [f["claim"] for f in rejected], earlier,
            )).model_dump()
            for section in SECTIONS:
                report[section] = clean_citations(report[section], citable)
            for row in (report.get("comparison") or {}).get("rows", []):
                row["values"] = [clean_citations(v, citable) for v in row["values"]]
            if not earlier:
                report["what_changed"] = []
            return report

        report = await write()
        review = None
        for revision in range(settings.MAX_REPORT_REVISIONS + 1):
            await self._save("Reviewing the report", stage="reviewing")
            try:
                review = await self.critic.review_report(query, report, results, listing, self.usage)
                if review.approved or revision == settings.MAX_REPORT_REVISIONS:
                    break
                await self._save("The reviewer asked for changes: " + "; ".join(review.issues)[:400])
                report = await write(report, review.issues or ["Answer the question directly."])
                review = None  # belongs to the previous version
            except LLMConfigError:
                raise
            except LLMError as exc:  # a finished report is worth more than its review
                await self._save(f"The review was cut short: {exc}")
                break

        await self._check_report(report)

        # Written by code, so that a failed task can never go unmentioned
        report["missing_work"] = missing
        report["rejected_claims"] = [{"claim": f["claim"], "problem": f["rejected"]} for f in rejected]
        report["reviewer_issues"] = review.issues if review else []
        status = store.PARTIAL if missing else store.COMPLETED
        await self._save(
            "The report is ready" + (", with some parts missing" if missing else ""),
            release=True, status=status, stage="done", report=report, finished_at=now(),
            evidence=evidence_score(
                self.tasks, self.sources.items, self.job["contradictions"],
                review.approved if review else None,
            ),
        )
        return status
