import { useQuery } from "@tanstack/react-query";
import { ArrowUpRight, Network, Search } from "lucide-react";
import { useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AppShell, PageHeading, SectionTitle } from "@/components/AppShell";
import { Button, ErrorNote, Panel, StatusBadge } from "@/components/bits";
import { api } from "@/lib/api";
import { isActive } from "@/lib/format";

const STEPS = [
  ["Check", "Asks you if the question is too vague"],
  ["Plan", "Splits it into tasks, and a critic reviews them"],
  ["Research", "Agents search the web in parallel"],
  ["Fill gaps", "Adds tasks when something is missing"],
  ["Report", "Writes with sources, then gets reviewed"],
];

export default function Dashboard() {
  const navigate = useNavigate();
  const [query, setQuery] = useState("");
  const [reviewPlan, setReviewPlan] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);
  // The same key for a repeated click, so that it cannot start two jobs
  const key = useRef(Math.random().toString(36).slice(2) + Date.now());

  const recent = useQuery({
    queryKey: ["jobs", "recent"],
    queryFn: () => api.list({ pageSize: 5 }),
    refetchInterval: (q) => (q.state.data?.items.some((j) => isActive(j.status)) ? 5000 : false),
  });

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const job = await api.start(query.trim(), reviewPlan, key.current);
      navigate(`/reports/${job.id}`);
    } catch (e) {
      setError(e);
      setBusy(false);
    }
  };

  return (
    <AppShell>
      <PageHeading title="Ask the question your next decision depends on"
        description="A team of AI agents researches it and writes a report with sources you can check." />
      <Panel className="bg-[#1b2028] md:p-6">
        <form onSubmit={submit}>
          <div className="flex flex-col gap-2 sm:flex-row">
            <label className="flex h-12 flex-1 items-center gap-3 rounded border border-[#39414f] bg-[#0c1016] px-3 text-[#7e8898] focus-within:border-[#91aeff]">
              <Search size={16} />
              <input value={query} onChange={(e) => setQuery(e.target.value)} minLength={5} maxLength={500} required
                aria-label="Research question" placeholder="Should Starbucks expand into Tier-2 cities in India?"
                className="w-full bg-transparent text-sm text-white outline-none placeholder:text-[#7e8898]" />
            </label>
            <Button type="submit" kind="primary" busy={busy} disabled={query.trim().length < 5} className="h-12 px-6 text-sm">
              Start research <ArrowUpRight size={15} />
            </Button>
          </div>
          <label className="mt-3 flex w-fit cursor-pointer items-center gap-2 text-xs text-[#aeb7c5]">
            <input type="checkbox" checked={reviewPlan} onChange={(e) => setReviewPlan(e.target.checked)} className="h-4 w-4 accent-[#b5c8ff]" />
            Let me approve the plan before the agents start
          </label>
          <div className="mt-3"><ErrorNote error={error} /></div>
        </form>
        <ol className="mt-5 grid gap-px overflow-hidden rounded border border-[#303743] bg-[#303743] sm:grid-cols-5">
          {STEPS.map(([name, text], i) => (
            <li key={name} className="bg-[#151a21] p-3">
              <strong className="text-xs text-[#dbe3f2]">{i + 1}. {name}</strong>
              <p className="mt-1 text-xs leading-5 text-[#929baa]">{text}</p>
            </li>
          ))}
        </ol>
      </Panel>

      <Panel className="mt-5">
        <SectionTitle icon={Network} action={<Link to="/history" className="text-xs text-[#b5c8ff] hover:underline">View all</Link>}>
          Recent research
        </SectionTitle>
        <div className="mt-2"><ErrorNote error={recent.error} /></div>
        {recent.data?.items.length === 0 && (
          <p className="py-8 text-center text-sm text-[#929baa]">Your research will appear here.</p>
        )}
        <ul className="divide-y divide-[#2a313b]">
          {recent.data?.items.map((job) => (
            <li key={job.id}>
              <Link to={`/reports/${job.id}`} className="flex items-center justify-between gap-4 py-3 hover:text-[#b7c9ff]">
                <span className="min-w-0">
                  <span className="block truncate text-sm">{job.query}</span>
                  <span className="text-xs text-[#8c96a6]">{new Date(job.created_at).toLocaleString()}</span>
                </span>
                <StatusBadge status={job.status} />
              </Link>
            </li>
          ))}
        </ul>
      </Panel>
    </AppShell>
  );
}
