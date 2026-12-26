import { useQuery } from "@tanstack/react-query";
import { Menu, Plus, UserRound, X } from "lucide-react";
import { useState } from "react";
import { Link, NavLink } from "react-router-dom";
import { api } from "@/lib/api";
import { isActive, shortDate, STATUS_LABELS } from "@/lib/format";
import { cn } from "@/lib/utils";

const focus = "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-honey";
const row = `block rounded-xl px-3 py-2.5 transition hover:bg-forest-light ${focus}`;

export function AppShell({ children }: { children: React.ReactNode }) {
  const [open, setOpen] = useState(false);
  const close = () => setOpen(false);
  const recent = useQuery({
    queryKey: ["jobs", "recent"],
    queryFn: () => api.list({ pageSize: 8 }),
    refetchInterval: (q) => (q.state.data?.items.some((j) => isActive(j.status)) ? 5000 : false),
  });

  return (
    <div className="min-h-screen bg-mist text-pine">
      <aside className={cn(
        "fixed inset-y-0 left-0 z-30 flex w-72 flex-col bg-forest px-4 py-6 text-white transition-[transform,visibility] md:visible md:translate-x-0",
        !open && "invisible -translate-x-full",
      )}>
        <div className="mb-5 flex items-center justify-between px-3">
          <Link to="/" onClick={close} className={`rounded text-xl font-extrabold tracking-tight ${focus}`}>OrchestrAI</Link>
          <button aria-label="Close menu" className={`rounded p-1 md:hidden ${focus}`} onClick={close}><X size={22} /></button>
        </div>
        <Link to="/" onClick={close}
          className={`flex min-h-12 items-center justify-center gap-2 rounded-xl bg-honey font-bold text-pine transition hover:bg-honey-light ${focus}`}>
          <Plus size={18} /> New question
        </Link>
        <nav aria-label="Your reports" className="mt-7 min-h-0 flex-1 overflow-y-auto">
          <h2 className="px-3 pb-1 text-sm font-semibold text-leaf">Your reports</h2>
          {recent.data?.items.length === 0 && <p className="px-3 py-2 text-sm text-leaf">Your reports will appear here.</p>}
          <ul>
            {recent.data?.items.map((job) => (
              <li key={job.id}>
                <NavLink to={`/reports/${job.id}`} onClick={close} className={({ isActive: here }) => cn(row, here && "bg-forest-deep")}>
                  <span className="line-clamp-2 text-[15px] leading-snug">{job.query}</span>
                  <span className={cn("mt-0.5 block text-sm", job.status === "completed" ? "text-leaf" : "text-honey-light")}>
                    {shortDate(job.created_at)} · {STATUS_LABELS[job.status]}
                  </span>
                </NavLink>
              </li>
            ))}
          </ul>
          {!!recent.data?.total && (
            <NavLink end to="/reports" onClick={close}
              className={({ isActive: here }) => cn(row, "mt-1 text-[15px] font-semibold", here && "bg-forest-deep")}>
              See all {recent.data.total > 1 && recent.data.total}
            </NavLink>
          )}
        </nav>
        <NavLink to="/business" onClick={close}
          className={({ isActive: here }) => cn(row, "mt-3 flex items-center gap-2.5 text-[15px]", here && "bg-forest-deep")}>
          <UserRound size={18} /> My business and account
        </NavLink>
      </aside>
      {open && <button aria-label="Close menu" className="fixed inset-0 z-20 bg-pine/50 md:hidden" onClick={close} />}
      <div className="md:pl-72">
        <header className="flex items-center gap-3 bg-forest px-4 py-3 text-white md:hidden">
          <button aria-label="Open menu" className={`rounded p-1 ${focus}`} onClick={() => setOpen(true)}><Menu size={24} /></button>
          <Link to="/" className="text-lg font-extrabold">OrchestrAI</Link>
        </header>
        <main className="px-4 py-8 md:px-10 md:py-10">{children}</main>
      </div>
    </div>
  );
}

export function PageHeading({ title, description, children }: { title: string; description?: string; children?: React.ReactNode }) {
  return (
    <div className="mb-7 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">{title}</h1>
        {description && <p className="mt-1 text-soft">{description}</p>}
      </div>
      {children}
    </div>
  );
}

/** Account and usage are one menu item with a few pages. */
export function AccountTabs() {
  return (
    <nav aria-label="Account" className="mb-6 flex flex-wrap gap-2">
      {[["/business", "My business"], ["/files", "My files"], ["/analytics", "Usage"], ["/settings", "Account"]].map(([to, label]) => (
        <NavLink key={to} to={to} className={({ isActive: here }) => cn(chipClass, here && chipOn)}>{label}</NavLink>
      ))}
    </nav>
  );
}

export const chipClass =
  "rounded-full border border-line bg-white px-4 py-2 text-[15px] font-medium text-pine transition hover:border-forest focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-forest";
export const chipOn = "border-forest bg-forest text-white";
