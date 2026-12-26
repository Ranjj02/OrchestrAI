import { CalendarDays, Download, Eye, Filter, Loader2, Search, Trash2 } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AppShell, PageHeading } from "@/components/AppShell";
import { api, HistoryItem } from "@/lib/api";

const mockHistory: HistoryItem[] = [
  { id: "demo-1", query: "Q3 Competitor Landscape Analysis: Telecom Infrastructure", status: "completed", timestamp: "2023-10-27T14:32:01Z" },
  { id: "demo-2", query: "Predictive Modeling: Supply Chain Disruption Risk", status: "failed", timestamp: "2023-10-26T09:16:44Z" },
  { id: "demo-3", query: "Sentiment Analysis: Product Launch Campaign", status: "partial", timestamp: "2023-10-25T18:02:10Z" },
  { id: "demo-4", query: "M&A Target Identification: Renewable Energy", status: "completed", timestamp: "2023-10-24T11:45:22Z" },
];

export default function History() {
  const [items, setItems] = useState<HistoryItem[]>([]); const [search, setSearch] = useState(""); const [loading, setLoading] = useState(true); const [error, setError] = useState(""); const load = async () => { setLoading(true); try { setItems(await api.history()); setError(""); } catch (e) { setItems(mockHistory); setError(e instanceof Error ? "Showing sample telemetry while the backend is unavailable." : ""); } finally { setLoading(false); } }; useEffect(() => { load(); }, []); const filtered = useMemo(() => items.filter(item => item.query.toLowerCase().includes(search.toLowerCase())), [items, search]); const remove = async (id: string) => {
    try {
      await api.deleteHistory(id);
      await load();
    } catch {
      setError("We couldn’t delete that report. Please try again.");
    }
  };  return <AppShell><PageHeading eyebrow="Workspace / History" title="Research History" description="Access, analyze, and retrieve past multi-agent research syntheses and market telemetry data."><div className="flex gap-2"><button className="flex h-8 items-center gap-2 border border-[#303743] px-3 text-[10px] text-[#cbd2df]"><Filter size={12} /> Status: All</button><button className="flex h-8 items-center gap-2 border border-[#303743] px-3 text-[10px] text-[#cbd2df]"><CalendarDays size={12} /> Last 30 Days</button></div></PageHeading><div className="mb-3 flex flex-wrap items-center justify-between gap-3"><div className="flex h-8 w-full max-w-xs items-center gap-2 border border-[#303743] bg-[#11161d] px-2.5 text-[#7d8797]"><Search size={13} /><input value={search} onChange={e => setSearch(e.target.value)} placeholder="Search research queries..." className="w-full bg-transparent text-[10px] text-white outline-none placeholder:text-[#657080]" /></div><button className="flex h-8 items-center gap-2 border border-[#303743] px-3 text-[10px] text-[#cbd2df]"><Download size={12} /> Export CSV</button></div>{error && <div className="mb-3 border border-[#665035] bg-[#2b2115] px-3 py-2 text-[10px] text-[#e5b66b]">{error}</div>}<div className="overflow-hidden rounded border border-[#303743] bg-[#171c23]"><div className="grid grid-cols-[110px_1fr_110px_100px_90px] gap-3 border-b border-[#303743] bg-[#1f242d] px-4 py-3 text-[9px] uppercase tracking-[.08em] text-[#858f9e]"><span>Date ↓</span><span>Research Query</span><span>Status</span><span>Confidence</span><span>Actions</span></div>{loading ? <div className="flex items-center justify-center gap-2 py-16 text-xs text-[#8e98a8]"><Loader2 size={14} className="animate-spin" /> Loading history...</div> : filtered.map(item => <div key={item.id} className="grid grid-cols-[110px_1fr_110px_100px_90px] items-center gap-3 border-b border-[#2a313b] px-4 py-3 last:border-0"><span className="text-[9px] text-[#aeb6c2]">{new Date(item.timestamp).toISOString().slice(0, 10)}<br /><span className="text-[#707b8b]">{new Date(item.timestamp).toISOString().slice(11, 16)} UTC</span></span><span className="min-w-0"><Link to={`/reports/${item.id}`} className="block truncate text-[10px] text-[#e0e5ee] hover:text-[#b7c9ff]">{item.query}</Link><span className="text-[9px] text-[#778292]">Sources: SEC Filings, Market Reports, Public Data</span></span><span className={`w-fit rounded-sm px-2 py-1 text-[8px] uppercase ${item.status === "completed" ? "bg-[#12342d] text-[#68d5ae]" : item.status === "failed" ? "bg-[#3b2025] text-[#ef9da6]" : "bg-[#3d301b] text-[#e6b45b]"}`}>● {item.status}</span><span className="text-[10px] text-[#cbd2df]">{item.status === "failed" ? "—" : item.status === "partial" ? "78.5%" : "94.2%"} <span className="text-[#5ccda6]">▰</span></span><span className="flex items-center gap-2 text-[#8f9aaa]"><Link to={`/reports/${item.id}`} aria-label="View report"><Eye size={14} /></Link><button aria-label="Delete report" onClick={() => {
  if (window.confirm("Delete this report?")) {
    remove(item.id);
  }
  }}><Trash2 size={14} /></button></span></div>)}{!loading && filtered.length === 0 && <div className="py-16 text-center text-xs text-[#818b9b]">No research matches your search.</div>}<div className="flex items-center justify-between border-t border-[#303743] px-4 py-3 text-[9px] text-[#7e8998]"><span>Showing {filtered.length} of {items.length}</span><span>
    Last updated:{" "}
    {new Date().toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
    })}
  </span></div></div></AppShell> }
