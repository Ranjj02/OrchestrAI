import { useMutation, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle, ArrowLeft, BookOpen, CheckCircle2, ChevronDown, Circle, Copy, Download, FileText, Gauge,
  ListChecks, Loader2, MessageSquare, RotateCcw, Square, XCircle,
} from "lucide-react";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { AppShell, SectionTitle } from "@/components/AppShell";
import { Button, CitedText, ErrorNote, inputClass, Panel, StatusBadge } from "@/components/bits";
import { toast } from "@/hooks/use-toast";
import { AgentTask, api, Job, ReportData } from "@/lib/api";
import { duration, isActive } from "@/lib/format";
import { useJob } from "@/lib/useJob";

const SECTIONS: [keyof ReportData, string][] = [
  ["executive_summary", "Executive summary"],
  ["market_analysis", "Market analysis"],
  ["competitor_landscape", "Competitor landscape"],
  ["financial_analysis", "Financial analysis"],
  ["risk_analysis", "Risk analysis"],
  ["recommendation", "Recommendation"],
];
const NOTES: [keyof ReportData, string][] = [
  ["missing_work", "Missing from this report"],
  ["reviewer_issues", "Concerns the reviewer still has"],
  ["assumptions", "Assumptions, not verified"],
  ["unresolved_questions", "Open questions"],
];

export default function ReportDetail() {
  const { id = "" } = useParams();
  return <AppShell><JobView key={id} id={id} /></AppShell>;
}

function JobView({ id }: { id: string }) {
  const { data: job, error, isLoading } = useJob(id);
  const queries = useQueryClient();
  const refresh = () => {
    queries.invalidateQueries({ queryKey: ["jobs"] });
    return queries.invalidateQueries({ queryKey: ["job", id] });
  };
  const act = useMutation({ mutationFn: (action: () => Promise<unknown>) => action(), onSettled: refresh });

  if (isLoading) return <p className="py-20 text-center text-sm text-[#929baa]">Loading...</p>;
  if (!job) {
    return (
      <div className="mx-auto max-w-md space-y-4 py-16 text-center">
        <ErrorNote error={error} />
        <Link to="/history" className="text-sm text-[#b5c8ff] hover:underline">Back to history</Link>
      </div>
    );
  }

  const active = isActive(job.status);
  const report = active ? null : job.report;

  const copy = async () => {
    const text = SECTIONS.filter(([k]) => report?.[k]).map(([k, name]) => `${name}\n${report![k]}`).join("\n\n");
    const sources = job.sources.map((s) => `[${s.n}] ${s.title}: ${s.url}`).join("\n");
    try {
      await navigator.clipboard.writeText(`${job.query}\n\n${text}${sources && `\n\nSources\n${sources}`}`);
      toast({ title: "Report copied" });
    } catch {
      toast({ variant: "destructive", title: "Your browser did not allow copying" });
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link to="/history" className="flex items-center gap-2 text-xs text-[#aeb8c8] hover:text-white"><ArrowLeft size={14} /> History</Link>
        <div className="flex flex-wrap gap-2">
          {report && <Button onClick={copy}><Copy size={14} /> Copy</Button>}
          {report && (
            <Button onClick={() => api.downloadPdf(id).catch((e) => toast({ variant: "destructive", title: e.message }))}>
              <Download size={14} /> PDF
            </Button>
          )}
          {(active || job.status === "needs_clarification" || job.status === "awaiting_approval") && (
            <Button busy={act.isPending} onClick={() => act.mutate(() => api.cancel(id))}><Square size={13} /> Cancel</Button>
          )}
          {["failed", "cancelled", "partial"].includes(job.status) && (
            <Button kind="primary" busy={act.isPending} onClick={() => act.mutate(() => api.retry(id))}>
              <RotateCcw size={14} /> {job.status === "partial" ? "Retry failed tasks" : "Retry"}
            </Button>
          )}
        </div>
      </div>

      <Panel>
        <div className="flex flex-wrap items-center gap-3 text-xs text-[#929baa]">
          <StatusBadge status={job.status} />
          <span>{new Date(job.created_at).toLocaleString()}</span>
          {job.duration_ms != null && <span>{duration(job.duration_ms)} working time</span>}
          {!!job.usage?.total_tokens && <span>{job.usage.total_tokens.toLocaleString()} tokens</span>}
        </div>
        <h1 className="mt-3 max-w-3xl text-2xl font-semibold leading-tight tracking-tight md:text-3xl">{job.query}</h1>
        {job.memory && job.memory.length > 0 && (
          <p className="mt-3 text-xs text-[#929baa]">
            Planned with your earlier reports in mind:{" "}
            {job.memory.map((m, i) => (
              <span key={m.job_id}>{i > 0 && ", "}<Link className="text-[#b5c8ff] hover:underline" to={`/reports/${m.job_id}`}>{m.query}</Link></span>
            ))}
          </p>
        )}
        <div className="mt-3 space-y-2">
          <ErrorNote error={act.error} />
          {job.status === "failed" && <ErrorNote error={job.error} />}
        </div>
      </Panel>

      {job.status === "needs_clarification" && <Clarify job={job} act={act} />}
      {job.status === "awaiting_approval" && <ApprovePlan job={job} act={act} />}
      {active && <Activity job={job} />}
      {report && job.sources.length === 0 && (
        <p role="note" className="rounded border border-[#665035] bg-[#2b2115] px-4 py-3 text-sm leading-6 text-[#ecbf6c]">
          This report has no web sources. It comes from the AI model's general knowledge, so facts and figures may be
          wrong or outdated. Check them before you rely on them.
        </p>
      )}
      {report && <Report job={job} report={report} />}
      {job.tasks.length > 0 && <Tasks tasks={job.tasks} />}
      {report && job.sources.length > 0 && <Sources job={job} />}
      {report && <Ask job={job} onAnswer={refresh} />}
      {!active && job.events.length > 0 && (
        <details className="rounded border border-[#303743] bg-[#171c23] p-4">
          <summary className="cursor-pointer text-sm text-[#e6eaf1]">How this was made</summary>
          <EventList job={job} />
          <TokenUse job={job} />
        </details>
      )}
    </div>
  );
}

type Act = { mutate: (action: () => Promise<unknown>) => void; isPending: boolean };

function Clarify({ job, act }: { job: Job; act: Act }) {
  const [answer, setAnswer] = useState("");
  return (
    <Panel className="border-[#665035]">
      <SectionTitle icon={MessageSquare}>A bit more detail, please</SectionTitle>
      <ul className="mt-4 list-disc space-y-1 pl-5 text-sm leading-6">{job.questions?.map((q) => <li key={q}>{q}</li>)}</ul>
      <form className="mt-4" onSubmit={(e) => { e.preventDefault(); act.mutate(() => api.clarify(job.id, answer)); }}>
        <textarea aria-label="Your answer" className={inputClass} rows={3} required minLength={2} maxLength={1000}
          value={answer} onChange={(e) => setAnswer(e.target.value)} />
        <Button type="submit" kind="primary" busy={act.isPending} className="mt-3">Continue research</Button>
      </form>
    </Panel>
  );
}

function ApprovePlan({ job, act }: { job: Job; act: Act }) {
  const [feedback, setFeedback] = useState("");
  return (
    <Panel className="border-[#665035]">
      <SectionTitle icon={ListChecks}>Approve the plan</SectionTitle>
      <p className="mt-4 text-sm leading-6 text-[#b4bdca]">{job.plan?.summary}</p>
      <ol className="mt-4 space-y-3">
        {job.plan?.tasks.map((t) => (
          <li key={t.id} className="rounded border border-[#2d3541] bg-[#11161d] p-3">
            <div className="flex flex-wrap items-center gap-2 text-sm font-medium">{t.title} <AgentTag name={t.agent_type} /></div>
            <p className="mt-1 text-xs leading-5 text-[#929baa]">{t.description}</p>
          </li>
        ))}
      </ol>
      <Button kind="primary" busy={act.isPending} className="mt-4" onClick={() => act.mutate(() => api.decidePlan(job.id, true))}>
        Approve and start
      </Button>
      <form className="mt-5 border-t border-[#2c333e] pt-4"
        onSubmit={(e) => { e.preventDefault(); act.mutate(() => api.decidePlan(job.id, false, feedback)); }}>
        <label className="text-xs text-[#aeb7c5]">
          Or say what to change
          <textarea className={`${inputClass} mt-1.5`} rows={2} required maxLength={1000} value={feedback} onChange={(e) => setFeedback(e.target.value)} />
        </label>
        <Button type="submit" disabled={act.isPending} className="mt-2">Revise plan</Button>
      </form>
    </Panel>
  );
}

const STAGES: Record<string, string> = {
  queued: "Waiting for a free worker", assessing: "Checking the question", planning: "Planning",
  researching: "Agents are researching", checking_gaps: "Looking for gaps",
  reporting: "Writing the report", reviewing: "Reviewing the report",
};

function Activity({ job }: { job: Job }) {
  return (
    <Panel aria-live="polite">
      <SectionTitle><Loader2 size={15} className="animate-spin text-[#a9c0ff]" /> {STAGES[job.stage] ?? "Working"}</SectionTitle>
      <p className="mt-3 text-xs text-[#929baa]">This can take several minutes. You can close the page and come back.</p>
      <EventList job={job} last={6} />
    </Panel>
  );
}

function EventList({ job, last }: { job: Job; last?: number }) {
  const events = last ? job.events.slice(-last) : job.events;
  return (
    <ol className="mt-3 space-y-1.5 text-xs leading-5 text-[#aeb7c5]">
      {events.map((e, i) => (
        <li key={`${e.at}-${i}`} className="flex gap-3">
          <time className="shrink-0 tabular-nums text-[#7f8a9b]">{new Date(e.at).toLocaleTimeString()}</time>
          <span className="min-w-0 break-words">{e.message}</span>
        </li>
      ))}
    </ol>
  );
}

function TokenUse({ job }: { job: Job }) {
  const rows = Object.entries(job.usage?.by_agent ?? {}).sort((a, b) => b[1] - a[1]);
  if (!rows.length) return null;
  return (
    <p className="mt-4 border-t border-[#2c333e] pt-3 text-xs leading-6 text-[#929baa]">
      {job.usage!.calls} Gemini calls{job.usage!.searches ? ` and ${job.usage!.searches} web searches` : ""}. Tokens: {rows.map(([name, n]) => `${name.replace("_", " ")} ${n.toLocaleString()}`).join(", ")}
    </p>
  );
}

function Report({ job, report }: { job: Job; report: ReportData }) {
  const notes = NOTES.filter(([k]) => (report[k] as string[] | undefined)?.length);
  const conflicts = job.contradictions.filter((c) => !c.resolved);
  return (
    <>
      <div className="grid items-start gap-4 lg:grid-cols-[1.9fr_1fr]">
        <Panel className="space-y-7 md:p-7">
          {SECTIONS.filter(([k]) => report[k]).map(([k, name]) => (
            <section key={k}>
              <SectionTitle icon={k === "recommendation" ? CheckCircle2 : FileText}>{name}</SectionTitle>
              <p className="mt-3 max-w-[70ch] text-sm leading-7 text-[#c3cbd7]"><CitedText text={report[k] as string} /></p>
            </section>
          ))}
        </Panel>
        <div className="space-y-4">
          {job.evidence && (
            <Panel>
              <SectionTitle icon={Gauge}>Evidence score</SectionTitle>
              <p className="mt-3 text-3xl font-semibold tabular-nums">{job.evidence.score}<span className="text-base text-[#929baa]"> / 100</span></p>
              <p className="mt-1 text-xs leading-5 text-[#929baa]">
                How well the report is backed by sources. It is not the chance that the recommendation is right.
              </p>
              <dl className="mt-4 space-y-3">
                {job.evidence.indicators.map((i) => (
                  <div key={i.name}>
                    <dt className="flex justify-between text-xs capitalize text-[#dbe3f2]"><span>{i.name}</span><span className="tabular-nums">{i.value}%</span></dt>
                    <dd>
                      <div className="mt-1 h-1.5 rounded bg-[#29313c]"><div className="h-full rounded bg-[#7ea0ff]" style={{ width: `${i.value}%` }} /></div>
                      <p className="mt-1 text-xs leading-5 text-[#929baa]">{i.detail}</p>
                    </dd>
                  </div>
                ))}
              </dl>
            </Panel>
          )}
          {(notes.length > 0 || conflicts.length > 0) && (
            <Panel>
              <SectionTitle icon={AlertTriangle}>Keep in mind</SectionTitle>
              {conflicts.length > 0 && <NoteList title="Contradictions found" items={conflicts.map((c) => c.description)} />}
              {notes.map(([k, name]) => <NoteList key={k} title={name} items={report[k] as string[]} />)}
            </Panel>
          )}
        </div>
      </div>
    </>
  );
}

function NoteList({ title, items }: { title: string; items: string[] }) {
  return (
    <div className="mt-4">
      <h3 className="text-xs font-medium text-[#ecbf6c]">{title}</h3>
      <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs leading-5 text-[#b4bdca]">{items.map((x, i) => <li key={i}><CitedText text={x} /></li>)}</ul>
    </div>
  );
}

const TASK_ICONS = {
  pending: <Circle size={16} className="text-[#7f8a9b]" aria-label="Waiting" />,
  running: <Loader2 size={16} className="animate-spin text-[#a9c0ff]" aria-label="Running" />,
  completed: <CheckCircle2 size={16} className="text-[#74dcb4]" aria-label="Completed" />,
  failed: <XCircle size={16} className="text-[#f2a7af]" aria-label="Failed" />,
};

const AgentTag = ({ name }: { name: string }) => (
  <span className="rounded bg-[#202732] px-1.5 py-0.5 text-[11px] font-normal capitalize text-[#a4adbc]">{name}</span>
);

function Tasks({ tasks }: { tasks: AgentTask[] }) {
  return (
    <Panel>
      <SectionTitle icon={ListChecks}>What the agents did</SectionTitle>
      <ul className="divide-y divide-[#2a313b]">
        {tasks.map((t) => {
          const head = (
            <>
              <span className="mt-0.5 shrink-0">{TASK_ICONS[t.status]}</span>
              <span className="min-w-0 flex-1">
                <span className="flex flex-wrap items-center gap-2 text-sm">
                  {t.title} <AgentTag name={t.agent} />
                  {t.origin === "gap" && <span className="text-[11px] text-[#ecbf6c]">Added to fill a gap</span>}
                </span>
                {t.error && <span className="mt-1 block text-xs text-[#f2a7af]">{t.error}</span>}
              </span>
              <span className="shrink-0 text-xs tabular-nums text-[#8c96a6]">{t.duration_ms != null && duration(t.duration_ms)}</span>
            </>
          );
          if (!t.output) return <li key={t.id} className="flex gap-3 py-3">{head}</li>;
          return (
            <li key={t.id}>
              <details className="group">
                <summary className="flex cursor-pointer list-none gap-3 py-3">
                  {head}<ChevronDown size={16} className="mt-0.5 shrink-0 text-[#8c96a6] transition group-open:rotate-180" />
                </summary>
                <div className="pb-4 pl-7">
                  <p className="max-w-[75ch] text-sm leading-6 text-[#b4bdca]">{t.output.summary}</p>
                  <ul className="mt-3 space-y-2">
                    {t.output.findings.map((f, i) => (
                      <li key={i} className="text-xs leading-5 text-[#c3cbd7]">
                        <CitedText text={f.claim + f.source_ids.map((n) => ` [${n}]`).join("")} />
                        {f.source_ids.length === 0 && <span className="ml-2 text-[#ecbf6c]">No source</span>}
                      </li>
                    ))}
                  </ul>
                  <Scenarios task={t} />
                  <p className="mt-3 text-xs text-[#8c96a6]">{t.output.searches} search round{t.output.searches === 1 ? "" : "s"}, {t.attempts} attempt{t.attempts === 1 ? "" : "s"}</p>
                </div>
              </details>
            </li>
          );
        })}
      </ul>
    </Panel>
  );
}

function Scenarios({ task }: { task: AgentTask }) {
  const scenarios = task.output?.scenarios;
  if (!scenarios?.length) return null;
  const money = (n: number) => n.toLocaleString(undefined, { notation: "compact", maximumFractionDigits: 1 });
  return (
    <div className="mt-4 overflow-x-auto">
      <table className="w-full min-w-[560px] text-left text-xs">
        <caption className="mb-2 text-left text-[#929baa]">Estimated scenarios. Profit, margin and payback are calculated from the estimates.</caption>
        <thead className="text-[#8c96a6]"><tr>{["Scenario", "Investment", "Revenue / yr", "Cost / yr", "Profit / yr", "Margin", "Payback"].map((h) => <th key={h} className="py-1.5 pr-4 font-normal">{h}</th>)}</tr></thead>
        <tbody className="tabular-nums">
          {scenarios.map((s, i) => (
            <tr key={i} className="border-t border-[#2a313b]" title={s.basis}>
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

function Sources({ job }: { job: Job }) {
  return (
    <Panel>
      <SectionTitle icon={BookOpen}>Sources ({job.sources.length})</SectionTitle>
      <ol className="divide-y divide-[#2a313b]">
        {job.sources.map((s) => (
          <li key={s.n} id={`source-${s.n}`} className="scroll-mt-6 py-3 target:bg-[#1c2740]">
            <div className="flex gap-3 text-sm">
              <span className="w-6 shrink-0 text-right tabular-nums text-[#8c96a6]">{s.n}</span>
              <div className="min-w-0">
                <a href={s.url} target="_blank" rel="noopener noreferrer" className="break-words text-[#b7c9ff] hover:underline">{s.title}</a>
                <p className="mt-0.5 text-xs text-[#8c96a6]">
                  {s.publisher} · {s.published ? `Published ${s.published}` : "Publication date unknown"} · Retrieved {new Date(s.retrieved_at).toLocaleDateString()}
                </p>
                {s.evidence[0] && <p className="mt-1.5 max-w-[80ch] text-xs leading-5 text-[#aeb7c5]">{s.evidence[0]}</p>}
              </div>
            </div>
          </li>
        ))}
      </ol>
    </Panel>
  );
}

function Ask({ job, onAnswer }: { job: Job; onAnswer: () => Promise<void> }) {
  const [question, setQuestion] = useState("");
  const ask = useMutation({
    mutationFn: () => api.ask(job.id, question),
    onSuccess: async () => { await onAnswer(); setQuestion(""); },
  });
  return (
    <Panel>
      <SectionTitle icon={MessageSquare}>Ask about this report</SectionTitle>
      <ul className="space-y-4 pt-4">
        {job.followups?.map((f) => (
          <li key={f.at}>
            <p className="text-sm font-medium">{f.question}</p>
            <p className="mt-1 max-w-[75ch] text-sm leading-6 text-[#b4bdca]"><CitedText text={f.answer} /></p>
            {!f.answered_from_report && <p className="mt-1 text-xs text-[#ecbf6c]">The report does not cover this.</p>}
          </li>
        ))}
      </ul>
      <form className="mt-3 flex flex-col gap-2 sm:flex-row" onSubmit={(e) => { e.preventDefault(); ask.mutate(); }}>
        <input aria-label="Follow-up question" className={inputClass} required minLength={3} maxLength={500}
          placeholder="What would change this recommendation?" value={question} onChange={(e) => setQuestion(e.target.value)} />
        <Button type="submit" kind="primary" busy={ask.isPending} className="min-h-11 px-5">Ask</Button>
      </form>
      <div className="mt-3"><ErrorNote error={ask.error} /></div>
    </Panel>
  );
}
