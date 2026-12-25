import type {
  DataSourcesResponse,
  HealthResponse,
  ImpactContext,
  IncidentFilters,
  IncidentsResponse,
  InvestigationExport,
  PlatformHistoryResponse,
  PlatformResponse,
  PortableAssessment,
  PortableCase,
  ReadyResponse,
} from "../types/api";

export const API_BASE =
  (import.meta.env.VITE_API_BASE as string | undefined) ?? "/api/v1";

export class ApiClientError extends Error {
  readonly status: number;
  readonly requestId: string | null;
  readonly code: string | null;

  constructor(
    message: string,
    status: number,
    requestId: string | null = null,
    code: string | null = null,
  ) {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.requestId = requestId;
    this.code = code;
  }
}

async function getJson<T>(path: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    method: "GET",
    headers: { Accept: "application/json" },
    signal,
  });
  const requestId = response.headers.get("X-Request-ID");
  if (!response.ok) {
    throw new ApiClientError(
      `Data unavailable (HTTP ${response.status})`,
      response.status,
      requestId,
    );
  }
  return (await response.json()) as T;
}

export async function fetchHealth(
  signal?: AbortSignal,
): Promise<HealthResponse> {
  const response = await fetch(`${API_BASE}/health`, {
    method: "GET",
    headers: { Accept: "application/json" },
    signal,
  });
  const requestId = response.headers.get("X-Request-ID");
  if (!response.ok) {
    throw new ApiClientError(
      `Health check failed with HTTP ${response.status}`,
      response.status,
      requestId,
    );
  }
  return (await response.json()) as HealthResponse;
}

export async function fetchReadiness(
  signal?: AbortSignal,
): Promise<ReadyResponse> {
  const response = await fetch(`${API_BASE}/ready`, {
    method: "GET",
    headers: { Accept: "application/json" },
    signal,
  });
  const requestId = response.headers.get("X-Request-ID");
  // /api/v1/ready intentionally returns 503 with a valid ReadyResponse payload when dependencies are degraded.
  if (response.status === 200 || response.status === 503) {
    const contentType = response.headers.get("content-type") ?? "";
    if (contentType.includes("application/json")) {
      return (await response.json()) as ReadyResponse;
    }
  }
  throw new ApiClientError(
    `Readiness check failed with HTTP ${response.status}`,
    response.status,
    requestId,
  );
}

export function fetchPlatform(signal?: AbortSignal): Promise<PlatformResponse> {
  return getJson<PlatformResponse>("/platform", signal);
}

export function fetchPlatformHistory(
  limit = 48,
  signal?: AbortSignal,
): Promise<PlatformHistoryResponse> {
  return getJson<PlatformHistoryResponse>(
    `/platform/history?limit=${encodeURIComponent(String(limit))}`,
    signal,
  );
}

export function fetchIncidents(
  filters: IncidentFilters = {},
  signal?: AbortSignal,
): Promise<IncidentsResponse> {
  const params = new URLSearchParams();
  if (filters.limit) params.set("limit", String(filters.limit));
  if (filters.q?.trim()) params.set("q", filters.q.trim());
  if (filters.severity) params.set("severity", filters.severity);
  if (filters.component_id) params.set("component_id", filters.component_id);
  if (filters.outcome) params.set("outcome", filters.outcome);
  if (filters.run_scope && filters.run_scope !== "all") {
    params.set("run_scope", filters.run_scope);
  }
  const qs = params.toString();
  return getJson<IncidentsResponse>(`/incidents${qs ? `?${qs}` : ""}`, signal);
}

export function fetchInvestigationExport(
  jobId: string,
  signal?: AbortSignal,
): Promise<InvestigationExport> {
  return getJson<InvestigationExport>(
    `/investigations/${encodeURIComponent(jobId)}/export`,
    signal,
  );
}

export function fetchInvestigationImpact(
  jobId: string,
  signal?: AbortSignal,
): Promise<ImpactContext> {
  return getJson<ImpactContext>(
    `/investigations/${encodeURIComponent(jobId)}/impact`,
    signal,
  );
}

export function fetchDataSources(
  signal?: AbortSignal,
): Promise<DataSourcesResponse> {
  return getJson<DataSourcesResponse>("/data-sources", signal);
}

export function fetchPortableCases(
  signal?: AbortSignal,
): Promise<{ items: PortableCase[] }> {
  return getJson<{ items: PortableCase[] }>("/portable", signal);
}

export function fetchPortableCase(
  caseId: string,
  signal?: AbortSignal,
): Promise<PortableAssessment> {
  return getJson<PortableAssessment>(
    `/portable/${encodeURIComponent(caseId)}`,
    signal,
  );
}
