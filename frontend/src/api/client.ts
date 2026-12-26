import type {
  AgentResponse,
  BusinessReview,
  DashboardSummary,
  IngestionBatch,
  OperationalAlert,
  QbrComparison,
} from "../types";

const BASE_URL = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, "") || "";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, init);
  if (!res.ok) {
    const text = await res.text();
    let msg = `Request failed (${res.status})`;
    try {
      const parsed = JSON.parse(text);
      msg = parsed.detail || msg;
    } catch {
      if (text) msg = text;
    }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export const api = {
  baseUrl: BASE_URL,

  health: () => request<{ status: string; service: string; env: string }>("/api/health"),

  getDashboardSummary: (period: string, site: string) =>
    request<DashboardSummary>(
      `/api/dashboard/summary?period=${encodeURIComponent(period)}&site=${encodeURIComponent(site)}`
    ),

  getQbrComparison: (currentQuarter: string, previousQuarter: string, site: string) =>
    request<QbrComparison>(
      `/api/dashboard/qbr?current_quarter=${encodeURIComponent(currentQuarter)}&previous_quarter=${encodeURIComponent(previousQuarter)}&site=${encodeURIComponent(site)}`
    ),

  listBatches: () => request<{ batches: IngestionBatch[] }>("/api/ingestion/batches"),

  uploadFiles: (files: File[]) => {
    const fd = new FormData();
    files.forEach((f) => fd.append("files", f));
    return request<{ batches: IngestionBatch[] }>("/api/ingestion/upload", {
      method: "POST",
      body: fd,
    });
  },

  commitBatch: (batchId: string) =>
    request<IngestionBatch>(`/api/ingestion/batches/${encodeURIComponent(batchId)}/commit`, {
      method: "POST",
    }),

  sampleFileUrl: (sampleType: "complaints" | "expenses" | "energy") =>
    `${BASE_URL}/api/ingestion/samples/${sampleType}`,

  queryAgent: (question: string, period: string, site: string) =>
    request<AgentResponse>("/api/agent/query", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, period, site }),
    }),

  listReviews: () => request<{ reviews: BusinessReview[] }>("/api/reviews"),

  generateReview: (payload: {
    review_type: "MBR" | "QBR";
    period?: string;
    current_quarter?: string;
    previous_quarter?: string;
    site: string;
  }) =>
    request<BusinessReview>("/api/reviews/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  updateReview: (
    reviewId: string,
    payload: {
      title?: string;
      executive_summary?: string;
      key_findings?: string[];
      recommended_actions?: string[];
      reviewer_name?: string;
      reviewer_notes?: string;
    }
  ) =>
    request<BusinessReview>(`/api/reviews/${encodeURIComponent(reviewId)}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  decideReview: (
    reviewId: string,
    payload: { status: string; reviewer_name: string; reviewer_notes: string }
  ) =>
    request<BusinessReview>(`/api/reviews/${encodeURIComponent(reviewId)}/decision`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  exportPptxUrl: (reviewId: string) => `${BASE_URL}/api/reviews/${encodeURIComponent(reviewId)}/export/pptx`,
  exportPdfUrl: (reviewId: string) => `${BASE_URL}/api/reviews/${encodeURIComponent(reviewId)}/export/pdf`,

  listAlerts: (period?: string, status?: string) => {
    const params = new URLSearchParams();
    if (period) params.set("period", period);
    if (status) params.set("status", status);
    const qs = params.toString();
    return request<{ alerts: OperationalAlert[] }>(`/api/alerts${qs ? `?${qs}` : ""}`);
  },

  scanAlerts: (period: string) =>
    request<{ period: string; new_alerts_created: number; total_open_alerts: number }>(
      `/api/alerts/scan?period=${encodeURIComponent(period)}`,
      { method: "POST" }
    ),

  updateAlertStatus: (alertId: number, status: string) =>
    request<{ id: number; status: string }>(`/api/alerts/${alertId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status }),
    }),

  resetDemo: () => request<{ status: string }>("/api/admin/reset-demo", { method: "POST" }),
};
