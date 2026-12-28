export type NavSection =
  | "import"
  | "overview"
  | "monitoring"
  | "incidents"
  | "sources"
  | "demo";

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
  scope?: "full" | "judge";
  source_generation_enabled?: boolean;
  checks: ReadinessChecks;
  provider_mode: ProviderMode;
  provider_model: string;
  daily_request_cap: number;
  implemented_features: string[];
  pending_features: string[];
  as_of: string;
}

export interface ComponentMetricPill {
  label: string;
  value: string;
  unit: string;
}

export interface ComponentSummary {
  component_id: string;
  display_name: string;
  domain: string;
  kind: string;
  status: "healthy" | "degraded" | "stale" | "empty";
  metrics: ComponentMetricPill[];
}

export interface DependencyEdge {
  upstream_id: string;
  downstream_id: string;
  relation: string;
}

export interface MonitorOverview {
  active_run_id: string | null;
  monitor_updated_at: string | null;
  monitor_cursor_at?: string | null;
  monitor_source_status: string | null;
  active_jobs: number | null;
  queued_jobs: number | null;
  total_incidents: number | null;
  total_signals: number | null;
  total_investigations: number | null;
  total_verifications: number | null;
  total_portable_cases: number | null;
}

export interface PlatformResponse {
  synthetic: boolean;
  status: "healthy" | "degraded" | "stale" | "empty";
  pipeline_reconciled?: boolean;
  run_id?: string | null;
  run_first_bucket?: string | null;
  total_windows?: number;
  processed_row_count?: number;
  row_ceiling?: number;
  latest_window?: {
    run_id: string;
    bucket_start: string;
    bucket_end: string;
    finished_at: string;
  };
  freshness_seconds?: number;
  event_freshness_seconds?: number | null;
  metrics: Record<string, unknown>[];
  dependencies?: DependencyEdge[];
  components?: ComponentSummary[];
  source_storage_bytes?: number;
  storage_ceiling_bytes?: number;
  storage_reserve_bytes?: number;
  retention_hours_limit?: number;
  monitor?: MonitorOverview;
  as_of?: string;
}

export interface PlatformWindow {
  pipeline_run_id: string;
  bucket_start: string;
  bucket_end: string;
  finished_at: string;
  status: string;
  input_count: number;
  output_count: number;
  reported_window_output: number;
  rejected_count: number;
  duplicate_count: number;
  filtered_count: number;
  pipeline_backlog_count: number;
  source_backlog_count: number;
  backlog_count: number;
  distinct_shipments: number;
  expected_eligible_count: number | null;
  invalid_sequence_count: number;
  source_attempts: number;
  source_successes: number;
  source_429_count: number;
  latency_ms: number | null;
  duration_ms: number | null;
  freshness_sec: number | null;
  completeness_ratio: number | null;
  rejection_rate: number | null;
  duplicate_rate: number | null;
  source_429_rate: number | null;
  invalid_sequence_rate: number | null;
}

export interface PlatformHistoryResponse {
  synthetic: boolean;
  data_origin?: string;
  run_id: string | null;
  window_seconds?: number;
  total_windows?: number;
  returned_windows?: number;
  latest_finished_at?: string | null;
  freshness_seconds?: number;
  logical_age_hours?: number;
  retention_hours_limit?: number;
  source_storage_bytes?: number;
  storage_ceiling_bytes?: number;
  storage_reserve_bytes?: number;
  processed_row_count?: number;
  row_ceiling?: number;
  windows: PlatformWindow[];
  as_of: string;
}

export interface IncidentItem {
  incident_id: string;
  signal_id?: string;
  source_run_id?: string;
  title: string;
  severity: string;
  state: string;
  component_id: string;
  metric_name: string;
  observed: number | string;
  baseline: number | string | null;
  window_start?: string;
  window_end?: string;
  reason_code?: string;
  domain?: string;
  investigation_id: string | null;
  investigation_state: string | null;
  investigation_model_id?: string | null;
  requested_provider?: string | null;
  actual_provider?: string | null;
  actual_model_id?: string | null;
  fallback_enabled?: boolean | null;
  provider_transitions?: ProviderTransition[] | null;
  request_count?: number | null;
  tool_count?: number | null;
  input_tokens?: number | null;
  output_tokens?: number | null;
  wall_ms?: number | null;
  provider_mode?: string | null;
  prompt_version?: string | null;
  termination_code?: string | null;
  latest_verification_id?: string | null;
  latest_verification_outcome?: string | null;
  latest_confidence_score?: number | null;
  latest_confidence_band?: string | null;
  latest_root_component?: string | null;
  latest_root_mechanism?: string | null;
  latest_retrospective?: boolean;
  verification_count?: number;
  correlated_signal_count?: number;
  is_active_run?: boolean;
  opened_at: string;
  updated_at?: string;
}

export interface IncidentsResponse {
  items: IncidentItem[];
  active_run_id?: string | null;
  total_matching?: number;
  as_of?: string;
}

export interface InvestigationReport {
  schema_version?: string;
  investigation_id?: string;
  signal_id?: string;
  outcome: string;
  domain?: string;
  severity: string;
  root_cause: {
    component_id: string;
    mechanism_code?: string;
    statement: string;
    claim_ids?: string[];
  } | null;
  confidence: {
    score: number;
    band?: string;
    kind?: string;
    explanation: string;
    breakdown: unknown;
  };
  missing_evidence: string[];
  limitations: string[];
  causal_chain: {
    from_component: string;
    to_component: string;
    relation: string;
    status?: string;
    claim_ids?: string[];
  }[];
  alternatives: {
    hypothesis_id: string;
    statement: string;
    status: string;
    support_ids?: string[];
    contradiction_ids?: string[];
  }[];
  observed_facts?: { claim_id: string; evidence_ids: string[] }[];
  usage: {
    requests: number;
    tool_calls: number;
    input_tokens: number | null;
    output_tokens: number | null;
    time_ms: number;
    provider_mode: string;
    model_id?: string;
    prompt_version: string;
  };
}

export interface ClaimDecision {
  claim_id: string;
  candidate_key?: string;
  state: string;
  reason: string;
  statement: string;
  observation_keys?: string[];
  evidence_ids: string[];
}

export interface VerificationRecord {
  verification_id: string;
  policy_version?: string;
  policy_sha256?: string;
  snapshot_sha256?: string;
  result_sha256?: string;
  created_at?: string;
  result: {
    retrospective?: boolean;
    selection?: string;
    verified_at?: string;
    snapshot_sha256?: string;
    report: InvestigationReport;
    claims: ClaimDecision[];
  };
}

export interface EvidenceRecord {
  evidence_id: string;
  call_id?: string;
  fact_kind: string;
  source_system?: string;
  component_id?: string | null;
  window_start?: string | null;
  window_end?: string | null;
  source_group: string;
  validity?: string;
  completeness: string;
  retrieved_at: string;
  result_hash?: string;
  truncated?: boolean;
  facts: unknown;
}

export interface TraceRecord {
  seq: number;
  occurred_at: string;
  event_type: string;
  safe_payload: unknown;
}

export interface ToolCallRecord {
  call_id: string;
  seq: number;
  tool_name: string;
  status: string;
  error_code: string | null;
  row_count: number;
  duration_ms: number | null;
  started_at: string;
}

export interface ProviderTransition {
  from_provider: string;
  from_model: string;
  to_provider: string;
  to_model: string;
  reason: string;
  error_code: string;
  status_code?: number | null;
  request_id?: string;
  stage?: string;
  occurred_at: string;
}

export interface ProviderUsageBucket {
  provider_id: string;
  models: string[];
  requests: number;
  ok_requests: number;
  error_requests: number;
  measured_requests: number;
  estimated_requests: number;
  unknown_requests: number;
  input_tokens: number | null;
  output_tokens: number | null;
  reasoning_tokens: number | null;
  cached_tokens: number | null;
  total_tokens: number | null;
  cost_in_usd_ticks: number | null;
  estimated_cost_usd: number | null;
  cost_sources: string[];
}

export interface ProviderAccounting {
  requested_provider: string | null;
  actual_provider: string | null;
  actual_model_id: string | null;
  fallback_enabled: boolean | null;
  fallback_provider: string | null;
  provider_transitions: ProviderTransition[] | null;
  provider_policy_version: string | null;
  usage_by_provider: Record<string, ProviderUsageBucket>;
}

export interface ProviderCallRecord {
  request_id: string;
  requested_at: string;
  provider_id?: string | null;
  model_id: string;
  operation: string;
  status: string | null;
  error_code: string | null;
  usage_kind?: string | null;
  input_tokens: number | null;
  output_tokens: number | null;
  thinking_tokens: number | null;
  cached_tokens?: number | null;
  total_tokens: number | null;
  cost_in_usd_ticks?: number | null;
  estimated_cost_usd?: number | null;
  cost_source?: string | null;
  execution_class?: string;
  provider_mode?: string;
  safe_response?: Record<string, unknown> | null;
}

export interface InvestigationExport {
  investigation: {
    investigation_id?: string;
    incident_id?: string;
    attempt?: number;
    state: string;
    termination_code: string | null;
    provider_mode?: string;
    model_id?: string;
    requested_provider?: string | null;
    actual_provider?: string | null;
    actual_model_id?: string | null;
    fallback_enabled?: boolean | null;
    fallback_provider?: string | null;
    provider_transitions?: ProviderTransition[] | null;
    provider_policy_version?: string | null;
    prompt_version?: string;
    queued_at?: string;
    start_at?: string | null;
    end_at?: string | null;
    cutoff_at?: string;
    request_count?: number;
    tool_count?: number;
    input_tokens?: number | null;
    output_tokens?: number | null;
    wall_ms?: number | null;
    execution_class?: string;
    config_hash?: string;
  };
  provider_accounting?: ProviderAccounting;
  verification: VerificationRecord[];
  evidence: EvidenceRecord[];
  trace: TraceRecord[];
  tools?: ToolCallRecord[];
  provider?: ProviderCallRecord[];
  model_diagnostics?: Record<string, unknown>[];
}

export interface ImpactContext {
  schema_version?: string;
  snapshot_sha256?: string;
  observation_cutoff?: string;
  symptom_component?: string;
  severity: string;
  severity_basis: string;
  severity_limitations?: string;
  first_affected_component?: string | null;
  first_affected_limitation?: string;
  observed_populations: {
    pipeline_run_id?: string;
    component_id: string;
    input_count: number;
    output_count: number;
    rejected_count: number;
    duplicate_count?: number;
    backlog_count: number;
    status?: string;
    evidence_ids: string[];
  }[];
  potential_downstream: string[];
  dependencies: {
    upstream_id: string;
    downstream_id: string;
    relation?: string;
    evidence_ids: string[];
  }[];
  business_impact?: string | null;
  sla_breach?: string | null;
  owner?: string | null;
  limitations?: string[];
}

export interface DataSourcesResponse {
  source: {
    id: string;
    name: string;
    kind: string;
    synthetic: boolean;
    status: "ok" | "stale" | "empty" | "unconfigured" | "unavailable";
    database_name?: string | null;
    db_role?: string | null;
    read_only_enforced: boolean;
    run_id?: string | null;
    last_observed_at?: string | null;
    freshness_seconds?: number | null;
    logical_age_hours?: number | null;
    retention_hours_limit?: number;
    total_windows?: number;
    processed_row_count?: number;
    row_ceiling?: number;
    source_storage_bytes?: number | null;
    storage_ceiling_bytes?: number;
    storage_reserve_bytes?: number;
    views: { table_name: string; privileges: string[] }[];
    components: {
      component_id: string;
      display_name: string;
      domain: string;
      kind: string;
      active: boolean;
    }[];
    artifacts: {
      component_id: string;
      artifact_kind: string;
      version: string;
      approved_sql_key: string | null;
      sha256_prefix: string;
      created_at: string;
    }[];
    recent_changes: {
      change_id: string;
      component_id: string;
      effective_at: string;
      description: string;
    }[];
  };
  metadata: {
    id: string;
    name: string;
    kind: string;
    status: "ok" | "unconfigured" | "unavailable";
    role_scope: string;
  } & MonitorOverview;
  tools: { name: string; mode: string; summary: string }[];
  runtime_policy: {
    provider_mode: ProviderMode;
    default_provider?: "gemini" | "grok" | "groq" | (string & {});
    provider_model: string;
    provider_fallback_enabled?: boolean;
    provider_fallback_provider?: "gemini" | "grok" | "groq" | (string & {}) | null;
    providers?: {
      provider_id: "gemini" | "grok" | "groq" | (string & {});
      model: string;
      configured: boolean;
      paid_authorized: boolean;
      billing_mode: string;
      daily_request_cap: number;
      demo_reserve: number;
      rpm_cap: number;
      tpm_cap: number;
      supports_token_count: boolean;
      supports_json_schema: boolean;
    }[];
    auto_monitoring_enabled: boolean;
    detect_poll_sec: number;
    auto_investigation_enabled: boolean;
    daily_request_cap: number;
    demo_reserve: number;
    rpm_cap: number;
    tpm_cap: number;
    job_timeout_sec: number;
    job_max_requests: number;
    job_max_tools: number;
    provider_max_retries: number;
    replay_enabled: boolean;
    operator_decision_auth_configured?: boolean;
  };
  unimplemented_integrations: {
    id: string;
    name: string;
    category: string;
    status: string;
    reason: string;
  }[];
  as_of: string;
}

export interface PortableCase {
  case_id: string;
  created_at?: string;
  provenance: string;
  outcome: string;
  playbook: string;
}

export interface PortableAssessment {
  outcome: string;
  execution_mode: string;
  provenance: string;
  playbook?: string;
  root_cause: { component: string; check_kind: string } | null;
  confidence: { candidates: { score: number; blocking_gates: string[] }[] };
  impact: Record<string, unknown>;
  limitations: string[];
  usage: { tool_calls: number; provider_requests: number; latency_ms: number };
}

export interface IncidentFilters {
  q?: string;
  severity?: string;
  component_id?: string;
  outcome?: string;
  run_scope?: "all" | "active" | "historical";
  limit?: number;
}
