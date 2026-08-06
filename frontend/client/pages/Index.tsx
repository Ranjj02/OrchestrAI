// import { ArrowUpRight, CheckCircle2, ChevronRight, Clock3, FileText, Loader2, Network, Search, ShieldAlert, Sparkles, Target, TrendingUp, Users } from "lucide-react";
// import { useState } from "react";
// import { Link, useNavigate } from "react-router-dom";
// import { AppShell, PageHeading, SectionTitle } from "@/components/AppShell";
// import { api, Report, ResearchResponse } from "@/lib/api";

// const swarms = [
//   { title: "Supply Chain Vulnerabilities in SEA", id: "RSCH-8A19", status: "Compiling", progress: 78, color: "#4ed5aa", tags: ["Data Agent", "Analysis Agent"] },
//   { title: "Q4 Competitor Pricing Strategy", id: "RSCH-891B", status: "Finalizing Report", progress: 95, color: "#71a2ff", tags: ["Competitor Agent", "Report Agent"] },
// ];
// const [loading, setLoading] = useState(false);

// function ReportPreview({ report }: { report: Report }) { const data = report.data || {}; return <div className="mt-6 rounded border border-[#303743] bg-[#171c23] p-5"><div className="mb-4 flex items-center justify-between"><span className="flex items-center gap-2 text-[11px] text-[#72dfb0]"><CheckCircle2 size={14} /> Research complete</span><span className="text-[10px] text-[#8c98a8]">Confidence {Math.round((report.confidence || 0) * 100)}%</span></div><h2 className="text-xl font-semibold">Executive Intelligence Report</h2><p className="mt-2 text-xs leading-6 text-[#aeb6c3]">{data.executive_summary || report.summary || "Your report is ready for review."}</p><div className="mt-5 grid gap-3 md:grid-cols-2">{[["Market Analysis", data.market_analysis, TrendingUp], ["Competitor Landscape", data.competitor_landscape, Users], ["Risk Analysis", data.risk_analysis, ShieldAlert], ["Recommendation", data.recommendation, Target]].map(([title, text, Icon]) => <div className="border border-[#2d3541] bg-[#11161d] p-4" key={title as string}><div className="flex items-center gap-2 text-[11px] font-medium text-[#dbe3f2]"><Icon size={14} className="text-[#9eb8ff]" />{title as string}</div><p className="mt-2 text-[11px] leading-5 text-[#8f99a8]">{(text as string) || "Awaiting section data from the orchestration service."}</p></div>)}</div></div> }

// function Dashboard() { const [query, setQuery] = useState(""); const [loading, setLoading] = useState(false); const [error, setError] = useState(""); const [result, setResult] = useState<ResearchResponse | null>(null); const navigate = useNavigate(); const submit = async (e: React.FormEvent) => { e.preventDefault(); if (!query.trim() || loading) return; setLoading(true); setError(""); setResult(null); try { const response = await api.research(query.trim()); setResult(response); } catch (err) { setError(err instanceof Error ? err.message : "Something went wrong. Please try again."); } finally { setLoading(false); } }; return <AppShell><PageHeading title="Business Intelligence Powered by Autonomous AI Agents" description="Transform complex business questions into structured executive reports using multiple AI specialists." /><section className="rounded border border-[#303743] bg-[#1b2028] p-5 shadow-[0_12px_35px_rgba(0,0,0,.14)] md:p-6"><div className="max-w-3xl"><div className="mb-5 flex items-center gap-2 text-[10px] uppercase tracking-[.14em] text-[#90a0b8]"><span className="h-1.5 w-1.5 rounded-full bg-[#5ee5b1] shadow-[0_0_8px_#5ee5b1]" /> Orchestration command center</div><h2 className="max-w-2xl text-[27px] font-semibold leading-[1.12] tracking-[-.045em] md:text-[36px]">Ask the question your next decision depends on.</h2><p className="mt-3 max-w-xl text-[12px] leading-5 text-[#9da6b5]">OrchestrAI coordinates research, competitive intelligence, risk analysis, and synthesis into one confident point of view.</p><form onSubmit={submit} className="mt-6 flex max-w-2xl flex-col gap-2 sm:flex-row"><div className="flex h-11 flex-1 items-center gap-3 border border-[#39414f] bg-[#0c1016] px-3 text-[#7e8898] focus-within:border-[#91aeff]"><Search size={16} /><input value={query} onChange={e => setQuery(e.target.value)} placeholder="Should Tesla expand battery manufacturing in India?" className="w-full bg-transparent text-[12px] text-white outline-none placeholder:text-[#626d7d]" /></div><button disabled={loading || !query.trim()} className="flex h-11 items-center justify-center gap-2 bg-[#b5c8ff] px-5 text-[11px] font-semibold text-[#121925] transition hover:bg-[#d2dcff] disabled:cursor-not-allowed disabled:opacity-50">{loading ? <><Loader2 size={14} className="animate-spin" /> Orchestrating...</> : <>Start Research <ArrowUpRight size={14} /></>}</button></form>{error && <p className="mt-3 text-[11px] text-[#f5a6a6]">{error}</p>}<div className="mt-4 flex flex-wrap items-center gap-3 text-[10px] text-[#7e8999]"><Link to="/history" className="border border-[#39414f] px-2.5 py-1.5 hover:text-white">↻ Browse History</Link><span className="flex items-center gap-1.5"><span className="h-1.5 w-1.5 rounded-full bg-[#5ee5b1]" /> 4 Agent Swarms Available</span></div></div></section>{result?.report && <ReportPreview report={result.report} />}<div className="mt-6 grid gap-3 lg:grid-cols-[1.65fr_1fr]"><section className="rounded border border-[#303743] bg-[#171c23] p-4"><SectionTitle icon={Network} action={<Link to="/new-research" className="text-[10px] text-[#b5c8ff]">View All <ChevronRight size={11} className="inline" /></Link>}>Active Research Swarms</SectionTitle><div className="mt-3 space-y-2">{swarms.map(s => <div key={s.id} className="border border-[#303743] bg-[#11161d] p-3"><div className="flex items-start justify-between gap-3"><div><h3 className="text-[11px] text-[#e0e5ee]">{s.title}</h3><p className="mt-1 text-[9px] text-[#788292]">ID: {s.id} · Initiated {s.id === "RSCH-8A19" ? "2h" : "5h"} ago</p></div><span className="whitespace-nowrap border border-[#31554d] bg-[#142d2a] px-2 py-1 text-[8px] text-[#74d8b1]">● {s.status}</span></div><div className="mt-3 flex items-center justify-between text-[9px] text-[#8792a2]"><span>Progress</span><span>{s.progress}%</span></div><div className="mt-1 h-1 bg-[#29313c]"><div className="h-full" style={{ width: `${s.progress}%`, backgroundColor: s.color }} /></div><div className="mt-2 flex gap-1.5">{s.tags.map(t => <span key={t} className="rounded-sm bg-[#202732] px-2 py-1 text-[8px] text-[#a4adbc]">{t}</span>)}</div></div>)}</div></section><section className="rounded border border-[#303743] bg-[#171c23] p-4"><SectionTitle icon={TrendingUp}>Market Signals</SectionTitle><div className="mt-3 space-y-2"><div className="border border-[#303743] bg-[#11161d] p-3"><div className="flex gap-3"><span className="text-[#efb35a]">◈</span><div><h3 className="text-[10px] text-[#e5e8ef]">Semiconductor Yields</h3><p className="mt-1 text-[9px] text-[#7f8998]">Anomalous production drops detected in key TSMC nodes.</p></div></div></div><div className="border border-[#303743] bg-[#11161d] p-3"><div className="flex gap-3"><span className="text-[#71a2ff]">▦</span><div><h3 className="text-[10px] text-[#e5e8ef]">Eurozone Rate Speculation</h3><p className="mt-1 text-[9px] text-[#7f8998]">Sentiment analysis across financial nodes indicates higher...</p></div></div></div><div className="mt-3 grid grid-cols-2 divide-x divide-[#303743] border border-[#303743] bg-[#11161d] p-4 text-center"><div><div className="text-[9px] text-[#7f8998]">AI Agent System Status</div><div className="mt-2 text-2xl font-semibold">12 <span className="text-[#687384]">|</span> 8</div><div className="text-[9px] text-[#7f8998]">Active &nbsp;&nbsp; Idle</div></div><div className="flex items-center justify-center"><Clock3 size={23} className="text-[#8faeff]" /></div></div></div></section></div></AppShell> }

// export default Dashboard;

import {
  ArrowUpRight,
  CheckCircle2,
  ChevronRight,
  Clock3,
  Loader2,
  Network,
  Search,
  ShieldAlert,
  Target,
  TrendingUp,
  Users,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AppShell, PageHeading, SectionTitle } from "@/components/AppShell";
import { toast } from "@/hooks/use-toast";
import {
  api,
  Report,
  ResearchResponse,
  HistoryItem,
  AnalyticsResponse,
} from "@/lib/api";

function ReportPreview({ report }: { report: Report }) {
  const data = report.data || {};
  return (
    <div className="mt-6 rounded border border-[#303743] bg-[#171c23] p-5">
      <div className="mb-4 flex items-center justify-between">
        <span className="flex items-center gap-2 text-[11px] text-[#72dfb0]">
          <CheckCircle2 size={14} /> Research complete
        </span>
        <span className="text-[10px] text-[#8c98a8]">
          Confidence {Math.round((report.confidence || 0) * 100)}%
        </span>
      </div>
      <h2 className="text-xl font-semibold">Executive Intelligence Report</h2>
      <p className="mt-2 text-xs leading-6 text-[#aeb6c3]">
        {data.executive_summary ||
          report.summary ||
          "Your report is ready for review."}
      </p>
      <div className="mt-5 grid gap-3 md:grid-cols-2">
        {(
          [
            ["Market Analysis", data.market_analysis, TrendingUp],
            ["Competitor Landscape", data.competitor_landscape, Users],
            ["Risk Analysis", data.risk_analysis, ShieldAlert],
            ["Recommendation", data.recommendation, Target],
          ] as const
        ).map(([title, text, Icon]) => (
          <div
            className="border border-[#2d3541] bg-[#11161d] p-4"
            key={title}
          >
            <div className="flex items-center gap-2 text-[11px] font-medium text-[#dbe3f2]">
              <Icon size={14} className="text-[#9eb8ff]" />
              {title}
            </div>
            <p className="mt-2 text-[11px] leading-5 text-[#8f99a8]">
              {(text as string) ||
                "Awaiting section data from the orchestration service."}
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}

function Dashboard() {
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<ResearchResponse | null>(null);
  const navigate = useNavigate();
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const [analytics, setAnalytics] = useState<AnalyticsResponse | null>(null);
  const topIndustry = analytics?.industry_distribution?.[0];

  const secondIndustry = analytics?.industry_distribution?.[1];

  const totalAgentRuns = analytics
    ? Object.values(analytics.agent_execution).reduce(
      (sum, value) => sum + value,
      0
    )
    : 0;
  useEffect(() => {
    api.history().then(setHistory).catch(() => { });
    api.analytics().then(setAnalytics).catch(() => { });
  }, []);

  const recentReports = history.slice(0, 2);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim() || loading) return;

    setLoading(true);
    setError("");
    setResult(null);

    try {
      const response = await api.research(query.trim());
      setResult(response);

      toast({
        title: "Research Complete",
        description: "Executive report generated successfully.",
      });

      // Optional: auto-navigate if backend returns history_id
      if (response.history_id) {
        navigate(`/reports/${response.history_id}`);
      }
    } catch (err) {
      const message =
        err instanceof Error ? err.message : "Unexpected error";
      setError(message);
      toast({
        variant: "destructive",
        title: "Research Failed",
        description: message,
      });
    } finally {
      setLoading(false);
    }
  };

  return (
    <AppShell>
      <PageHeading
        title="Business Intelligence Powered by Autonomous AI Agents"
        description="Transform complex business questions into structured executive reports using multiple AI specialists."
      />
      <section className="rounded border border-[#303743] bg-[#1b2028] p-5 shadow-[0_12px_35px_rgba(0,0,0,.14)] md:p-6">
        <div className="max-w-3xl">
          <div className="mb-5 flex items-center gap-2 text-[10px] uppercase tracking-[.14em] text-[#90a0b8]">
            <span className="h-1.5 w-1.5 rounded-full bg-[#5ee5b1] shadow-[0_0_8px_#5ee5b1]" />{" "}
            Orchestration command center
          </div>
          <h2 className="max-w-2xl text-[27px] font-semibold leading-[1.12] tracking-[-.045em] md:text-[36px]">
            Ask the question your next decision depends on.
          </h2>
          <p className="mt-3 max-w-xl text-[12px] leading-5 text-[#9da6b5]">
            OrchestrAI coordinates research, competitive intelligence, risk
            analysis, and synthesis into one confident point of view.
          </p>
          <form
            onSubmit={submit}
            className="mt-6 flex max-w-2xl flex-col gap-2 sm:flex-row"
          >
            <div className="flex h-11 flex-1 items-center gap-3 border border-[#39414f] bg-[#0c1016] px-3 text-[#7e8898] focus-within:border-[#91aeff]">
              <Search size={16} />
              <input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Should Tesla expand battery manufacturing in India?"
                className="w-full bg-transparent text-[12px] text-white outline-none placeholder:text-[#626d7d]"
              />
            </div>
            <button
              disabled={loading || !query.trim()}
              className="flex h-11 items-center justify-center gap-2 bg-[#b5c8ff] px-5 text-[11px] font-semibold text-[#121925] transition hover:bg-[#d2dcff] disabled:cursor-not-allowed disabled:opacity-50"
            >
              {loading ? (
                <>
                  <Loader2 size={14} className="animate-spin" /> Researching...
                </>
              ) : (
                <>
                  Start Research <ArrowUpRight size={14} />
                </>
              )}
            </button>
          </form>
          {error && (
            <p className="mt-3 text-[11px] text-[#f5a6a6]">{error}</p>
          )}
          <div className="mt-4 flex flex-wrap items-center gap-3 text-[10px] text-[#7e8999]">
            <Link
              to="/history"
              className="border border-[#39414f] px-2.5 py-1.5 hover:text-white"
            >
              ↻ Browse History
            </Link>
            <span className="flex items-center gap-1.5">
              <span className="h-1.5 w-1.5 rounded-full bg-[#5ee5b1]" /> 
              {analytics
                ? `${Object.keys(analytics.agent_execution).length} Agent Types Available`
                : "Loading..."}
            </span>
          </div>
        </div>
      </section>

      {result?.report && <ReportPreview report={result.report} />}

      <div className="mt-6 grid gap-3 lg:grid-cols-[1.65fr_1fr]">
        <section className="rounded border border-[#303743] bg-[#171c23] p-4">
          <SectionTitle
            icon={Network}
            action={
              <Link to="/new-research" className="text-[10px] text-[#b5c8ff]">
                View All <ChevronRight size={11} className="inline" />
              </Link>
            }
          >
            Active Research Swarms
          </SectionTitle>
          <div className="mt-3 space-y-2">
            {recentReports.map((report) => (
              <div
                key={report.id}
                className="border border-[#303743] bg-[#11161d] p-3"
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h3 className="text-[11px] text-[#e0e5ee]">
                      {report.query}
                    </h3>
                    <p className="mt-1 text-[9px] text-[#788292]">
                      ID: RPT-{report.id.slice(-6).toUpperCase()} · Initiated{" "}
                      {report.timestamp
                        ? new Date(report.timestamp).toLocaleDateString()
                        : "—"}
                    </p>
                  </div>
                  <span className="whitespace-nowrap border border-[#31554d] bg-[#142d2a] px-2 py-1 text-[8px] text-[#74d8b1]">
                    ● {report.status}
                  </span>
                </div>
                <div className="mt-3 flex items-center justify-between text-[9px] text-[#8792a2]">
                  <span>Status</span>
                  <span>{report.status}</span>
                </div>
                <div className="mt-1 h-1 bg-[#29313c]">
                  <div
                    className="h-full"
                    style={{
                      width: "100%",
                      backgroundColor: "#5ee5b1",
                    }}
                  />
                </div>
                <div className="mt-2 flex gap-1.5">
                  {[
                    "Planner",
                    "Research",
                    "Competitor",
                    "Risk",
                    "Report",
                  ].map((agent) => (
                    <span
                      key={agent}
                      className="rounded-sm bg-[#202732] px-2 py-1 text-[8px] text-[#a4adbc]"
                    >
                      {agent}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </section>

        <section className="rounded border border-[#303743] bg-[#171c23] p-4">
          <SectionTitle icon={TrendingUp}>Market Signals</SectionTitle>
          <div className="mt-3 space-y-2">
            <div className="border border-[#303743] bg-[#11161d] p-3">
              <div className="flex gap-3">
                <span className="text-[#efb35a]">◈</span>
                <div>
                  <h3 className="text-[10px] text-[#e5e8ef]">
                    Top Industry
                  </h3>

                  <p className="mt-1 text-[9px] text-[#7f8998]">
                    {topIndustry
                      ? `${topIndustry.name} (${topIndustry.count} reports)`
                      : "No analytics available"}
                  </p>
                </div>
              </div>
            </div>
            <div className="border border-[#303743] bg-[#11161d] p-3">
              <div className="flex gap-3">
                <span className="text-[#71a2ff]">▦</span>
                <div>
                  <h3 className="text-[10px] text-[#e5e8ef]">
                    Second Largest Industry
                  </h3>

                  <p className="mt-1 text-[9px] text-[#7f8998]">
                    {secondIndustry
                      ? `${secondIndustry.name} (${secondIndustry.count} reports)`
                      : "No additional data"}
                  </p>
                </div>
              </div>
            </div>
            <div className="mt-3 grid grid-cols-2 divide-x divide-[#303743] border border-[#303743] bg-[#11161d] p-4 text-center">
              <div>
                <div className="text-[9px] text-[#7f8998]">
                  AI Agent System Status
                </div>
                <div className="mt-2 text-2xl font-semibold">
                  {analytics?.completed_reports ?? 0} <span className="text-[#687384]">|</span> {totalAgentRuns}
                </div>
                <div className="text-[9px] text-[#7f8998]">
                  Completed &nbsp;&nbsp;  Agent Runs
                </div>
              </div>
              <div className="flex items-center justify-center">
                <Clock3 size={23} className="text-[#8faeff]" />
              </div>
            </div>
          </div>
        </section>
      </div>
    </AppShell>
  );
}

export default Dashboard;