export type CheckState =
  | "ok"
  | "unavailable"
  | "unconfigured"
  | "not_implemented"
  | "unknown";

export type ReadyStatus = "ready" | "degraded";
export type ProviderMode = "live" | "mock";

export interface HealthResponse {
  status: "ok";
  version: string;
  commit: string | null;
  phase: "phase-01";
}

export interface ReadinessChecks {
  metadata_db: CheckState;
  source_db: CheckState;
  source_freshness: CheckState;
  provider_config: CheckState;
  simulator: CheckState;
}

export interface ReadyResponse {
  status: ReadyStatus;
  checks: ReadinessChecks;
  provider_mode: ProviderMode;
  provider_model: string;
  daily_request_cap: number;
  implemented_features: string[];
  pending_features: string[];
  as_of: string;
}

export interface ApiErrorBody {
  error: {
    code: string;
    message: string;
    request_id: string;
    retryable: boolean;
  };
}
