import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "../src/app/App";

const mockHealth = {
  status: "ok",
  version: "0.1.0",
  commit: null,
  phase: "phase-01",
};

const mockReadyDegraded = {
  status: "degraded",
  checks: {
    metadata_db: "unconfigured",
    source_db: "unconfigured",
    source_freshness: "not_implemented",
    provider_config: "ok",
    simulator: "not_implemented",
  },
  provider_mode: "mock",
  provider_model: "gemini-helium",
  daily_request_cap: 12,
  implemented_features: ["health_endpoint", "readiness_endpoint"],
  pending_features: ["logiflow_database_migrations_phase_02"],
  as_of: "2026-12-19T16:00:00Z",
};

const mockPlatform = {
  synthetic: true,
  status: "healthy",
  pipeline_reconciled: true,
  run_id: "9fe62230-1444-5ff7-83c9-dcb0c15fa972",
  total_windows: 120,
  processed_row_count: 10800,
  row_ceiling: 2000000,
  freshness_seconds: 4.2,
  source_storage_bytes: 50000000,
  storage_ceiling_bytes: 4000000000,
  storage_reserve_bytes: 67108864,
  metrics: [{ raw_count: 90, emitted: 90, rejected: 0 }],
  dependencies: [
    { upstream_id: "source_api", downstream_id: "raw_ingest", relation: "feeds" },
  ],
  components: [
    {
      component_id: "source_api",
      display_name: "source_api",
      domain: "source",
      kind: "source",
      status: "healthy",
      metrics: [{ label: "Requests", value: "6/6", unit: "ok/total" }],
    },
    {
      component_id: "raw_ingest",
      display_name: "raw_ingest",
      domain: "ingestion",
      kind: "pipeline",
      status: "healthy",
      metrics: [{ label: "Raw events", value: "90", unit: "rows" }],
    },
  ],
};

const mockDataSources = {
  source: {
    id: "logiflow_postgres",
    name: "LogiFlow Synthetic Data Platform",
    kind: "PostgreSQL 18 (curated observe schema)",
    synthetic: true,
    status: "ok",
    database_name: "logiflow",
    db_role: "custodian_reader",
    read_only_enforced: true,
    views: [{ table_name: "pipeline_runs", privileges: ["SELECT"] }],
    components: [],
    artifacts: [],
    recent_changes: [],
  },
  metadata: {
    id: "custodian_metadata",
    name: "Custodian Metadata Store",
    kind: "PostgreSQL 18 (app schema)",
    status: "ok",
    role_scope: "custodian_meta",
    active_run_id: null,
    monitor_updated_at: null,
    monitor_source_status: "live",
    active_jobs: 0,
    queued_jobs: 0,
    total_incidents: 0,
    total_signals: 0,
    total_investigations: 0,
    total_verifications: 0,
    total_portable_cases: 0,
  },
  tools: [
    { name: "get_metrics", mode: "read_only", summary: "Read bounded metrics." },
  ],
  runtime_policy: {
    provider_mode: "mock",
    provider_model: "gemini-helium",
    auto_monitoring_enabled: true,
    detect_poll_sec: 5,
    auto_investigation_enabled: false,
    daily_request_cap: 12,
    demo_reserve: 3,
    rpm_cap: 5,
    tpm_cap: 50000,
    job_timeout_sec: 300,
    job_max_requests: 8,
    job_max_tools: 12,
    provider_max_retries: 1,
    replay_enabled: false,
  },
  unimplemented_integrations: [
    {
      id: "gcp_connector",
      name: "Direct GCP Cloud Connector",
      category: "Cloud",
      status: "not_implemented",
      reason: "No direct connector wired.",
    },
  ],
  as_of: "2026-12-22T12:00:00Z",
};

const mockHistory = {
  synthetic: true,
  data_origin: "live_synthetic_pipeline",
  run_id: "9fe62230-1444-5ff7-83c9-dcb0c15fa972",
  window_seconds: 30,
  total_windows: 2,
  returned_windows: 2,
  latest_finished_at: "2026-12-22T12:00:00Z",
  freshness_seconds: 5.0,
  logical_age_hours: 1.5,
  retention_hours_limit: 168,
  source_storage_bytes: 50000000,
  storage_ceiling_bytes: 4000000000,
  storage_reserve_bytes: 67108864,
  processed_row_count: 180,
  row_ceiling: 2000000,
  windows: [
    {
      pipeline_run_id: "w-1",
      bucket_start: "2026-12-20T06:00:00Z",
      bucket_end: "2026-12-20T06:00:30Z",
      finished_at: "2026-12-22T11:59:30Z",
      status: "succeeded",
      input_count: 90,
      output_count: 90,
      reported_window_output: 90,
      rejected_count: 0,
      duplicate_count: 0,
      filtered_count: 0,
      pipeline_backlog_count: 0,
      source_backlog_count: 0,
      backlog_count: 0,
      distinct_shipments: 30,
      expected_eligible_count: 90,
      invalid_sequence_count: 0,
      source_attempts: 6,
      source_successes: 6,
      source_429_count: 0,
      latency_ms: 30.2,
      duration_ms: 510,
      freshness_sec: 5.0,
      completeness_ratio: 1.0,
      rejection_rate: 0.0,
      duplicate_rate: 0.0,
      source_429_rate: 0.0,
      invalid_sequence_rate: 0.0,
    },
    {
      pipeline_run_id: "w-2",
      bucket_start: "2026-12-20T06:00:30Z",
      bucket_end: "2026-12-20T06:01:00Z",
      finished_at: "2026-12-22T12:00:00Z",
      status: "succeeded",
      input_count: 90,
      output_count: 90,
      reported_window_output: 90,
      rejected_count: 0,
      duplicate_count: 0,
      filtered_count: 0,
      pipeline_backlog_count: 0,
      source_backlog_count: 0,
      backlog_count: 0,
      distinct_shipments: 30,
      expected_eligible_count: 90,
      invalid_sequence_count: 0,
      source_attempts: 6,
      source_successes: 6,
      source_429_count: 0,
      latency_ms: 32.1,
      duration_ms: 498,
      freshness_sec: 5.0,
      completeness_ratio: 1.0,
      rejection_rate: 0.0,
      duplicate_rate: 0.0,
      source_429_rate: 0.0,
      invalid_sequence_rate: 0.0,
    },
  ],
  as_of: "2026-12-22T12:00:05Z",
};

function stubConnectedFetch() {
  return vi.fn(async (url: string) => {
    if (url.endsWith("/health")) {
      return new Response(JSON.stringify(mockHealth), {
        status: 200,
        headers: { "content-type": "application/json" },
      });
    }
    if (url.endsWith("/ready")) {
      return new Response(JSON.stringify(mockReadyDegraded), {
        status: 503,
        headers: { "content-type": "application/json" },
      });
    }
    if (url.includes("/platform/history")) {
      return new Response(JSON.stringify(mockHistory), {
        status: 200,
        headers: { "content-type": "application/json" },
      });
    }
    if (url.endsWith("/platform")) {
      return new Response(JSON.stringify(mockPlatform), {
        status: 200,
        headers: { "content-type": "application/json" },
      });
    }
    if (url.includes("/data-sources")) {
      return new Response(JSON.stringify(mockDataSources), {
        status: 200,
        headers: { "content-type": "application/json" },
      });
    }
    if (url.includes("/incidents")) {
      return new Response(JSON.stringify({ items: [], total_matching: 0 }), {
        status: 200,
        headers: { "content-type": "application/json" },
      });
    }
    return new Response(JSON.stringify({ items: [] }), {
      status: 200,
      headers: { "content-type": "application/json" },
    });
  });
}

afterEach(() => {
  vi.restoreAllMocks();
  window.history.replaceState(null, "", "/");
});

describe("Custodian Incident Intelligence App", () => {
  it("renders loading state before responses arrive", () => {
    vi.stubGlobal("fetch", vi.fn(() => new Promise(() => {})));
    render(<App />);
    expect(screen.getByText(/Checking backend health/i)).toBeInTheDocument();
  });

  it("renders connected degraded status from 503 readiness payload", async () => {
    vi.stubGlobal("fetch", stubConnectedFetch());

    render(<App />);
    await waitFor(() => {
      expect(screen.getAllByText(/Degraded/i).length).toBeGreaterThan(0);
    });
    expect(screen.getByText(/Mock provider mode is active/i)).toBeInTheDocument();
    expect(screen.getByText("metadata_db")).toBeInTheDocument();
    expect(
      screen.getByText(/logiflow_database_migrations_phase_02/),
    ).toBeInTheDocument();
  });

  it("navigates across sections with truthful boundaries and history support", async () => {
    vi.stubGlobal("fetch", stubConnectedFetch());
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText(/Pipeline data flow/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getAllByRole("button", { name: "Live Monitoring" })[0]!);
    expect(
      await screen.findByText(/Throughput & reconciliation/i),
    ).toBeInTheDocument();
    expect(window.location.search).toContain("view=monitoring");

    fireEvent.click(screen.getAllByRole("button", { name: "Data Sources" })[0]!);
    expect(await screen.findByText(/observe\.pipeline_runs/i)).toBeInTheDocument();
    expect(screen.getByText(/Direct GCP Cloud Connector/i)).toBeInTheDocument();

    fireEvent.click(screen.getAllByRole("button", { name: "Demo Lab" })[0]!);
    expect(
      await screen.findByRole("heading", { name: /Role & authority boundary/i }),
    ).toBeInTheDocument();
    expect(screen.getByText(/custodian_reader/i)).toBeInTheDocument();

    // Verify popstate responds to browser back/forward navigation.
    window.history.replaceState(null, "", "/?view=overview");
    fireEvent(window, new PopStateEvent("popstate"));
    expect(await screen.findByText(/Pipeline data flow/i)).toBeInTheDocument();
  });

  it("keeps KPI strip tooltips unclipped on Overview and Live Monitoring", async () => {
    vi.stubGlobal("fetch", stubConnectedFetch());
    render(<App />);

    const freshnessBtn = await screen.findByRole("button", {
      name: "About data freshness",
    });
    const overviewKpiPanel = freshnessBtn.closest("section");
    expect(overviewKpiPanel).not.toBeNull();
    expect(overviewKpiPanel).not.toHaveClass("overflow-hidden");

    fireEvent.mouseEnter(freshnessBtn);
    const freshnessTip = screen.getByRole("tooltip");
    expect(freshnessTip).toHaveTextContent(/finalized 30-second window/i);
    expect(overviewKpiPanel?.contains(freshnessTip)).toBe(false);

    fireEvent.click(screen.getAllByRole("button", { name: "Live Monitoring" })[0]!);
    const eventLagBtn = await screen.findByRole("button", {
      name: "About Event lag",
    });
    const monitoringKpiPanel = eventLagBtn.closest("section");
    expect(monitoringKpiPanel).not.toBeNull();
    expect(monitoringKpiPanel).not.toHaveClass("overflow-hidden");
  });

  it("renders unavailable state when backend cannot be reached", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => {
        throw new TypeError("Failed to fetch");
      }),
    );

    render(<App />);
    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent(
        /Unable to reach the CUSTODIAN backend API/i,
      );
    });
  });

  it("renders error state on unexpected HTTP 500 response", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(
        async () =>
          new Response("Internal Server Error", {
            status: 500,
            headers: { "X-Request-ID": "req-500-test" },
          }),
      ),
    );

    render(<App />);
    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent(/HTTP 500/i);
    });
    expect(screen.getByText(/req-500-test/i)).toBeInTheDocument();
  });
});
