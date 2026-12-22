import type { HealthResponse, ReadyResponse } from "../types/api";

export const API_BASE = (import.meta.env.VITE_API_BASE as string | undefined) ?? "/api/v1";

export class ApiClientError extends Error {
  readonly status: number;
  readonly requestId: string | null;

  constructor(message: string, status: number, requestId: string | null = null) {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.requestId = requestId;
  }
}

export async function fetchHealth(signal?: AbortSignal): Promise<HealthResponse> {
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

export async function fetchReadiness(signal?: AbortSignal): Promise<ReadyResponse> {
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
