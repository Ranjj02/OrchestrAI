import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, Search, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AppShell, PageHeading } from "@/components/AppShell";
import { Button, ErrorNote, StatusBadge } from "@/components/bits";
import { api, JobSummary, saveFile } from "@/lib/api";
import { duration, isActive, toCsv } from "@/lib/format";

const FILTERS = [
  ["", "All"], ["active", "In progress"], ["waiting", "Waiting for you"], ["completed", "Ready"],
  ["partial", "Partly complete"], ["failed", "Failed"], ["cancelled", "Cancelled"],
];
const PAGE_SIZE = 20;

export default function Reports() {
  const queries = useQueryClient();
  const [page, setPage] = useState(1);
  const [typed, setTyped] = useState("");
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");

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
      <div className="mx-auto max-w-5xl">
      <PageHeading title="Your reports" description="Everything you have asked, newest first.">
        <Button busy={exportCsv.isPending} disabled={!total} onClick={() => exportCsv.mutate()}><Download size={14} /> Export CSV</Button>
      </PageHeading>
      <div className="mb-3 flex flex-wrap gap-3">
        <label className="flex h-12 w-full max-w-sm items-center gap-2 rounded-xl border border-line bg-white px-4 text-soft focus-within:border-forest">
          <Search size={15} />
          <input aria-label="Search questions" value={typed} maxLength={200} onChange={(e) => setTyped(e.target.value)}
            placeholder="Search questions" className="w-full bg-transparent text-pine outline-none placeholder:text-soft" />
        </label>
        <select aria-label="Status" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}
          className="h-12 rounded-xl border border-line bg-white px-3 text-base text-pine">
          {FILTERS.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
      </div>
      <div className="mb-3 space-y-2"><ErrorNote error={jobs.error} /><ErrorNote error={remove.error ?? exportCsv.error} /></div>
      <div className="relative overflow-x-auto rounded-2xl border border-line bg-white">
        <table className="w-full min-w-[720px] text-left">
          <thead className="border-b border-line text-sm text-soft">
            <tr>{["Question", "Status", "Evidence", "Time", "Date", ""].map((h) => <th key={h} className="px-5 py-4 font-normal">{h || <span className="sr-only">Actions</span>}</th>)}</tr>
          </thead>
          <tbody className="divide-y divide-line">
            {jobs.data?.items.map((job) => (
              <tr key={job.id}>
                <td className="max-w-[380px] px-5 py-4"><Link to={`/reports/${job.id}`} className="block truncate font-semibold hover:text-forest hover:underline">{job.query}</Link></td>
                <td className="px-4"><StatusBadge status={job.status} /></td>
                <td className="px-4 tabular-nums text-pine">{job.evidence ? `${job.evidence.score} / 100` : "—"}</td>
                <td className="whitespace-nowrap px-4 tabular-nums text-soft">{duration(job.duration_ms)}</td>
                <td className="whitespace-nowrap px-4 text-soft">{new Date(job.created_at).toLocaleDateString()}</td>
                <td className="px-4">
                  <button aria-label={`Delete "${job.query}"`} className="rounded-lg p-2 text-soft hover:bg-brick-pale hover:text-brick"
                    onClick={() => window.confirm("Delete this research and its report?") && remove.mutate(job.id)}>
                    <Trash2 size={18} />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {jobs.isLoading && <p className="py-14 text-center text-soft">Loading...</p>}
        {jobs.data && total === 0 && (
          <p className="py-14 text-center text-soft">{search || status ? "Nothing matches." : "Nothing here yet."}</p>
        )}
      </div>
      <div className="mt-3 flex items-center justify-between text-sm text-soft">
        <span>{total} in total</span>
        {pages > 1 && (
          <span className="flex items-center gap-3">
            <Button disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</Button>
            Page {page} of {pages}
            <Button disabled={page >= pages} onClick={() => setPage(page + 1)}>Next</Button>
          </span>
        )}
      </div>
      </div>
    </AppShell>
  );
}
