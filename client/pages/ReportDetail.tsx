import { useMutation, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, ChevronDown, Circle, Copy, Download, Loader2, RefreshCw, RotateCcw, Square, XCircle } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { AppShell, chipClass, chipOn } from "@/components/AppShell";
import { Button, CitedText, ErrorNote, inputClass, Panel, StatusBadge } from "@/components/bits";
import { Calculator } from "@/components/Calculator";
import { toast } from "@/hooks/use-toast";
import { AgentTask, api, Comparison, Job, ReportData, Source } from "@/lib/api";
import { citedSources, duration, isActive } from "@/lib/format";
import { useJob } from "@/lib/useJob";
import { cn } from "@/lib/utils";

const ANSWER: [keyof ReportData, string][] = [
  ["reason_for", "For"], ["reason_against", "Against"], ["next_step", "Next step"],
];
const SECTIONS: [keyof ReportData, string, string][] = [
  // key, name on the button, name in a copied report
  ["executive_summary", "Summary", "Executive summary"],
  ["market_analysis", "Market", "Market analysis"],
  ["competitor_landscape", "Competitors", "Competitor landscape"],
  ["financial_analysis", "Money", "Financial analysis"],
  ["risk_analysis", "Risks", "Risk analysis"],
];
const NOTES: [keyof ReportData, string][] = [
  ["missing_work", "Missing from this report"],
  ["reviewer_issues", "Concerns the reviewer still has"],
  ["assumptions", "Assumptions, not verified"],
  ["unresolved_questions", "Open questions"],
];

export default function ReportDetail() {
  const { id = "" } = useParams();
  return <AppShell><div className="mx-auto max-w-3xl"><JobView key={id} id={id} /></div></AppShell>;
}

function JobView({ id }: { id: string }) {
  const { data: job, error, isLoading } = useJob(id);
  const queries = useQueryClient();
  const refresh = () => {
    queries.invalidateQueries({ queryKey: ["jobs"] });
    return queries.invalidateQueries({ queryKey: ["job", id] });
  };
  const act = useMutation({ mutationFn: (action: () => Promise<unknown>) => action(), onSettled: refresh });

  const navigate = useNavigate();
  const recheck = useMutation({
    mutationFn: () => api.recheck(id),
    onSuccess: (job) => {
      queries.invalidateQueries({ queryKey: ["jobs"] });
      navigate(`/reports/${job.id}`);
    },
  });

  if (isLoading) return <p className="py-20 text-center text-soft">Loading...</p>;
  if (!job) {
    return (
      <div className="space-y-4 py-16">
        <ErrorNote error={error} />
        <Link to="/reports" className="font-semibold text-forest underline underline-offset-4">See your reports</Link>
      </div>
    );
  }

  const active = isActive(job.status);
  const waiting = job.status === "needs_clarification" || job.status === "awaiting_approval";
  const report = active ? null : job.report;

  const actions = (
    <div className="flex flex-wrap gap-2.5">
      {["failed", "cancelled", "partial"].includes(job.status) && (
        <Button kind="primary" busy={act.isPending} onClick={() => act.mutate(() => api.retry(id))}>
          <RotateCcw size={16} /> {job.status === "partial" ? "Retry the parts that failed" : "Try again"}
        </Button>
      )}
      {(active || waiting) && (
        <Button busy={act.isPending} onClick={() => act.mutate(() => api.cancel(id))}><Square size={15} /> Cancel research</Button>
      )}
      {report && <Button onClick={() => copyReport(job, report)}><Copy size={16} /> Copy report</Button>}
      {report && (
        <Button onClick={() => api.downloadPdf(id).catch((e) => toast({ variant: "destructive", title: e.message }))}>
          <Download size={16} /> Download PDF
        </Button>
      )}
      {report && (
        <Button busy={recheck.isPending} onClick={() => recheck.mutate()}>
          <RefreshCw size={16} /> Check again for changes
        </Button>
      )}
    </div>
  );

  return (
    <div className="space-y-7">
      <Bubble>{job.query}</Bubble>
      <ErrorNote error={act.error ?? recheck.error} />
      {(job.status === "failed" || job.status === "cancelled") && (
        <div className="space-y-3">
          <h1 className="text-2xl font-bold tracking-tight">{job.status === "failed" ? "This research did not finish" : "You cancelled this research"}</h1>
          <ErrorNote error={job.error} />
        </div>
      )}
      {job.status === "needs_clarification" && <Clarify job={job} act={act} />}
      {job.status === "awaiting_approval" && <ApprovePlan job={job} act={act} />}
      {active && <Activity job={job} />}
      {report && <Answer job={job} report={report}>{actions}<Ask job={job} onAnswer={refresh} /></Answer>}
      {!report && !active && job.tasks.length > 0 && <Tasks tasks={job.tasks} />}
      {!report && actions}
    </div>
  );
}

async function copyReport(job: Job, report: ReportData) {
  const short = [report.headline, report.why, ...ANSWER.filter(([k]) => report[k]).map(([k, name]) => `${name}: ${report[k]}`)];
  const long = [...SECTIONS.map(([k, , name]) => [k, name] as const), ["recommendation", "Recommendation"] as const]
    .filter(([k]) => report[k]).map(([k, name]) => `${name}\n${report[k]}`);
  const sources = job.sources.map((s) => `[${s.n}] ${s.title}${s.kind === "file" ? " (your file)" : `: ${s.url}`}`).join("\n");
  const c = report.comparison;
  // Tabs between the columns, so that it can be pasted into a spreadsheet
  const table = c && [["", ...c.options], ...c.rows.map((x) => [x.criterion, ...x.values])].map((x) => x.join("\t")).join("\n")
    + (c.winner ? `\nBest overall: ${c.winner}` : "");
  const changed = report.what_changed?.length && `What changed since the last report\n${report.what_changed.map((x) => `- ${x}`).join("\n")}`;
  const parts = [job.query, short.filter(Boolean).join("\n"), table, changed, ...long, sources && `Sources\n${sources}`];
  try {
    await navigator.clipboard.writeText(parts.filter(Boolean).join("\n\n"));
    toast({ title: "Report copied" });
  } catch {
    toast({ variant: "destructive", title: "Your browser did not allow copying" });
  }
}

/** Something the user said. */
const Bubble = ({ children }: { children: React.ReactNode }) => (
  <p className="ml-auto w-fit max-w-[85%] rounded-[20px] rounded-br-md bg-leaf px-5 py-3 font-medium">{children}</p>
);

type Act = { mutate: (action: () => Promise<unknown>) => void; isPending: boolean };

function Clarify({ job, act }: { job: Job; act: Act }) {
  const [answer, setAnswer] = useState("");
  return (
    <section>
      <h1 className="text-2xl font-bold tracking-tight">I need a bit more detail</h1>
      <ul className="mt-3 list-disc space-y-1.5 pl-5 text-lg">{job.questions?.map((q) => <li key={q}>{q}</li>)}</ul>
      <form className="mt-5" onSubmit={(e) => { e.preventDefault(); act.mutate(() => api.clarify(job.id, answer)); }}>
        <textarea aria-label="Your answer" placeholder="Type your answer here" className={inputClass} rows={3} required minLength={2} maxLength={1000}
          value={answer} onChange={(e) => setAnswer(e.target.value)} />
        <Button type="submit" kind="primary" busy={act.isPending} className="mt-3">Continue research</Button>
      </form>
    </section>
  );
}

function ApprovePlan({ job, act }: { job: Job; act: Act }) {
  const [feedback, setFeedback] = useState("");
  return (
    <section>
      <h1 className="text-2xl font-bold tracking-tight">Here is my plan. Shall I start?</h1>
      <p className="mt-2 text-soft">{job.plan?.summary}</p>
      <ol className="mt-4 divide-y divide-line border-y border-line">
        {job.plan?.tasks.map((t) => (
          <li key={t.id} className="py-4">
            <div className="flex flex-wrap items-center gap-2 font-semibold">{t.title} <AgentTag name={t.agent_type} /></div>
            <p className="mt-1 text-[15px] text-soft">{t.description}</p>
          </li>
        ))}
      </ol>
      <Button kind="primary" busy={act.isPending} className="mt-5" onClick={() => act.mutate(() => api.decidePlan(job.id, true))}>
        Yes, start
      </Button>
      <form className="mt-7" onSubmit={(e) => { e.preventDefault(); act.mutate(() => api.decidePlan(job.id, false, feedback)); }}>
        <label className="font-semibold">
          Or tell me what to change
          <textarea className={`${inputClass} mt-1.5 font-normal`} rows={2} required maxLength={1000} value={feedback} onChange={(e) => setFeedback(e.target.value)} />
        </label>
        <Button type="submit" disabled={act.isPending} className="mt-2">Change the plan</Button>
      </form>
    </section>
  );
}

const STAGES: Record<string, string> = {
  queued: "Waiting to start", assessing: "Checking your question", planning: "Making a plan",
  researching: "Searching for facts", checking_facts: "Checking facts against their sources", checking_gaps: "Looking for anything missing",
  reporting: "Writing your report", reviewing: "Checking the report",
};

function Activity({ job }: { job: Job }) {
  return (
    <section aria-live="polite">
      <h1 className="flex items-center gap-3 text-2xl font-bold tracking-tight">
        <Loader2 size={24} className="shrink-0 animate-spin text-forest" /> {STAGES[job.stage] ?? "Working"}
      </h1>
      <p className="mt-2 text-soft">This usually takes a few minutes. You can close this page and come back later.</p>
      {job.tasks.length > 0 && (
        <ul className="mt-5 divide-y divide-line border-y border-line">
          {job.tasks.map((t) => (
            <li key={t.id} className="flex items-center gap-3 py-3">
              {TASK_ICONS[t.status]}<span className={cn("min-w-0", t.status === "pending" && "text-soft")}>{t.title}</span>
            </li>
          ))}
        </ul>
      )}
      <details className="mt-4">
        <summary className="w-fit cursor-pointer font-semibold text-forest">Show every step</summary>
        <EventList job={job} />
      </details>
    </section>
  );
}

function EventList({ job }: { job: Job }) {
  return (
    <ol className="mt-3 space-y-2 text-[15px] text-soft">
      {job.events.map((e, i) => (
        <li key={`${e.at}-${i}`} className="flex gap-4">
          <time className="shrink-0 tabular-nums">{new Date(e.at).toLocaleTimeString()}</time>
          <span className="min-w-0 break-words text-pine">{e.message}</span>
        </li>
      ))}
    </ol>
  );
}

/** The answer first; everything else is one click away. */
function Answer({ job, report, children }: { job: Job; report: ReportData; children: React.ReactNode }) {
  const sections = SECTIONS.filter(([k]) => report[k]);
  const [tab, setTab] = useState<string>("executive_summary");
  const [target, setTarget] = useState<{ n: number } | null>(null);
  const scenarios = job.tasks.flatMap((t) => t.output?.scenarios ?? []);
  const tabs = [
    ...sections.map(([k, name]) => [k as string, name]),
    ...(job.sources.length ? [["sources", `Sources (${job.sources.length})`]] : []),
    ["work", "How it was made"],
  ];

  // A citation opens the list of sources at the right place
  const openSource = (event: React.MouseEvent) => {
    const link = (event.target as HTMLElement).closest<HTMLAnchorElement>('a[href^="#source-"]');
    if (!link) return;
    event.preventDefault();
    setTab("sources");
    setTarget({ n: Number(link.hash.replace("#source-", "")) });
  };
  useEffect(() => {
    if (!target) return;
    const row = document.getElementById(`source-${target.n}`);
    row?.closest("details")?.setAttribute("open", "");
    row?.scrollIntoView({ block: "center" });
    row?.focus({ preventScroll: true });
  }, [target]);

  const arrows = (event: React.KeyboardEvent) => {
    const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
    if (!step) return;
    event.preventDefault();
    const next = tabs[(tabs.findIndex(([k]) => k === tab) + step + tabs.length) % tabs.length][0];
    setTab(next);
    document.getElementById(`tab-${next}`)?.focus();
  };

  return (
    <article onClick={openSource} className="space-y-7">
      <div>
        {job.status === "partial" && <div className="mb-3"><StatusBadge status="partial" /></div>}
        <h1 className="text-3xl font-bold leading-tight tracking-tight text-forest md:text-[38px]">{report.headline || "Recommendation"}</h1>
        <p className="mt-3 text-lg"><CitedText text={report.headline ? report.why || report.recommendation || "" : report.recommendation || ""} /></p>
        <dl className="mt-5 divide-y divide-line border-y border-line empty:hidden">
          {ANSWER.filter(([k]) => report[k]).map(([k, name]) => (
            <div key={k} className="gap-4 py-3.5 sm:grid sm:grid-cols-[7.5rem_1fr]">
              <dt className="font-bold text-forest">{name}</dt>
              <dd><CitedText text={report[k] as string} /></dd>
            </div>
          ))}
        </dl>
      </div>

      {report.comparison && <ComparisonTable comparison={report.comparison} />}
      {!!report.what_changed?.length && (
        <section>
          <h2 className="text-xl font-bold">
            What changed since <Link to={`/reports/${job.previous_id}`} className="text-forest underline underline-offset-4">your last report</Link>
          </h2>
          <ul className="mt-2 list-disc space-y-1.5 pl-5">{report.what_changed.map((x, i) => <li key={i}><CitedText text={x} /></li>)}</ul>
        </section>
      )}
      {job.sources.length === 0 && (
        <p role="note" className="rounded-2xl bg-honey-pale px-5 py-4 text-honey-dark">
          This report has no web sources. It comes from the AI model's general knowledge, so facts and figures may be
          wrong or outdated. Check them before you rely on them.
        </p>
      )}
      <div className="space-y-3">
        <Evidence job={job} />
        <KeepInMind job={job} report={report} />
      </div>

      <div>
        <div role="tablist" aria-label="Parts of the report" onKeyDown={arrows} className="flex flex-wrap gap-2">
          {tabs.map(([k, name]) => (
            <button key={k} id={`tab-${k}`} role="tab" type="button" aria-selected={tab === k} aria-controls="report-part"
              tabIndex={tab === k ? 0 : -1} onClick={() => setTab(k)} className={cn(chipClass, tab === k && chipOn)}>
              {name}
            </button>
          ))}
        </div>
        <div id="report-part" role="tabpanel" aria-labelledby={`tab-${tab}`} className="mt-5">
          {sections.filter(([k]) => k === tab).map(([k]) => (
            <div key={k} className="space-y-4 text-[17px] leading-relaxed">
              <p><CitedText text={report[k] as string} /></p>
              {k === "executive_summary" && report.headline && (
                <p><strong>Recommendation: </strong><CitedText text={report.recommendation ?? ""} /></p>
              )}
              {k === "financial_analysis" && scenarios.length > 0 && <Calculator scenarios={scenarios} />}
            </div>
          ))}
          {tab === "sources" && <Sources job={job} report={report} target={target?.n} />}
          {tab === "work" && <Work job={job} />}
        </div>
      </div>
      {children}
    </article>
  );
}

const summaryClass =
  "flex cursor-pointer list-none items-center gap-3 rounded-lg font-semibold focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-forest";
const Arrow = () => <ChevronDown size={18} className="shrink-0 text-soft transition group-open:rotate-180" />;

function Evidence({ job }: { job: Job }) {
  if (!job.evidence) return null;
  return (
    <details className="group">
      <summary className={summaryClass}>
        <span className="h-2.5 w-24 shrink-0 overflow-hidden rounded-full bg-leaf sm:w-44">
          <span className="block h-full rounded-full bg-honey" style={{ width: `${job.evidence.score}%` }} />
        </span>
        Evidence {job.evidence.score} out of 100 <Arrow />
      </summary>
      <Panel className="mt-3">
        <p className="text-soft">How well the report is backed by sources. It does not say how likely the advice is to be right.</p>
        <dl className="mt-4 grid gap-x-8 gap-y-4 sm:grid-cols-2">
          {job.evidence.indicators.map((i) => (
            <div key={i.name}>
              <dt className="flex justify-between font-semibold capitalize"><span>{i.name}</span><span className="tabular-nums">{i.value}%</span></dt>
              <dd className="text-[15px] text-soft">{i.detail}</dd>
            </div>
          ))}
        </dl>
      </Panel>
    </details>
  );
}

function KeepInMind({ job, report }: { job: Job; report: ReportData }) {
  const groups: [string, string[]][] = [
    ["Sources or findings that disagree", job.contradictions.filter((c) => !c.resolved).map((c) => c.description)] as [string, string[]],
    ["Claims the fact checker removed", (report.rejected_claims ?? []).map((c) => `${c.claim} (${c.problem})`)] as [string, string[]],
    ...NOTES.map(([k, name]) => [name, (report[k] as string[] | undefined) ?? []] as [string, string[]]),
  ].filter(([, items]) => items.length);
  const count = groups.reduce((sum, [, items]) => sum + items.length, 0);
  if (!count) return null;
  return (
    <details className="group">
      <summary className={cn(summaryClass, "text-honey-dark")}>
        {count === 1 ? "1 thing" : `${count} things`} to know before you rely on this <Arrow />
      </summary>
      <div className="mt-3 space-y-4 rounded-2xl bg-honey-pale p-5">
        {groups.map(([title, items]) => (
          <div key={title}>
            <h2 className="font-bold text-honey-dark">{title}</h2>
            <ul className="mt-1 list-disc space-y-1.5 pl-5">{items.map((x, i) => <li key={i}><CitedText text={x} /></li>)}</ul>
          </div>
        ))}
      </div>
    </details>
  );
}

const TASK_ICONS = {
  pending: <Circle size={20} className="shrink-0 text-soft" aria-label="Waiting" />,
  running: <Loader2 size={20} className="shrink-0 animate-spin text-forest" aria-label="Working" />,
  completed: <CheckCircle2 size={20} className="shrink-0 text-forest" aria-label="Done" />,
  failed: <XCircle size={20} className="shrink-0 text-brick" aria-label="Failed" />,
};

const AgentTag = ({ name }: { name: string }) => (
  <span className="rounded-full bg-leaf px-2.5 py-0.5 text-sm font-medium capitalize text-forest">{name}</span>
);

function Work({ job }: { job: Job }) {
  const tokens = Object.entries(job.usage?.by_agent ?? {}).sort((a, b) => b[1] - a[1]);
  return (
    <div className="space-y-6">
      <p className="text-soft">
        Asked {new Date(job.created_at).toLocaleString()}
        {job.duration_ms != null && `, finished after ${duration(job.duration_ms)} of work`}.
        {!!job.usage?.calls && ` Used ${job.usage.calls} Gemini calls${job.usage.searches ? ` and ${job.usage.searches} web searches` : ""}.`}
      </p>
      {!!job.memory?.length && (
        <p className="text-soft">
          Planned with your earlier reports in mind:{" "}
          {job.memory.map((m, i) => (
            <span key={m.job_id}>{i > 0 && ", "}<Link className="font-semibold text-forest underline underline-offset-4" to={`/reports/${m.job_id}`}>{m.query}</Link></span>
          ))}
        </p>
      )}
      <Tasks tasks={job.tasks} />
      <details>
        <summary className="w-fit cursor-pointer font-semibold text-forest">Show every step</summary>
        <EventList job={job} />
        {tokens.length > 0 && (
          <p className="mt-4 text-[15px] text-soft">
            Tokens per agent: {tokens.map(([name, n]) => `${name.replace("_", " ")} ${n.toLocaleString()}`).join(", ")}
          </p>
        )}
      </details>
    </div>
  );
}

function Tasks({ tasks }: { tasks: AgentTask[] }) {
  if (!tasks.length) return null;
  return (
    <ul className="divide-y divide-line border-y border-line">
      {tasks.map((t) => {
        const head = (
          <>
            <span className="mt-0.5">{TASK_ICONS[t.status]}</span>
            <span className="min-w-0 flex-1">
              <span className="flex flex-wrap items-center gap-2 font-semibold">
                {t.title} <AgentTag name={t.agent} />
                {t.origin === "gap" && <span className="text-sm text-honey-dark">Added to fill a gap</span>}
              </span>
              {t.error && <span className="mt-1 block text-[15px] text-brick">{t.error}</span>}
            </span>
          </>
        );
        if (!t.output) return <li key={t.id} className="flex gap-3 py-4">{head}</li>;
        return (
          <li key={t.id}>
            <details className="group">
              <summary className="flex cursor-pointer list-none gap-3 py-4">{head}<Arrow /></summary>
              <div className="pb-5 sm:pl-8">
                <p>{t.output.summary}</p>
                <ul className="mt-3 list-disc space-y-2 pl-5 text-[15px]">
                  {t.output.findings.map((f, i) => (
                    <li key={i}>
                      <span className={cn(f.rejected && "text-soft line-through")}><CitedText text={f.claim + f.source_ids.map((n) => ` [${n}]`).join("")} /></span>
                      {f.rejected && <span className="ml-2 font-semibold text-brick">Removed: {f.rejected}</span>}
                      {!f.rejected && f.source_ids.length === 0 && <span className="ml-2 font-semibold text-honey-dark">No source</span>}
                    </li>
                  ))}
                </ul>
                <Scenarios task={t} />
                <p className="mt-3 text-sm text-soft">
                  {t.duration_ms != null && `${duration(t.duration_ms)}, `}{t.output.searches} search round{t.output.searches === 1 ? "" : "s"}, {t.attempts} attempt{t.attempts === 1 ? "" : "s"}
                </p>
              </div>
            </details>
          </li>
        );
      })}
    </ul>
  );
}

function Scenarios({ task }: { task: AgentTask }) {
  const scenarios = task.output?.scenarios;
  if (!scenarios?.length) return null;
  const money = (n: number) => n.toLocaleString(undefined, { notation: "compact", maximumFractionDigits: 1 });
  return (
    <div className="mt-4 overflow-x-auto">
      <table className="w-full min-w-[600px] text-left text-sm">
        <caption className="mb-2 text-left text-soft">Estimated scenarios. Profit, margin and payback are calculated from the estimates.</caption>
        <thead className="text-soft"><tr>{["Scenario", "Investment", "Revenue / yr", "Cost / yr", "Profit / yr", "Margin", "Payback"].map((h) => <th key={h} className="py-1.5 pr-4 font-semibold">{h}</th>)}</tr></thead>
        <tbody className="tabular-nums">
          {scenarios.map((s, i) => (
            <tr key={i} className="border-t border-line" title={s.basis}>
              <td className="py-2 pr-4">{s.name} ({s.currency})</td>
              <td className="pr-4">{money(s.upfront_investment)}</td><td className="pr-4">{money(s.annual_revenue)}</td>
              <td className="pr-4">{money(s.annual_cost)}</td><td className="pr-4">{money(s.annual_profit)}</td>
              <td className="pr-4">{s.margin_percent == null ? "—" : `${s.margin_percent}%`}</td>
              <td>{s.payback_years == null ? "Never" : `${s.payback_years} years`}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Sources({ job, report, target }: { job: Job; report: ReportData; target?: number }) {
  const cited = citedSources(report, job.tasks);
  const used = job.sources.filter((s) => cited.has(s.n));
  const others = job.sources.filter((s) => !cited.has(s.n));
  return (
    <div className="space-y-5">
      {used.length > 0 && <SourceList sources={used} target={target} />}
      {others.length > 0 && (
        <details>
          <summary className="w-fit cursor-pointer font-semibold text-forest">
            {others.length} more {others.length === 1 ? "page" : "pages"} found but not used
          </summary>
          <SourceList sources={others} target={target} />
        </details>
      )}
    </div>
  );
}

const SOURCE_KINDS: Partial<Record<NonNullable<Source["kind"]>, string>> = {
  official: "Official or academic", news: "Established news or research", social: "Blog or social media, weak source",
};

function ComparisonTable({ comparison: { options, rows, winner } }: { comparison: Comparison }) {
  return (
    <section className="overflow-x-auto rounded-2xl border border-line bg-white">
      <table className="w-full text-left" style={{ minWidth: `${options.length * 9 + 9}rem` }}>
        <caption className="sr-only">Comparison of {options.join(", ")}</caption>
        <thead>
          <tr className="border-b border-line align-bottom">
            <td className="px-4 py-3" />
            {options.map((o) => (
              <th key={o} scope="col" className={cn("px-4 py-3 text-lg font-bold", o === winner && "bg-forest text-white")}>
                {o}{o === winner && <span className="block text-sm font-semibold text-honey-light">Best overall</span>}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-line">
          {rows.map((row) => (
            <tr key={row.criterion} className="align-top">
              <th scope="row" className="px-4 py-3 font-semibold">{row.criterion}</th>
              {options.map((o, i) => (
                <td key={o} className={cn("px-4 py-3", o === winner && "bg-mist", o === row.best && "font-bold text-forest")}>
                  <CitedText text={row.values[i]} />
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

function SourceList({ sources, target }: { sources: Source[]; target?: number }) {
  return (
    <ol className="divide-y divide-line">
      {sources.map((s) => (
        <li key={s.n} id={`source-${s.n}`} tabIndex={-1}
          className={cn("flex gap-3 rounded-lg px-2 py-4 outline-none", s.n === target && "bg-honey-pale")}>
          <span className="w-7 shrink-0 font-bold tabular-nums text-forest">{s.n}</span>
          <div className="min-w-0">
            {s.kind === "file"
              ? <span className="break-words font-semibold">{s.title}</span>
              : <a href={s.url} target="_blank" rel="noopener noreferrer" className="break-words font-semibold text-forest underline underline-offset-4">{s.title}</a>}
            <p className="mt-0.5 text-sm text-soft">
              {s.kind === "file" ? "From your own file" : `${s.publisher}, ${s.published ? `published ${s.published}` : "publication date unknown"}`}
              {s.kind && SOURCE_KINDS[s.kind] && <span className={cn("ml-2 font-semibold", s.kind === "social" ? "text-honey-dark" : "text-forest")}>{SOURCE_KINDS[s.kind]}</span>}
            </p>
            {s.evidence[0] && (
              <details className="mt-1.5 text-[15px]">
                <summary className="w-fit cursor-pointer text-soft">Show the text it relied on</summary>
                <p className="mt-1.5">{s.evidence[0]}</p>
              </details>
            )}
          </div>
        </li>
      ))}
    </ol>
  );
}

function Ask({ job, onAnswer }: { job: Job; onAnswer: () => Promise<void> }) {
  const [question, setQuestion] = useState("");
  const ask = useMutation({
    mutationFn: () => api.ask(job.id, question),
    onSuccess: async () => { await onAnswer(); setQuestion(""); },
  });
  return (
    <section aria-label="Follow-up questions" className="space-y-6">
      {job.followups?.map((f) => (
        <div key={f.at} className="space-y-4">
          <Bubble>{f.question}</Bubble>
          <p className="text-[17px] leading-relaxed"><CitedText text={f.answer} /></p>
          {!f.answered_from_report && <p className="font-semibold text-honey-dark">The report does not cover this.</p>}
        </div>
      ))}
      <form className="flex items-center gap-2 rounded-2xl border border-line bg-white p-2 pl-5 focus-within:border-forest"
        onSubmit={(e) => { e.preventDefault(); ask.mutate(); }}>
        <input aria-label="Follow-up question" className="min-w-0 flex-1 bg-transparent py-2 outline-none placeholder:text-soft" required minLength={3} maxLength={500}
          placeholder="Ask a follow-up question" value={question} onChange={(e) => setQuestion(e.target.value)} />
        <Button type="submit" kind="primary" busy={ask.isPending}>Send</Button>
      </form>
      <ErrorNote error={ask.error} />
    </section>
  );
}
