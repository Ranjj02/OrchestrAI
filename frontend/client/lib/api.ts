export type ReportData = {
  executive_summary?: string;
  market_analysis?: string;
  competitor_landscape?: string;
  risk_analysis?: string;
  recommendation?: string;
  [key: string]: unknown;
};

export type Report = {
  agent?: string;
  status?: string;
  summary?: string;
  data?: ReportData;
  confidence?: number;
};

export type ResearchResponse = {
  query: string;
  planner?: unknown;
  research?: unknown[];
  competitor?: unknown[];
  risk?: unknown[];
  report?: Report;
  history_id?: string;
};

export type TrendPoint = {
  date: string;
  count: number;
};

export type IndustryPoint = {
  name: string;
  count: number;
};

export type AnalyticsResponse = {
  total_reports: number;
  completed_reports: number;
  failed_reports: number;
  success_rate: number;
  average_confidence: number;
  reports_over_time: TrendPoint[];
  industry_distribution: IndustryPoint[];
  agent_execution: Record<string, number>;
};

export type HistoryItem = {
  id: string;
  query: string;
  status: string;
  timestamp: string;
};
export type HistoryDetail = {
  _id: string;
  query: string;
  status: string;
  timestamp: string;
  result: ResearchResponse;
};

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  try {
    const response = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", ...init?.headers },
    });
    if (!response.ok) {
      if (response.status === 429) throw new Error("The research service is at capacity. Please try again shortly.");
      throw new Error("The research service is unavailable right now.");
    }
    return (await response.json()) as T;
  } catch (error) {
    if (error instanceof Error && error.message !== "Failed to fetch") throw error;
    throw new Error("We couldn’t connect to the research service. Check that the backend is running and try again.");
  }
}

export const api = {
  downloadReportPdf: async (id: string) => {
    const response = await fetch(`${API_BASE}/history/${id}/pdf`);

    if (!response.ok) {
      throw new Error("Unable to download PDF.");
    }

    const blob = await response.blob();

    const contentDisposition = response.headers.get("Content-Disposition");

    let filename = "orchestrai-report.pdf";

    if (contentDisposition) {
      const match = contentDisposition.match(/filename="?([^"]+)"?/);

      if (match?.[1]) {
        filename = match[1];
      }
    }

    const url = window.URL.createObjectURL(blob);

    const link = document.createElement("a");

    link.href = url;
    link.download = filename;

    document.body.appendChild(link);

    link.click();

    link.remove();

    window.URL.revokeObjectURL(url);
  },
  research: (query: string) => request<ResearchResponse>("/research", { method: "POST", body: JSON.stringify({ query }) }),
  history: () => request<HistoryItem[]>("/history"),
  analytics: () => request<AnalyticsResponse>("/analytics"),
  historyDetail: (id: string) =>
    request<HistoryDetail>(`/history/${id}`),
  deleteHistory: (id: string) => request<void>(`/history/${id}`, { method: "DELETE" }),
};
