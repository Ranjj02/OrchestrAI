import type { JobStatus, JobSummary } from "./api";

export const STATUS_LABELS: Record<JobStatus, string> = {
  queued: "Queued",
  running: "Running",
  needs_clarification: "Needs your answer",
  awaiting_approval: "Approve plan",
  completed: "Completed",
  partial: "Partly complete",
  failed: "Failed",
  cancelled: "Cancelled",
};

export const isActive = (status: JobStatus) => status === "queued" || status === "running";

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
