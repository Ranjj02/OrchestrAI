import { Loader2 } from "lucide-react";
import type { JobStatus } from "@/lib/api";
import { splitCitations, STATUS_LABELS } from "@/lib/format";
import { cn } from "@/lib/utils";

export const inputClass =
  "w-full rounded border border-[#39414f] bg-[#0c1016] px-3 py-2.5 text-sm text-white outline-none placeholder:text-[#7e8898] focus:border-[#91aeff]";

export function Button({
  kind = "secondary", busy, className, children, disabled, ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & { kind?: "primary" | "secondary"; busy?: boolean }) {
  return (
    <button
      type="button"
      {...props}
      disabled={disabled || busy}
      className={cn(
        "inline-flex min-h-9 shrink-0 whitespace-nowrap items-center justify-center gap-2 rounded px-3.5 text-xs font-medium transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-[#91aeff] disabled:cursor-not-allowed disabled:opacity-50",
        kind === "primary"
          ? "bg-[#b5c8ff] font-semibold text-[#121925] hover:bg-[#d2dcff]"
          : "border border-[#39414f] text-[#cbd2df] hover:bg-[#232934]",
        className,
      )}
    >
      {busy && <Loader2 size={14} className="animate-spin" />}
      {children}
    </button>
  );
}

const TONES: Record<string, string> = {
  good: "bg-[#12342d] text-[#74dcb4]",
  bad: "bg-[#3b2025] text-[#f2a7af]",
  warn: "bg-[#3d301b] text-[#ecbf6c]",
  busy: "bg-[#1d2c4d] text-[#a9c0ff]",
  idle: "bg-[#262d38] text-[#aeb6c2]",
};
const STATUS_TONE: Record<string, keyof typeof TONES> = {
  completed: "good", failed: "bad", partial: "warn", needs_clarification: "warn",
  awaiting_approval: "warn", running: "busy",
};

export function StatusBadge({ status, label }: { status: string; label?: string }) {
  return (
    <span className={cn("inline-block whitespace-nowrap rounded px-2 py-1 text-[11px]", TONES[STATUS_TONE[status] ?? "idle"])}>
      {label ?? STATUS_LABELS[status as JobStatus] ?? status}
    </span>
  );
}

export function Panel({ className, ...props }: React.HTMLAttributes<HTMLElement>) {
  return <section {...props} className={cn("rounded border border-[#303743] bg-[#171c23] p-4 md:p-5", className)} />;
}

export function ErrorNote({ error }: { error: unknown }) {
  if (!error) return null;
  return (
    <p role="alert" className="rounded border border-[#6b3a40] bg-[#2b1a1d] px-3 py-2 text-xs text-[#f5b4ba]">
      {error instanceof Error ? error.message : String(error)}
    </p>
  );
}

/** Text whose [n] markers link to the numbered source further down the page. */
export function CitedText({ text }: { text: string }) {
  return (
    <span className="whitespace-pre-line">
      {splitCitations(text).map((part, i) =>
        "source" in part ? (
          <a key={i} href={`#source-${part.source}`} aria-label={`Source ${part.source}`}
            className="mx-0.5 rounded bg-[#22304f] px-1 text-[11px] text-[#b7c9ff] hover:bg-[#2f4470]">
            {part.source}
          </a>
        ) : part.text,
      )}
    </span>
  );
}
