// import { BarChart3, ChevronRight, Download, FileText, Gauge, LineChart, MoreHorizontal, PieChart, Search, ShieldCheck, Sparkles, TrendingUp, Users } from "lucide-react";
// import { useEffect, useMemo, useState } from "react";
// import { Link } from "react-router-dom";
// import { AppShell, PageHeading, SectionTitle } from "@/components/AppShell";
// import { api, HistoryItem, AnalyticsResponse } from "@/lib/api";

// const sampleReports: HistoryItem[] = [
//   { id: "demo-1", query: "Strategic Market Entry Analysis: Quantum Computing as a Service", status: "completed", timestamp: "2023-10-27T14:32:01Z" },
//   { id: "demo-2", query: "Q3 Competitor Landscape Analysis: Telecom Infrastructure", status: "completed", timestamp: "2023-10-26T09:16:44Z" },
//   { id: "demo-3", query: "Renewable Energy M&A Target Identification", status: "completed", timestamp: "2023-10-24T11:45:22Z" },
// ];

// export function Reports() {
//   const [reports, setReports] = useState<HistoryItem[]>(sampleReports);
//   const [search, setSearch] = useState("");
//   const totalReports = reports.length;

//   const completedReports = reports.filter(
//     (report) => report.status === "completed"
//   ).length;

//   const successRate =
//     totalReports > 0
//       ? Math.round((completedReports / totalReports) * 100)
//       : 0;
//   useEffect(() => { api.history().then(setReports).catch(() => undefined); }, []);
//   const filtered = useMemo(() => reports.filter(r => r.query.toLowerCase().includes(search.toLowerCase())), [reports, search]);
//   return <AppShell><PageHeading title="Executive Reports" description="Review and share synthesized intelligence from your research swarms."><button className="flex h-8 items-center gap-2 bg-[#b5c8ff] px-3 text-[10px] font-semibold text-[#121925]"><Download size={12} /> Export Library</button></PageHeading><div className="mb-5 grid gap-3 sm:grid-cols-3">
//     <Metric
//       icon={FileText}
//       label="Total Reports"
//       value={String(totalReports)}
//       trend="Reports stored in history"
//     />

//     <Metric
//       icon={ShieldCheck}
//       label="Completed"
//       value={`${successRate}%`}
//       trend={`${completedReports} completed reports`}
//     />

//     <Metric
//       icon={Gauge}
//       label="Latest Status"
//       value={reports[0]?.status ?? "N/A"}
//       trend="Most recent report"
//     />
//   </div><section className="rounded border border-[#303743] bg-[#171c23]"><div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#303743] p-4"><SectionTitle icon={FileText}>Report Library</SectionTitle><div className="flex h-8 w-full max-w-xs items-center gap-2 border border-[#303743] bg-[#10151b] px-2.5 text-[#7d8795]"><Search size={13} /><input value={search} onChange={e => setSearch(e.target.value)} placeholder="Search reports..." className="w-full bg-transparent text-[10px] text-white outline-none placeholder:text-[#697484]" /></div></div><div className="divide-y divide-[#2a313b]">{filtered.map((report, i) => <div key={report.id} className="flex flex-wrap items-center gap-4 p-4 transition hover:bg-[#1c222b]"><div className="grid h-9 w-9 place-items-center border border-[#35435d] bg-[#172131] text-[#a7bcff]"><FileText size={15} /></div><div className="min-w-[220px] flex-1"><Link to={`/reports/${report.id}`} className="text-[12px] text-[#e7ebf3] hover:text-[#b7c9ff]">{report.query}</Link><div className="mt-1 text-[9px] text-[#788393]">RPT-{String(2023 + i).padStart(4, "0")}-X99 · Generated {new Date(report.timestamp).toLocaleDateString()}</div></div><span className="rounded-sm bg-[#12342d] px-2 py-1 text-[8px] uppercase text-[#6edbb0]">● {report.status}</span><div className="hidden w-24 sm:block"><div className="text-[9px] text-[#7c8796]">Confidence</div><div className="mt-1 flex items-center gap-2 text-[10px]">94.2% <span className="h-1 flex-1 bg-[#293641]"><span className="block h-full w-[94%] bg-[#5ee5b1]" /></span></div></div><Link to={`/reports/${report.id}`} className="text-[#8f9aaa]"><ChevronRight size={16} /></Link></div>)}</div><div className="flex justify-between border-t border-[#303743] px-4 py-3 text-[9px] text-[#7d8796]"><span>Showing {filtered.length} reports</span><span>Page 1 of 32 &nbsp; ‹ &nbsp; ›</span></div></section></AppShell>
// }

// function Metric({ icon: Icon, label, value, trend }: { icon: React.ElementType; label: string; value: string; trend: string }) { return <div className="rounded border border-[#303743] bg-[#171c23] p-4"><div className="flex items-center justify-between text-[9px] uppercase tracking-[.08em] text-[#818b9b]"><span>{label}</span><Icon size={13} className="text-[#a1b8ff]" /></div><div className="mt-2 text-2xl font-semibold tracking-[-.04em]">{value}</div><div className="mt-1 text-[9px] text-[#5ed4a8]">↗ {trend}</div></div> }


// export function Analytics() {
//   const [reports, setReports] = useState<HistoryItem[]>([]);
//   const [analytics, setAnalytics] = useState<AnalyticsResponse | null>(null);
//   useEffect(() => {
//     api.history().then(setReports).catch(() => { });

//     api.analytics().then(setAnalytics).catch(() => { });
//   }, []);

//   // const totalReports = reports.length;

//   // const completedReports = reports.filter(
//   //   (report) => report.status === "completed"
//   // ).length;

//   // const failedReports = reports.filter(
//   //   (report) => report.status === "failed"
//   // ).length;
//   const chartData =
//     analytics?.reports_over_time.map((point) => ({
//       label: point.date,
//       value: point.count,
//     })) ?? [];

//   const maxValue = Math.max(
//     ...chartData.map((point) => point.value),
//     1
//   );

//   // const successRate =
//   //   totalReports > 0
//   //     ? Math.round((completedReports / totalReports) * 100)
//   //     : 0;



//   return (
//     <AppShell><PageHeading title="Analytics Intelligence" description="System-wide performance and research telemetry."><div className="flex gap-2"><button className="h-8 border border-[#303743] px-3 text-[10px]">Last 30 Days</button><button className="flex h-8 items-center gap-2 border border-[#303743] px-3 text-[10px]"><Download size={11} /> Export</button></div></PageHeading><div className="grid gap-3 md:grid-cols-2 xl:grid-cols-5">
//       <Metric
//         icon={FileText}
//         label="Total Reports"
//         value={String(analytics?.total_reports ?? 0)}
//         trend="Reports stored in history"
//       />

//       <Metric
//         icon={Gauge}
//         label="Success Rate"
//         value={`${analytics?.success_rate ?? 0}%`}
//         trend={`${analytics?.completed_reports ?? 0} completed`}
//       />

//       <Metric
//         icon={BarChart3}
//         label="Failed Reports"
//         value={String(analytics?.failed_reports ?? 0)}
//         trend="Research runs"
//       />

//       <Metric
//         icon={PieChart}
//         label="Average Confidence"
//         value={`${Math.round((analytics?.average_confidence ?? 0) * 100)}%`}
//         trend="Across completed reports"
//       />

//       <Metric
//         icon={Sparkles}
//         label="Planner Runs"
//         value={String(analytics?.agent_execution?.planner ?? 0)}
//         trend="Planner executions"
//       /></div><div className="mt-4 grid gap-3 xl:grid-cols-[1.7fr_1fr]"><section className="rounded border border-[#303743] bg-[#171c23] p-4"><SectionTitle icon={LineChart} action={<MoreHorizontal size={15} className="text-[#8a95a4]" />}>Research Volume Trends</SectionTitle><div className="relative mt-5 h-52 overflow-hidden border-b border-l border-[#303743] bg-[linear-gradient(to_bottom,transparent_24%,#2a313b_25%,transparent_26%,transparent_49%,#2a313b_50%,transparent_51%,transparent_74%,#2a313b_75%,transparent_76%)]"><div className="absolute inset-x-3 bottom-0 flex h-[90%] items-end justify-between gap-1">
//         {chartData.map((point) => (
//           <div
//             key={point.label}
//             className="group relative flex h-full flex-1 items-end"
//           >
//             <div
//               className="w-full rounded-t-sm bg-gradient-to-t from-[#25385c] to-[#6598ff] opacity-90 transition group-hover:from-[#395d9e]"
//               style={{
//                 height: `${(point.value / maxValue) * 100}%`,
//               }}
//             />
//           </div>
//         ))}
//       </div><div className="absolute left-2 top-0 text-[8px] text-[#6f7b8b]">100</div><div className="absolute left-2 top-1/2 text-[8px] text-[#6f7b8b]">50</div><div className="absolute bottom-2 left-2 text-[8px] text-[#6f7b8b]">0</div></div><div className="mt-2 flex justify-between pl-6 text-[8px] text-[#748091]">
//           {chartData.map((point) => (
//             <span key={point.label}>
//               {new Date(point.label).toLocaleDateString(undefined, {
//                 month: "short",
//                 day: "numeric",
//               })}
//             </span>
//           ))}
//         </div></section><section className="rounded border border-[#303743] bg-[#171c23] p-4"><SectionTitle icon={PieChart}>Industry Distribution</SectionTitle><div className="mx-auto mt-5 grid h-40 w-40 place-items-center rounded-full" style={{ background: "conic-gradient(#55d9aa 0 34%, #b8ccff 34% 62%, #efb35a 62% 77%, #3a414d 77% 100%)" }}><div className="grid h-24 w-24 place-items-center rounded-full bg-[#171c23] text-center"><strong className="text-2xl">34%</strong><span className="text-[9px] text-[#8e99a8]">Biotech</span></div></div><div className="mt-5 grid grid-cols-2 gap-2 text-[9px] text-[#a7afbc]"><span><i className="mr-1.5 inline-block h-1.5 w-1.5 bg-[#55d9aa]" />Biotech <b className="float-right">34%</b></span><span><i className="mr-1.5 inline-block h-1.5 w-1.5 bg-[#b8ccff]" />Fintech <b className="float-right">28%</b></span><span><i className="mr-1.5 inline-block h-1.5 w-1.5 bg-[#efb35a]" />Aerospace <b className="float-right">15%</b></span><span><i className="mr-1.5 inline-block h-1.5 w-1.5 bg-[#3a414d]" />Other <b className="float-right">23%</b></span></div></section></div><section className="mt-3 rounded border border-[#303743] bg-[#171c23] p-4"><SectionTitle icon={Users} action={<span className="text-[9px] text-[#7e8999]">Top 10 Active Models</span>}>Agent Execution Frequency</SectionTitle><div className="mt-5 grid h-32 grid-cols-8 items-end gap-3 border-b border-[#303743] px-4">{[85, 66, 74, 52, 62, 46, 40, 33].map((h, i) => <div key={i} className="flex h-full flex-col items-center justify-end gap-2"><div className="w-full max-w-12 rounded-t bg-[#526eaa]" style={{ height: `${h}%` }} /><span className="text-[8px] text-[#778292]">{["Research", "Risk", "Synth", "Market", "Comp", "Planner", "Fin", "Persona"][i]}</span></div>)}</div></section></AppShell>);
// }

//------------------------------------------------------------------------------------------------------------------------------------------------


import { BarChart3, ChevronRight, Download, FileText, Gauge, LineChart, MoreHorizontal, PieChart, Search, ShieldCheck, Sparkles, TrendingUp, Users } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { AppShell, PageHeading, SectionTitle } from "@/components/AppShell";
import { api, HistoryItem, AnalyticsResponse } from "@/lib/api";

const sampleReports: HistoryItem[] = [
  { id: "demo-1", query: "Strategic Market Entry Analysis: Quantum Computing as a Service", status: "completed", timestamp: "2023-10-27T14:32:01Z" },
  { id: "demo-2", query: "Q3 Competitor Landscape Analysis: Telecom Infrastructure", status: "completed", timestamp: "2023-10-26T09:16:44Z" },
  { id: "demo-3", query: "Renewable Energy M&A Target Identification", status: "completed", timestamp: "2023-10-24T11:45:22Z" },
];

export function Reports() {
  const [reports, setReports] = useState<HistoryItem[]>(sampleReports);
  const [search, setSearch] = useState("");
  const totalReports = reports.length;

  const completedReports = reports.filter(
    (report) => report.status === "completed"
  ).length;

  const successRate =
    totalReports > 0
      ? Math.round((completedReports / totalReports) * 100)
      : 0;
  useEffect(() => { api.history().then(setReports).catch(() => undefined); }, []);
  const filtered = useMemo(() => reports.filter(r => r.query.toLowerCase().includes(search.toLowerCase())), [reports, search]);
  return (
    <AppShell>
      <PageHeading title="Executive Reports" description="Review and share synthesized intelligence from your research swarms.">
        <button className="flex h-8 items-center gap-2 bg-[#b5c8ff] px-3 text-[10px] font-semibold text-[#121925]">
          <Download size={12} /> Export Library
        </button>
      </PageHeading>
      <div className="mb-5 grid gap-3 sm:grid-cols-3">
        <Metric
          icon={FileText}
          label="Total Reports"
          value={String(totalReports)}
          trend="Reports stored in history"
        />

        <Metric
          icon={ShieldCheck}
          label="Completed"
          value={`${successRate}%`}
          trend={`${completedReports} completed reports`}
        />

        <Metric
          icon={Gauge}
          label="Latest Status"
          value={reports[0]?.status ?? "N/A"}
          trend="Most recent report"
        />
      </div>
      <section className="rounded border border-[#303743] bg-[#171c23]">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#303743] p-4">
          <SectionTitle icon={FileText}>Report Library</SectionTitle>
          <div className="flex h-8 w-full max-w-xs items-center gap-2 border border-[#303743] bg-[#10151b] px-2.5 text-[#7d8795]">
            <Search size={13} />
            <input
              value={search}
              onChange={e => setSearch(e.target.value)}
              placeholder="Search reports..."
              className="w-full bg-transparent text-[10px] text-white outline-none placeholder:text-[#697484]"
            />
          </div>
        </div>
        <div className="divide-y divide-[#2a313b]">
          {filtered.map((report, i) => (
            <div key={report.id} className="flex flex-wrap items-center gap-4 p-4 transition hover:bg-[#1c222b]">
              <div className="grid h-9 w-9 place-items-center border border-[#35435d] bg-[#172131] text-[#a7bcff]">
                <FileText size={15} />
              </div>
              <div className="min-w-[220px] flex-1">
                <Link to={`/reports/${report.id}`} className="text-[12px] text-[#e7ebf3] hover:text-[#b7c9ff]">
                  {report.query}
                </Link>
                <div className="mt-1 text-[9px] text-[#788393]">
                  RPT-{report.id.slice(-6).toUpperCase()} · Generated {new Date(report.timestamp).toLocaleDateString()}
                </div>
              </div>
              <span className="rounded-sm bg-[#12342d] px-2 py-1 text-[8px] uppercase text-[#6edbb0]">
                ● {report.status}
              </span>
              <div className="hidden w-24 sm:block">
                <div className="text-[9px] text-[#7c8796]">Confidence</div>
                <div className="mt-1 flex items-center gap-2 text-[10px]">
                  94.2%{" "}
                  <span className="h-1 flex-1 bg-[#293641]">
                    <span className="block h-full w-[94%] bg-[#5ee5b1]" />
                  </span>
                </div>
              </div>
              <Link to={`/reports/${report.id}`} className="text-[#8f9aaa]">
                <ChevronRight size={16} />
              </Link>
            </div>
          ))}
        </div>
        <div className="flex justify-between border-t border-[#303743] px-4 py-3 text-[9px] text-[#7d8796]">
          <span>Showing {filtered.length} reports</span>
          <span>
            {filtered.length} of {reports.length} reports
          </span>
        </div>
      </section>
    </AppShell>
  );
}

function Metric({
  icon: Icon,
  label,
  value,
  trend,
}: {
  icon: React.ElementType;
  label: string;
  value: string;
  trend: string;
}) {
  return (
    <div className="rounded border border-[#303743] bg-[#171c23] p-4">
      <div className="flex items-center justify-between text-[9px] uppercase tracking-[.08em] text-[#818b9b]">
        <span>{label}</span>
        <Icon size={13} className="text-[#a1b8ff]" />
      </div>
      <div className="mt-2 text-2xl font-semibold tracking-[-.04em]">{value}</div>
      <div className="mt-1 text-[9px] text-[#5ed4a8]">↗ {trend}</div>
    </div>
  );
}

export function Analytics() {
  const [reports, setReports] = useState<HistoryItem[]>([]);
  const [analytics, setAnalytics] = useState<AnalyticsResponse | null>(null);
  useEffect(() => {
    api.history().then(setReports).catch(() => { });

    api.analytics().then(setAnalytics).catch(() => { });
  }, []);

  // const totalReports = reports.length;

  // const completedReports = reports.filter(
  //   (report) => report.status === "completed"
  // ).length;

  // const failedReports = reports.filter(
  //   (report) => report.status === "failed"
  // ).length;
  const chartData =
    analytics?.reports_over_time.map((point) => ({
      label: point.date,
      value: point.count,
    })) ?? [];

  const maxValue = Math.max(
    ...chartData.map((point) => point.value),
    1
  );
  const agentData = analytics
    ? Object.entries(analytics.agent_execution).map(([name, count]) => ({
      name,
      count,
    }))
    : [];

  const industryData = [...(analytics?.industry_distribution ?? [])].sort(
    (a, b) => b.count - a.count
  );

  const totalIndustry = industryData.reduce(
    (sum, item) => sum + item.count,
    0
  );

  const colors = [
    "#55d9aa",
    "#b8ccff",
    "#efb35a",
    "#3a414d",
    "#7c9cff",
    "#f08b8b",
  ];

  let current = 0;

  const gradient = industryData
    .map((item, index) => {
      const start = current;
      const end =
        current + (item.count / Math.max(totalIndustry, 1)) * 100;

      current = end;

      return `${colors[index % colors.length]} ${start}% ${end}%`;
    })
    .join(", ");

  const topIndustry = industryData[0];

  const maxAgentCount = Math.max(
    ...agentData.map((agent) => agent.count),
    1
  );

  // const successRate =
  //   totalReports > 0
  //     ? Math.round((completedReports / totalReports) * 100)
  //     : 0;

  return (
    <AppShell>
      <PageHeading title="Analytics Intelligence" description="System-wide performance and research telemetry.">
        <div className="flex gap-2">
          <button className="h-8 border border-[#303743] px-3 text-[10px]">Last 30 Days</button>
          <button className="flex h-8 items-center gap-2 border border-[#303743] px-3 text-[10px]">
            <Download size={11} /> Export
          </button>
        </div>
      </PageHeading>
      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-5">
        <Metric
          icon={FileText}
          label="Total Reports"
          value={String(analytics?.total_reports ?? 0)}
          trend="Reports stored in history"
        />

        <Metric
          icon={Gauge}
          label="Success Rate"
          value={`${analytics?.success_rate ?? 0}%`}
          trend={`${analytics?.completed_reports ?? 0} completed`}
        />

        <Metric
          icon={BarChart3}
          label="Failed Reports"
          value={String(analytics?.failed_reports ?? 0)}
          trend="Research runs"
        />

        <Metric
          icon={PieChart}
          label="Average Confidence"
          value={`${Math.round((analytics?.average_confidence ?? 0) * 100)}%`}
          trend="Across completed reports"
        />

        <Metric
          icon={Sparkles}
          label="Planner Runs"
          value={String(analytics?.agent_execution?.planner ?? 0)}
          trend="Planner executions"
        />
      </div>
      <div className="mt-4 grid gap-3 xl:grid-cols-[1.7fr_1fr]">
        <section className="rounded border border-[#303743] bg-[#171c23] p-4">
          <SectionTitle icon={LineChart} action={<MoreHorizontal size={15} className="text-[#8a95a4]" />}>
            Research Volume Trends
          </SectionTitle>
          <div className="relative mt-5 h-52 overflow-hidden border-b border-l border-[#303743] bg-[linear-gradient(to_bottom,transparent_24%,#2a313b_25%,transparent_26%,transparent_49%,#2a313b_50%,transparent_51%,transparent_74%,#2a313b_75%,transparent_76%)]">
            <div className="absolute inset-x-3 bottom-0 flex h-[90%] items-end justify-between gap-1">
              {chartData.map((point) => (
                <div
                  key={point.label}
                  className="group relative flex h-full flex-1 items-end"
                >
                  <div
                    className="w-full rounded-t-sm bg-gradient-to-t from-[#25385c] to-[#6598ff] opacity-90 transition group-hover:from-[#395d9e]"
                    style={{
                      height: `${(point.value / maxValue) * 100}%`,
                    }}
                  />
                </div>
              ))}
            </div>
            <div className="absolute left-2 top-0 text-[8px] text-[#6f7b8b]">100</div>
            <div className="absolute left-2 top-1/2 text-[8px] text-[#6f7b8b]">50</div>
            <div className="absolute bottom-2 left-2 text-[8px] text-[#6f7b8b]">0</div>
          </div>
          <div className="mt-2 flex justify-between pl-6 text-[8px] text-[#748091]">
            {chartData.map((point) => (
              <span key={point.label}>
                {new Date(point.label).toLocaleDateString(undefined, {
                  month: "short",
                  day: "numeric",
                })}
              </span>
            ))}
          </div>
        </section>
        <section className="rounded border border-[#303743] bg-[#171c23] p-4">
          <SectionTitle icon={PieChart}>Industry Distribution</SectionTitle>
          <div
            className="mx-auto mt-5 grid h-40 w-40 place-items-center rounded-full"
            style={{
              background: `conic-gradient(${gradient})`,
            }}
          >
            <div className="grid h-24 w-24 place-items-center rounded-full bg-[#171c23] text-center">
              <strong className="text-2xl">
                {topIndustry
                  ? `${Math.round((topIndustry.count / totalIndustry) * 100)}%`
                  : "0%"}
              </strong>

              <span className="text-[9px] text-[#8e99a8]">
                {topIndustry?.name ?? "N/A"}
              </span>
            </div>
          </div>
          <div className="mt-5 grid grid-cols-2 gap-2 text-[9px] text-[#a7afbc]">
            {industryData.map((industry, index) => (
              <span key={industry.name}>
                <i
                  className="mr-1.5 inline-block h-1.5 w-1.5"
                  style={{
                    backgroundColor: colors[index % colors.length],
                  }}
                />

                {industry.name}

                <b className="float-right">
                  {Math.round(
                    (industry.count / Math.max(totalIndustry, 1)) * 100
                  )}
                  %
                </b>
              </span>
            ))}
          </div>
        </section>
      </div>
      <section className="mt-3 rounded border border-[#303743] bg-[#171c23] p-4">
        <SectionTitle icon={Users} action={<span className="text-[9px] text-[#7e8999]">Top 10 Active Models</span>}>
          Agent Execution Frequency
        </SectionTitle>
        <div className="mt-5 grid h-32 grid-cols-8 items-end gap-3 border-b border-[#303743] px-4">
          {agentData.map((agent) => (
            <div
              key={agent.name}
              className="flex h-full flex-col items-center justify-end gap-2"
            >
              <div
                className="w-full max-w-12 rounded-t bg-[#526eaa]"
                style={{
                  height: `${(agent.count / maxAgentCount) * 100}%`,
                }}
              />

              <span className="text-[8px] capitalize text-[#778292]">
                {agent.name}
              </span>
            </div>
          ))}
        </div>
      </section>
    </AppShell>
  );
}