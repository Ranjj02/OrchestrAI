export type JobStatus =
  | "queued" | "running" | "needs_clarification" | "awaiting_approval"
  | "completed" | "partial" | "failed" | "cancelled";

export type User = { id: string; email: string; created_at?: string };

export type JobSummary = {
  id: string;
  query: string;
  status: JobStatus;
  stage: string;
  created_at: string;
  duration_ms?: number;
  error?: string | null;
  evidence?: { score: number };
  usage?: { total_tokens: number };
};

export type JobPage = { items: JobSummary[]; total: number; page: number; page_size: number };

export type Finding = { claim: string; source_ids: number[]; checked?: boolean; rejected?: string };

export type BusinessProfile = Record<"name" | "industry" | "location" | "size" | "budget" | "goals", string>;

export type UserFile = { id: string; name: string; size: number; created_at: string };

export type Comparison = {
  options: string[];
  rows: { criterion: string; values: string[]; best: string }[];
  winner: string;
};

export type Scenario = {
  name: string;
  currency: string;
  upfront_investment: number;
  annual_revenue: number;
  annual_cost: number;
  price_per_sale?: number | null;
  sales_per_year?: number | null;
  costs?: { name: string; annual_amount: number }[];
  annual_profit: number;
  margin_percent: number | null;
  payback_years: number | null;
  basis: string;
};

export type AgentTask = {
  id: string;
  agent: string;
  title: string;
  description: string;
  origin: "plan" | "gap";
  status: "pending" | "running" | "completed" | "failed";
  attempts: number;
  duration_ms?: number;
  error?: string | null;
  output?: {
    summary: string;
    findings: Finding[];
    searches: number;
    scenarios?: Scenario[];
  } | null;
};

export type Source = {
  n: number;
  url: string;
  title: string;
  publisher: string;
  published: string | null;
  retrieved_at: string;
  kind?: "official" | "news" | "web" | "social" | "file";
  evidence: string[];
};

export type ReportData = {
  executive_summary: string;
  headline?: string;
  why?: string;
  reason_for?: string;
  reason_against?: string;
  next_step?: string;
  comparison?: Comparison;
  what_changed?: string[];
  rejected_claims?: { claim: string; problem: string }[];
  market_analysis?: string;
  competitor_landscape?: string;
  financial_analysis?: string;
  risk_analysis?: string;
  recommendation?: string;
  assumptions?: string[];
  unresolved_questions?: string[];
  missing_work?: string[];
  reviewer_issues?: string[];
};

export type PlannedTask = { id: string; agent_type: string; title: string; description: string };

export type FollowUp = {
  question: string;
  answer: string;
  answered_from_report: boolean;
  at: string;
};

/** What the live progress stream sends. */
export type Progress = {
  id: string;
  status: JobStatus;
  stage: string;
  error?: string | null;
  duration_ms?: number;
  events: { at: string; message: string }[];
  usage?: { total_tokens: number; calls: number; searches?: number; by_agent: Record<string, number> };
  tasks: AgentTask[];
};

export type Job = Progress & {
  query: string;
  original_query: string;
  created_at: string;
  finished_at?: string;
  previous_id?: string;
  questions?: string[];
  assumptions: string[];
  plan?: { summary: string; tasks: PlannedTask[] } | null;
  contradictions: { description: string; resolved: boolean }[];
  memory?: { job_id: string; query: string; date: string }[];
  report?: ReportData | null;
  evidence?: {
    score: number;
    indicators: { name: string; value: number; weight: number; detail: string }[];
  };
  sources: Source[];
  followups?: FollowUp[];
};

export type Analytics = {
  total: number;
  by_status: Partial<Record<JobStatus, number>>;
  success_rate: number | null;
  average_duration_ms: number | null;
  average_evidence_score: number | null;
  total_tokens: number;
  total_calls: number;
  failed_tasks: number;
  over_time: { date: string; count: number }[];
  industries: { name: string; count: number }[];
  agents: { name: string; runs: number; failed: number; average_ms: number | null }[];
};

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

export const SIGNED_OUT = "orchestrai:signed-out";

function errorMessage(body: unknown): string {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return detail;
  // FastAPI validation errors: [{ loc: ["body", "password"], msg }]
  if (Array.isArray(detail) && detail[0]?.msg) {
    const field = String(detail[0].loc?.at(-1) ?? "").replace(/_/g, " ");
    const text = String(detail[0].msg).replace(/^Value error, /, "");
    return field ? `${field[0].toUpperCase()}${field.slice(1)}: ${text}` : text;
  }
  return "Something went wrong. Please try again.";
}

async function send(path: string, method = "GET", body?: unknown, headers = {}): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: { ...(body !== undefined && !(body instanceof FormData) && { "Content-Type": "application/json" }), ...headers },
      body: body instanceof FormData ? body : body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, "Could not reach the server. Check that it is running and try again.");
  }
  if (!response.ok) {
    if (response.status === 401 && !path.startsWith("/auth/")) {
      window.dispatchEvent(new Event(SIGNED_OUT));
    }
    throw new ApiError(response.status, errorMessage(await response.json().catch(() => null)));
  }
  return response;
}

async function request<T>(path: string, method = "GET", body?: unknown, headers = {}): Promise<T> {
  const response = await send(path, method, body, headers);
  return (response.status === 204 ? undefined : await response.json()) as T;
}

type Started = { id: string; status: JobStatus };

export const api = {
  me: () => request<User>("/auth/me"),
  login: (email: string, password: string) =>
    request<User>("/auth/login", "POST", { email, password }),
  register: (email: string, password: string) =>
    request<User & { imported_reports: number }>("/auth/register", "POST", { email, password }),
  logout: () => request<void>("/auth/logout", "POST"),
  changePassword: (current_password: string, new_password: string) =>
    request<void>("/auth/password", "POST", { current_password, new_password }),

  profile: () => request<BusinessProfile>("/profile"),
  saveProfile: (profile: BusinessProfile) => request<BusinessProfile>("/profile", "PUT", profile),
  files: () => request<UserFile[]>("/files"),
  addFile: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<UserFile>("/files", "POST", form);
  },
  removeFile: (id: string) => request<void>(`/files/${id}`, "DELETE"),

  start: (body: { query: string; review_plan: boolean; use_profile: boolean; file_ids: string[] }, key: string) =>
    request<Started>("/research", "POST", body, { "Idempotency-Key": key }),
  list: (options: { page?: number; pageSize?: number; status?: string; search?: string } = {}) => {
    const params = new URLSearchParams({
      page: String(options.page ?? 1), page_size: String(options.pageSize ?? 20),
    });
    if (options.status) params.set("status", options.status);
    if (options.search) params.set("search", options.search);
    return request<JobPage>(`/research?${params}`);
  },
  job: (id: string) => request<Job>(`/research/${id}`),
  clarify: (id: string, answer: string) =>
    request<Started>(`/research/${id}/clarify`, "POST", { answer }),
  decidePlan: (id: string, approved: boolean, feedback = "") =>
    request<Started>(`/research/${id}/plan`, "POST", { approved, feedback }),
  cancel: (id: string) => request<void>(`/research/${id}/cancel`, "POST"),
  retry: (id: string) => request<Started>(`/research/${id}/retry`, "POST"),
  recheck: (id: string) => request<Started>(`/research/${id}/recheck`, "POST"),
  ask: (id: string, question: string) =>
    request<FollowUp>(`/research/${id}/ask`, "POST", { question }),
  remove: (id: string) => request<void>(`/research/${id}`, "DELETE"),
  analytics: () => request<Analytics>("/analytics"),

  downloadPdf: async (id: string) => {
    const response = await send(`/research/${id}/pdf`);
    const name = response.headers.get("Content-Disposition")?.match(/filename="([^"]+)"/)?.[1];
    saveFile(await response.blob(), name ?? "orchestrai-report.pdf");
  },
};

export function saveFile(blob: Blob, name: string) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  URL.revokeObjectURL(url);
}
