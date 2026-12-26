import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, Search, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AppShell, PageHeading } from "@/components/AppShell";
import { Button, ErrorNote, StatusBadge } from "@/components/bits";
import { api, JobSummary, saveFile } from "@/lib/api";
import { duration, isActive, toCsv } from "@/lib/format";

const FILTERS = [
  ["", "All"], ["active", "In progress"], ["waiting", "Waiting for you"], ["completed", "Completed"],
  ["partial", "Partly complete"], ["failed", "Failed"], ["cancelled", "Cancelled"],
];
const PAGE_SIZE = 20;

/** All research, or with reportsOnly just the jobs that produced a report. */
export default function History({ reportsOnly = false }: { reportsOnly?: boolean }) {
  const queries = useQueryClient();
  const [page, setPage] = useState(1);
  const [typed, setTyped] = useState("");
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("");
  const status = reportsOnly ? "reports" : filter;

  useEffect(() => {
    const timer = setTimeout(() => { setSearch(typed); setPage(1); }, 300);
    return () => clearTimeout(timer);
  }, [typed]);

  const jobs = useQuery({
    queryKey: ["jobs", status, search, page],
    queryFn: () => api.list({ page, pageSize: PAGE_SIZE, status, search }),
    placeholderData: keepPreviousData,
    refetchInterval: (q) => (q.state.data?.items.some((j) => isActive(j.status)) ? 5000 : false),
  });
  const remove = useMutation({
    mutationFn: api.remove,
    onSuccess: () => {
      queries.invalidateQueries({ queryKey: ["jobs"] });
      queries.invalidateQueries({ queryKey: ["analytics"] });
    },
  });
  const exportCsv = useMutation({
    mutationFn: async () => {
      const items: JobSummary[] = [];
      for (let p = 1; ; p++) {
        const result = await api.list({ page: p, pageSize: 100, status, search });
        items.push(...result.items);
        if (items.length >= result.total || !result.items.length) break;
      }
      saveFile(new Blob(["\ufeff", toCsv(items)], { type: "text/csv" }), "orchestrai-research.csv");
    },
  });

  const total = jobs.data?.total ?? 0;
  const pages = Math.max(Math.ceil(total / PAGE_SIZE), 1);
  useEffect(() => { if (jobs.data && page > pages) setPage(pages); }, [jobs.data, page, pages]);

  return (
    <AppShell>
      <PageHeading title={reportsOnly ? "Reports" : "Research history"}
        description={reportsOnly ? "Research that produced a report." : "Everything you have asked, including unfinished research."}>
        <Button busy={exportCsv.isPending} disabled={!total} onClick={() => exportCsv.mutate()}><Download size={14} /> Export CSV</Button>
      </PageHeading>
      <div className="mb-3 flex flex-wrap gap-3">
        <label className="flex h-10 w-full max-w-sm items-center gap-2 rounded border border-[#303743] bg-[#11161d] px-3 text-[#8c96a6] focus-within:border-[#91aeff]">
          <Search size={15} />
          <input aria-label="Search questions" value={typed} maxLength={200} onChange={(e) => setTyped(e.target.value)}
            placeholder="Search questions" className="w-full bg-transparent text-sm text-white outline-none placeholder:text-[#7e8898]" />
        </label>
        {!reportsOnly && (
          <select aria-label="Status" value={filter} onChange={(e) => { setFilter(e.target.value); setPage(1); }}
            className="h-10 rounded border border-[#303743] bg-[#11161d] px-3 text-sm text-[#cbd2df]">
            {FILTERS.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
        )}
      </div>
      <div className="mb-3 space-y-2"><ErrorNote error={jobs.error} /><ErrorNote error={remove.error ?? exportCsv.error} /></div>
      <div className="relative overflow-x-auto rounded border border-[#303743] bg-[#171c23]">
        <table className="w-full min-w-[720px] text-left text-sm">
          <thead className="bg-[#1f242d] text-xs text-[#929baa]">
            <tr>{["Question", "Status", "Evidence", "Time", "Date", ""].map((h) => <th key={h} className="px-4 py-3 font-normal">{h || <span className="sr-only">Actions</span>}</th>)}</tr>
          </thead>
          <tbody className="divide-y divide-[#2a313b]">
            {jobs.data?.items.map((job) => (
              <tr key={job.id}>
                <td className="max-w-[380px] px-4 py-3"><Link to={`/reports/${job.id}`} className="block truncate hover:text-[#b7c9ff] hover:underline">{job.query}</Link></td>
                <td className="px-4"><StatusBadge status={job.status} /></td>
                <td className="px-4 tabular-nums text-[#cbd2df]">{job.evidence ? `${job.evidence.score} / 100` : "—"}</td>
                <td className="whitespace-nowrap px-4 tabular-nums text-[#aeb6c2]">{duration(job.duration_ms)}</td>
                <td className="whitespace-nowrap px-4 text-[#aeb6c2]">{new Date(job.created_at).toLocaleDateString()}</td>
                <td className="px-4">
                  <button aria-label={`Delete "${job.query}"`} className="rounded p-1.5 text-[#929baa] hover:bg-[#2b1a1d] hover:text-[#f2a7af]"
                    onClick={() => window.confirm("Delete this research and its report?") && remove.mutate(job.id)}>
                    <Trash2 size={15} />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {jobs.isLoading && <p className="py-14 text-center text-sm text-[#929baa]">Loading...</p>}
        {jobs.data && total === 0 && (
          <p className="py-14 text-center text-sm text-[#929baa]">{search || filter ? "Nothing matches." : "Nothing here yet."}</p>
        )}
      </div>
      <div className="mt-3 flex items-center justify-between text-xs text-[#929baa]">
        <span>{total} in total</span>
        {pages > 1 && (
          <span className="flex items-center gap-3">
            <Button disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</Button>
            Page {page} of {pages}
            <Button disabled={page >= pages} onClick={() => setPage(page + 1)}>Next</Button>
          </span>
        )}
      </div>
    </AppShell>
  );
}
