import type {
  AiEvidenceResponse,
  AiHealthStatus,
  CompareResponse,
  DashboardOverviewResponse,
  ForecastGenerateResponse,
  ForecastingOverviewResponse,
  ImportSalesResponse,
  IncidentAiEvidenceResponse,
  IncidentCaseDetail,
  IncidentEventOut,
  IncidentOverviewResponse,
  ObservationOut,
  RegulatoryDocumentDetail,
  RegulatoryLibraryResponse,
  RegulatoryQAResponse,
  TokenResponse,
  TrialDetailResponse,
  TrialListResponse,
  TrialPlotOut,
  UserProfile,
} from "@/types/agroai";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api/v1";

const TOKEN_STORAGE_KEY = "agroai_access_token";
const USER_STORAGE_KEY = "agroai_user_profile";

export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function getStoredUser(): UserProfile | null {
  if (typeof window === "undefined") return null;
  const raw = localStorage.getItem(USER_STORAGE_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as UserProfile;
  } catch {
    return null;
  }
}

export function saveAuthSession(tokenResponse: TokenResponse): void {
  if (typeof window === "undefined") return;
  localStorage.setItem(TOKEN_STORAGE_KEY, tokenResponse.access_token);
  localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(tokenResponse.user));
}

export function clearAuthSession(): void {
  if (typeof window === "undefined") return;
  localStorage.removeItem(TOKEN_STORAGE_KEY);
  localStorage.removeItem(USER_STORAGE_KEY);
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };

  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const data = await response.json();
      if (data?.detail) message = data.detail;
    } catch {
      // ignore non-json error body
    }
    throw new Error(message);
  }

  return response.json() as Promise<T>;
}

export async function loginRequest(email: string, password: string): Promise<TokenResponse> {
  return request<TokenResponse>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export async function fetchDashboardOverview(): Promise<DashboardOverviewResponse> {
  return request<DashboardOverviewResponse>("/dashboard/overview");
}

export async function fetchHealth(): Promise<{ status: string; database?: { status: string } }> {
  return request("/health");
}

export async function fetchAiHealth(): Promise<AiHealthStatus> {
  return request<AiHealthStatus>("/health/ai");
}

export async function fetchRegulatoryDocuments(params?: {
  search?: string;
  doc_type?: string;
  jurisdiction?: string;
}): Promise<RegulatoryLibraryResponse> {
  const qs = new URLSearchParams();
  if (params?.search) qs.set("search", params.search);
  if (params?.doc_type && params.doc_type !== "All") qs.set("doc_type", params.doc_type);
  if (params?.jurisdiction && params.jurisdiction !== "All") qs.set("jurisdiction", params.jurisdiction);
  const query = qs.toString();
  return request<RegulatoryLibraryResponse>(`/regulatory/documents${query ? `?${query}` : ""}`);
}

export async function uploadRegulatoryDocument(formData: FormData): Promise<RegulatoryDocumentDetail> {
  const token = getStoredToken();
  const headers: Record<string, string> = {};
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const response = await fetch(`${API_BASE_URL}/regulatory/documents/upload`, {
    method: "POST",
    headers,
    body: formData,
  });

  if (!response.ok) {
    let message = `Upload failed (${response.status})`;
    try {
      const data = await response.json();
      if (data?.detail) message = data.detail;
    } catch {
      // ignore
    }
    throw new Error(message);
  }
  return response.json() as Promise<RegulatoryDocumentDetail>;
}

export async function fetchRegulatoryDocumentDetail(docId: string): Promise<RegulatoryDocumentDetail> {
  return request<RegulatoryDocumentDetail>(`/regulatory/documents/${encodeURIComponent(docId)}`);
}

export async function fetchRegulatoryPdfBlobUrl(docId: string): Promise<string> {
  const token = getStoredToken();
  const headers: Record<string, string> = {};
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const response = await fetch(
    `${API_BASE_URL}/regulatory/documents/${encodeURIComponent(docId)}/pdf`,
    { headers }
  );
  if (!response.ok) {
    throw new Error("PDF preview is not available in Supabase Storage for this record.");
  }
  const blob = await response.blob();
  return URL.createObjectURL(blob);
}

export async function askRegulatoryQuestionApi(
  question: string,
  documentId?: string
): Promise<RegulatoryQAResponse> {
  return request<RegulatoryQAResponse>("/regulatory/qa", {
    method: "POST",
    body: JSON.stringify({ question, document_id: documentId || null }),
  });
}

export async function compareRegulatoryDocumentsApi(
  documentIds: string[]
): Promise<CompareResponse> {
  return request<CompareResponse>("/regulatory/compare", {
    method: "POST",
    body: JSON.stringify({ document_ids: documentIds }),
  });
}

export async function fetchForecastingOverview(params?: {
  product_sku?: string;
  region?: string;
  crop?: string;
  horizon_months?: number;
}): Promise<ForecastingOverviewResponse> {
  const qs = new URLSearchParams();
  if (params?.product_sku && params.product_sku !== "All") qs.set("product_sku", params.product_sku);
  if (params?.region && params.region !== "All") qs.set("region", params.region);
  if (params?.crop && params.crop !== "All") qs.set("crop", params.crop);
  if (params?.horizon_months) qs.set("horizon_months", String(params.horizon_months));
  const query = qs.toString();
  return request<ForecastingOverviewResponse>(`/forecasting/overview${query ? `?${query}` : ""}`);
}

export async function generateForecastsApi(payload: {
  product_sku?: string;
  region?: string;
  crop?: string;
  horizon_months: number;
  include_ai_explanation: boolean;
}): Promise<ForecastGenerateResponse> {
  return request<ForecastGenerateResponse>("/forecasting/generate", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function importSalesFileApi(file: File): Promise<ImportSalesResponse> {
  const token = getStoredToken();
  const headers: Record<string, string> = {};
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE_URL}/forecasting/import`, {
    method: "POST",
    headers,
    body: formData,
  });

  if (!response.ok) {
    let message = `Import failed (${response.status})`;
    try {
      const data = await response.json();
      if (data?.detail) message = data.detail;
    } catch {
      // ignore
    }
    throw new Error(message);
  }
  return response.json() as Promise<ImportSalesResponse>;
}

export async function downloadForecastReportApi(params?: {
  product_sku?: string;
  region?: string;
  crop?: string;
  horizon_months?: number;
}): Promise<void> {
  const token = getStoredToken();
  const headers: Record<string, string> = {};
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const qs = new URLSearchParams();
  if (params?.product_sku && params.product_sku !== "All") qs.set("product_sku", params.product_sku);
  if (params?.region && params.region !== "All") qs.set("region", params.region);
  if (params?.crop && params.crop !== "All") qs.set("crop", params.crop);
  if (params?.horizon_months) qs.set("horizon_months", String(params.horizon_months));
  const query = qs.toString();

  const response = await fetch(
    `${API_BASE_URL}/forecasting/report${query ? `?${query}` : ""}`,
    { headers }
  );
  if (!response.ok) throw new Error("Failed to download forecast report.");
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "agroai-demand-forecast-report.csv";
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export async function fetchFieldTrials(params?: {
  search?: string;
  crop?: string;
  region?: string;
  status?: string;
}): Promise<TrialListResponse> {
  const qs = new URLSearchParams();
  if (params?.search) qs.set("search", params.search);
  if (params?.crop && params.crop !== "All") qs.set("crop", params.crop);
  if (params?.region && params.region !== "All") qs.set("region", params.region);
  if (params?.status && params.status !== "All") qs.set("status", params.status);
  const query = qs.toString();
  return request<TrialListResponse>(`/field-trials${query ? `?${query}` : ""}`);
}

export async function createFieldTrialApi(payload: {
  trial_code?: string;
  title: string;
  crop: string;
  region: string;
  location: string;
  product_name: string;
  active_ingredient: string;
  methodology?: string;
  start_date: string;
  end_date?: string;
  responsible_researcher: string;
}): Promise<TrialDetailResponse> {
  return request<TrialDetailResponse>("/field-trials", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchFieldTrialDetail(trialId: string): Promise<TrialDetailResponse> {
  return request<TrialDetailResponse>(`/field-trials/${encodeURIComponent(trialId)}`);
}

export async function addTrialPlotApi(
  trialId: string,
  payload: {
    plot_code: string;
    group_type: "control" | "treatment";
    treatment_name: string;
    dosage?: string;
    replicate_number: number;
    plot_area_sqm?: number;
    soil_type?: string;
  }
): Promise<TrialPlotOut> {
  return request<TrialPlotOut>(`/field-trials/${encodeURIComponent(trialId)}/plots`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function addTrialObservationApi(
  trialId: string,
  formData: FormData
): Promise<ObservationOut> {
  const token = getStoredToken();
  const headers: Record<string, string> = {};
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const response = await fetch(
    `${API_BASE_URL}/field-trials/${encodeURIComponent(trialId)}/observations`,
    { method: "POST", headers, body: formData }
  );
  if (!response.ok) {
    let message = `Observation failed (${response.status})`;
    try {
      const data = await response.json();
      if (data?.detail) message = data.detail;
    } catch {
      // ignore
    }
    throw new Error(message);
  }
  return response.json() as Promise<ObservationOut>;
}

export async function generateTrialAiEvidenceApi(trialId: string): Promise<AiEvidenceResponse> {
  return request<AiEvidenceResponse>(
    `/field-trials/${encodeURIComponent(trialId)}/ai-evidence`,
    { method: "POST" }
  );
}

export async function updateTrialReportStatusApi(
  trialId: string,
  report_status: "draft" | "reviewed" | "approved"
): Promise<TrialDetailResponse> {
  return request<TrialDetailResponse>(
    `/field-trials/${encodeURIComponent(trialId)}/report-status`,
    { method: "PATCH", body: JSON.stringify({ report_status }) }
  );
}

export async function downloadTrialPdfReportApi(trialId: string, trialCode: string): Promise<void> {
  const token = getStoredToken();
  const headers: Record<string, string> = {};
  if (token) headers["Authorization"] = `Bearer ${token}`;
  const response = await fetch(
    `${API_BASE_URL}/field-trials/${encodeURIComponent(trialId)}/report/pdf`,
    { headers }
  );
  if (!response.ok) throw new Error("Failed to download PDF report.");
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `${trialCode}-evidence-report.pdf`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export async function fetchIncidentsOverview(params?: {
  search?: string;
  category?: string;
  severity?: string;
  status?: string;
}): Promise<IncidentOverviewResponse> {
  const qs = new URLSearchParams();
  if (params?.search) qs.set("search", params.search);
  if (params?.category && params.category !== "All") qs.set("category", params.category);
  if (params?.severity && params.severity !== "All") qs.set("severity", params.severity);
  if (params?.status && params.status !== "All") qs.set("status", params.status);
  const query = qs.toString();
  return request<IncidentOverviewResponse>(`/incidents${query ? `?${query}` : ""}`);
}

export async function registerIncidentApi(formData: FormData): Promise<IncidentCaseDetail> {
  const token = getStoredToken();
  const headers: Record<string, string> = {};
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const response = await fetch(`${API_BASE_URL}/incidents`, {
    method: "POST",
    headers,
    body: formData,
  });
  if (!response.ok) {
    let message = `Registration failed (${response.status})`;
    try {
      const data = await response.json();
      if (data?.detail) message = data.detail;
    } catch {
      // ignore
    }
    throw new Error(message);
  }
  return response.json() as Promise<IncidentCaseDetail>;
}

export async function fetchIncidentDetail(caseId: string): Promise<IncidentCaseDetail> {
  return request<IncidentCaseDetail>(`/incidents/${encodeURIComponent(caseId)}`);
}

export async function updateIncidentCaseApi(
  caseId: string,
  payload: {
    status?: string;
    severity?: string;
    assigned_to?: string;
    escalated?: boolean;
    root_cause?: string;
    capa_actions?: string;
    resolution_details?: string;
    customer_communication?: string;
  }
): Promise<IncidentCaseDetail> {
  return request<IncidentCaseDetail>(`/incidents/${encodeURIComponent(caseId)}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function addIncidentEventApi(
  caseId: string,
  formData: FormData
): Promise<IncidentEventOut> {
  const token = getStoredToken();
  const headers: Record<string, string> = {};
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const response = await fetch(
    `${API_BASE_URL}/incidents/${encodeURIComponent(caseId)}/events`,
    { method: "POST", headers, body: formData }
  );
  if (!response.ok) {
    let message = `Event failed (${response.status})`;
    try {
      const data = await response.json();
      if (data?.detail) message = data.detail;
    } catch {
      // ignore
    }
    throw new Error(message);
  }
  return response.json() as Promise<IncidentEventOut>;
}

export async function generateIncidentAiEvidenceApi(
  caseId: string
): Promise<IncidentAiEvidenceResponse> {
  return request<IncidentAiEvidenceResponse>(
    `/incidents/${encodeURIComponent(caseId)}/ai-evidence`,
    { method: "POST" }
  );
}

export async function downloadIncidentPdfReportApi(
  caseId: string,
  caseNumber: string
): Promise<void> {
  const token = getStoredToken();
  const headers: Record<string, string> = {};
  if (token) headers["Authorization"] = `Bearer ${token}`;
  const response = await fetch(
    `${API_BASE_URL}/incidents/${encodeURIComponent(caseId)}/report/pdf`,
    { headers }
  );
  if (!response.ok) throw new Error("Failed to download PDF case report.");
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `${caseNumber}-case-report.pdf`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
