import { Bell, ChevronRight, CircleHelp, Grid2X2, History as HistoryIcon, LineChart, Menu, Settings, Sparkles, X } from "lucide-react";
import { useState } from "react";
import { NavLink, Link } from "react-router-dom";
import { cn } from "@/lib/utils";

const navItems = [
  { label: "Dashboard", icon: Grid2X2, to: "/" },
  { label: "New Research", icon: Sparkles, to: "/new-research" },
  { label: "History", icon: HistoryIcon, to: "/history" },
  { label: "Reports", icon: LineChart, to: "/reports" },
  { label: "Analytics", icon: LineChart, to: "/analytics" },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  return (
    <div className="min-h-screen bg-[#0b0f14] text-[#edf1f8]">
      <aside className={cn("fixed inset-y-0 left-0 z-30 flex w-[174px] flex-col border-r border-[#29303b] bg-[#151a21] transition-transform md:translate-x-0", mobileOpen ? "translate-x-0" : "-translate-x-full")}>
        <div className="flex h-[62px] items-center border-b border-[#29303b] px-4">
          <Link to="/" className="flex items-center gap-2.5" onClick={() => setMobileOpen(false)}>
            <span className="grid h-7 w-7 place-items-center rounded-[3px] bg-[#b6c9ff] text-[#101722]"><Sparkles size={16} /></span>
            <span><strong className="block text-[15px] tracking-[-.02em]">OrchestrAI</strong><small className="block text-[7px] uppercase tracking-[.12em] text-[#a5adbb]">Executive Terminal</small></span>
          </Link>
          <button className="ml-auto md:hidden" onClick={() => setMobileOpen(false)}><X size={16} /></button>
        </div>
        <div className="px-2.5 pt-5"><Link to="/new-research" onClick={() => setMobileOpen(false)} className="flex h-8 items-center justify-center gap-2 rounded-sm bg-[#b5c8ff] text-[9px] font-semibold text-[#111823] transition hover:bg-[#d1dcff]"><span>＋</span> Run Multi-Agent Research</Link></div>
        <nav className="mt-6 flex-1 px-2.5">
          {navItems.map(({ label, icon: Icon, to }) => <NavLink key={label} to={to} onClick={() => setMobileOpen(false)} className={({ isActive }) => cn("mb-1 flex h-8 items-center gap-3 rounded-sm px-2.5 text-[11px] text-[#b7beca] transition hover:bg-[#232934] hover:text-white", isActive && "bg-[#282e3b] text-[#c8d5ff]")}><Icon size={14} strokeWidth={1.7} />{label}</NavLink>)}
        </nav>
        <div className="border-t border-[#29303b] px-2.5 py-4"><NavLink to="/settings" className={({ isActive }) => cn("mb-2 flex items-center gap-3 px-2.5 text-[11px] text-[#b7beca]", isActive && "text-[#c8d5ff]")}><Settings size={14} /> Settings</NavLink><Link to="/settings#help" className="flex items-center gap-3 px-2.5 text-[11px] text-[#b7beca]"><CircleHelp size={14} /> Help</Link></div>
      </aside>
      {mobileOpen && <button aria-label="Close navigation" className="fixed inset-0 z-20 bg-black/60 md:hidden" onClick={() => setMobileOpen(false)} />}
      <div className="md:pl-[174px]">
        <header className="flex h-[62px] items-center justify-between border-b border-[#29303b] px-4 md:px-5"><button className="md:hidden" onClick={() => setMobileOpen(true)}><Menu size={18} /></button><span className="hidden text-[9px] uppercase tracking-[.12em] text-[#a5adbb] md:block">Workspace</span><div className="ml-auto flex items-center gap-4"><div className="hidden h-7 w-40 items-center gap-2 border border-[#303744] bg-[#10141b] px-2.5 text-[10px] text-[#77808f] sm:flex"><span>⌕</span> Search insights...</div><Bell size={15} className="text-[#bdc4cf]" /><div className="grid h-6 w-6 place-items-center rounded-full border border-[#4c5665] text-[9px] text-[#b7c7ff]">AT</div></div></header>
        <main className="mx-auto max-w-[1180px] px-4 py-6 md:px-5 md:py-7">{children}</main>
      </div>
    </div>
  );
}

export function PageHeading({ eyebrow, title, description, children }: { eyebrow?: string; title: string; description?: string; children?: React.ReactNode }) { return <div className="mb-6 flex flex-wrap items-end justify-between gap-4"><div>{eyebrow && <div className="mb-2 text-[9px] uppercase tracking-[.18em] text-[#8c98ac]">{eyebrow}</div>}<h1 className="text-[27px] font-semibold tracking-[-.045em] text-[#f1f3f8] md:text-[32px]">{title}</h1>{description && <p className="mt-1.5 text-[11px] text-[#929baa]">{description}</p>}</div>{children}</div> }

export function SectionTitle({ icon: Icon, children, action }: { icon?: React.ElementType; children: React.ReactNode; action?: React.ReactNode }) { return <div className="flex items-center justify-between border-b border-[#2c333e] pb-3"><h2 className="flex items-center gap-2 text-[14px] font-medium text-[#e6eaf1]">{Icon && <Icon size={14} className="text-[#b7c9ff]" />}{children}</h2>{action}</div> }
