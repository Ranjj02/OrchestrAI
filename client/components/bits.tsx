import { Loader2 } from "lucide-react";
import type { JobStatus } from "@/lib/api";
import { splitCitations, STATUS_LABELS } from "@/lib/format";
import { cn } from "@/lib/utils";

export const inputClass =
  "w-full rounded-xl border border-line bg-white px-4 py-3 text-base text-pine outline-none placeholder:text-soft focus:border-forest focus:ring-1 focus:ring-forest";

export function Button({
  kind = "secondary", busy, className, children, disabled, ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & { kind?: "primary" | "secondary"; busy?: boolean }) {
  return (
    <button
      type="button"
      {...props}
      disabled={disabled || busy}
      className={cn(
        "inline-flex min-h-11 shrink-0 whitespace-nowrap items-center justify-center gap-2 rounded-xl px-4 text-[15px] font-semibold transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-forest disabled:cursor-not-allowed disabled:opacity-50",
        kind === "primary"
          ? "bg-forest font-bold text-white hover:bg-forest-light"
          : "border border-line bg-white text-pine hover:border-forest",
        className,
      )}
    >
      {busy && <Loader2 size={14} className="animate-spin" />}
      {children}
    </button>
  );
}

const TONES: Record<string, string> = {
  good: "bg-leaf text-forest",
  bad: "bg-brick-pale text-brick",
  warn: "bg-honey-pale text-honey-dark",
  busy: "bg-honey-pale text-honey-dark",
  idle: "bg-leaf text-soft",
};
const STATUS_TONE: Record<string, keyof typeof TONES> = {
  completed: "good", failed: "bad", partial: "warn", needs_clarification: "warn",
  awaiting_approval: "warn", running: "busy",
};

export function StatusBadge({ status, label }: { status: string; label?: string }) {
  return (
    <span className={cn("inline-block whitespace-nowrap rounded-full px-3 py-1 text-sm font-semibold", TONES[STATUS_TONE[status] ?? "idle"])}>
      {label ?? STATUS_LABELS[status as JobStatus] ?? status}
    </span>
  );
}

export function Panel({ className, ...props }: React.HTMLAttributes<HTMLElement>) {
  return <section {...props} className={cn("rounded-2xl border border-line bg-white p-5 md:p-6", className)} />;
}

export function ErrorNote({ error }: { error: unknown }) {
  if (!error) return null;
  return (
    <p role="alert" className="rounded-xl bg-brick-pale px-4 py-3 text-[15px] text-brick">
      {error instanceof Error ? error.message : String(error)}
    </p>
  );
}

/** Text whose [n] markers link to the numbered source on the same page. */
export function CitedText({ text }: { text: string }) {
  return (
    <span className="whitespace-pre-line">
      {splitCitations(text).map((part, i) =>
        "source" in part ? (
          <a key={i} href={`#source-${part.source}`} aria-label={`Source ${part.source}`}
            className="mx-0.5 rounded-md bg-leaf px-1.5 py-0.5 align-super text-xs font-bold leading-none text-forest hover:bg-forest hover:text-white">
            {part.source}
          </a>
        ) : part.text,
      )}
    </span>
  );
}
