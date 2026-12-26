import type { AgentTask, JobStatus, JobSummary, ReportData } from "./api";

export const STATUS_LABELS: Record<JobStatus, string> = {
  queued: "Queued",
  running: "Working on it",
  needs_clarification: "Needs your answer",
  awaiting_approval: "Approve plan",
  completed: "Ready",
  partial: "Partly complete",
  failed: "Failed",
  cancelled: "Cancelled",
};

export const isActive = (status: JobStatus) => status === "queued" || status === "running";

export const shortDate = (at: string) => {
  const date = new Date(at);
  const days = Math.round((new Date().setHours(0, 0, 0, 0) - new Date(at).setHours(0, 0, 0, 0)) / 86_400_000);
  if (days === 0) return "Today";
  if (days === 1) return "Yesterday";
  return date.toLocaleDateString(undefined, {
    day: "numeric", month: "short", year: date.getFullYear() === new Date().getFullYear() ? undefined : "numeric",
  });
};

export function duration(ms?: number | null): string {
  if (ms == null) return "—";
  const seconds = Math.round(ms / 1000);
  if (seconds < 60) return `${seconds}s`;
  return `${Math.floor(seconds / 60)}m ${String(seconds % 60).padStart(2, "0")}s`;
}

export type TextPart = { text: string } | { source: number };

/** Split "Growing [2][5]." so that each citation can become a link. */
export function splitCitations(text: string): TextPart[] {
  return text.split(/(\[\d+\])/).filter(Boolean).map((part) => {
    const match = part.match(/^\[(\d+)\]$/);
    return match ? { source: Number(match[1]) } : { text: part };
  });
}

/** Numbers of the sources that the report or a finding refers to. */
export function citedSources(report: ReportData, tasks: AgentTask[]): Set<number> {
  const inText = JSON.stringify(report).matchAll(/\[(\d+)\]/g);
  const inFindings = tasks.flatMap((t) => t.output?.findings.flatMap((f) => f.source_ids) ?? []);
  return new Set([...[...inText].map((m) => Number(m[1])), ...inFindings]);
}

export function toCsv(items: JobSummary[]): string {
  const cell = (value: unknown) => {
    let text = String(value ?? "");
    // Stops spreadsheets from running a cell as a formula
    if (/^[=+\-@\t\r]/.test(text)) text = `'${text}`;
    return `"${text.replace(/"/g, '""')}"`;
  };
  return [
    ["Date", "Question", "Status", "Evidence score", "Seconds", "Tokens"],
    ...items.map((i) => [
      i.created_at, i.query, STATUS_LABELS[i.status], i.evidence?.score,
      i.duration_ms == null ? "" : Math.round(i.duration_ms / 1000), i.usage?.total_tokens,
    ]),
  ].map((row) => row.map(cell).join(",")).join("\r\n");
}
