import { useQuery } from "@tanstack/react-query";
import { AppShell, PageHeading, SectionTitle } from "@/components/AppShell";
import { ErrorNote, Panel } from "@/components/bits";
import { api } from "@/lib/api";
import { duration } from "@/lib/format";

function Metric({ label, value, detail }: { label: string; value: string; detail: string }) {
  return (
    <Panel>
      <div className="text-xs text-[#929baa]">{label}</div>
      <div className="mt-1.5 text-2xl font-semibold tracking-tight">{value}</div>
      <div className="mt-1 text-xs text-[#8c96a6]">{detail}</div>
    </Panel>
  );
}

export default function Analytics() {
  const { data, error } = useQuery({ queryKey: ["analytics"], queryFn: api.analytics });
  const reports = (data?.by_status.completed ?? 0) + (data?.by_status.partial ?? 0);
  const maxDay = Math.max(...(data?.over_time.map((d) => d.count) ?? []), 1);
  const maxIndustry = Math.max(...(data?.industries.map((d) => d.count) ?? []), 1);
  const percent = (value: number | null) => (value == null ? "—" : `${Math.round(value)}%`);

  return (
    <AppShell>
      <PageHeading title="Analytics" description="Calculated from your own research." />
      <ErrorNote error={error} />
      {data && (
        <div className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <Metric label="Reports" value={String(reports)} detail={`${data.total} questions asked`} />
            <Metric label="Success rate" value={percent(data.success_rate)} detail={`${data.by_status.failed ?? 0} failed, ${data.failed_tasks} failed agent tasks`} />
            <Metric label="Average working time" value={duration(data.average_duration_ms)} detail="Per finished report" />
            <Metric label="Average evidence score"
              value={data.average_evidence_score == null ? "—" : `${Math.round(data.average_evidence_score)} / 100`}
              detail="How well reports are sourced" />
          </div>
          <div className="grid gap-4 lg:grid-cols-[1.6fr_1fr]">
            <Panel>
              <SectionTitle>Questions per day</SectionTitle>
              {data.over_time.length === 0 && <p className="py-10 text-center text-sm text-[#929baa]">No research yet.</p>}
              <div className="mt-5 flex h-48 items-stretch justify-start gap-1.5">
                {data.over_time.map((d) => (
                  <div key={d.date} title={`${d.date}: ${d.count}`} className="flex min-w-0 max-w-14 flex-1 flex-col justify-end text-center text-[11px] text-[#aeb7c5]">
                    <span className="tabular-nums">{d.count}</span>
                    <div className="mt-1 rounded-t-sm bg-[#6b93f5]" style={{ height: `${(d.count / maxDay) * 80}%` }} />
                  </div>
                ))}
              </div>
              {data.over_time.length > 0 && (
                <div className="mt-2 flex justify-between border-t border-[#303743] pt-2 text-xs text-[#8c96a6]">
                  <span>{data.over_time[0].date}</span>{data.over_time.length > 1 && <span>{data.over_time.at(-1)!.date}</span>}
                </div>
              )}
            </Panel>
            <Panel>
              <SectionTitle>Industries</SectionTitle>
              <ul className="mt-4 space-y-3">
                {data.industries.map((i) => (
                  <li key={i.name} className="text-xs">
                    <div className="flex justify-between"><span>{i.name}</span><span className="tabular-nums">{i.count}</span></div>
                    <div className="mt-1 h-2 rounded bg-[#29313c]"><div className="h-full rounded bg-[#6b93f5]" style={{ width: `${(i.count / maxIndustry) * 100}%` }} /></div>
                  </li>
                ))}
              </ul>
            </Panel>
          </div>
          <Panel className="overflow-x-auto">
            <SectionTitle>Agents</SectionTitle>
            <table className="mt-2 w-full min-w-[420px] text-left text-sm">
              <thead className="text-xs text-[#8c96a6]"><tr>{["Agent", "Tasks", "Failed", "Average time"].map((h) => <th key={h} className="py-2 font-normal">{h}</th>)}</tr></thead>
              <tbody className="divide-y divide-[#2a313b] tabular-nums">
                {data.agents.map((a) => (
                  <tr key={a.name}><td className="py-2.5 capitalize">{a.name}</td><td>{a.runs}</td><td className={a.failed ? "text-[#f2a7af]" : ""}>{a.failed}</td><td>{duration(a.average_ms)}</td></tr>
                ))}
              </tbody>
            </table>
            <p className="mt-3 border-t border-[#2a313b] pt-3 text-xs text-[#929baa]">
              {data.total_tokens.toLocaleString()} tokens in {data.total_calls.toLocaleString()} Gemini calls so far.
            </p>
          </Panel>
        </div>
      )}
    </AppShell>
  );
}
