import { render, screen, waitFor } from "@testing-library/react";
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

afterEach(() => {
  vi.restoreAllMocks();
});

describe("CUSTODIAN Foundation App", () => {
  it("renders loading state before responses arrive", () => {
    vi.stubGlobal("fetch", vi.fn(() => new Promise(() => {})));
    render(<App />);
    expect(screen.getByText(/Checking backend health/i)).toBeInTheDocument();
  });

  it("renders connected degraded status from 503 readiness payload", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => {
        if (url.endsWith("/health")) {
          return new Response(JSON.stringify(mockHealth), {
            status: 200,
            headers: { "content-type": "application/json" },
          });
        }
        return new Response(JSON.stringify(mockReadyDegraded), {
          status: 503,
          headers: { "content-type": "application/json" },
        });
      }),
    );

    render(<App />);
    await waitFor(() => {
      expect(screen.getByText(/Degraded \(Phase 01\)/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/Mock provider mode is active/i)).toBeInTheDocument();
    expect(screen.getByText("metadata_db")).toBeInTheDocument();
    expect(screen.getByText(/logiflow_database_migrations_phase_02/)).toBeInTheDocument();
  });

  it("renders unavailable state when backend cannot be reached", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => {
      throw new TypeError("Failed to fetch");
    }));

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
      vi.fn(async () =>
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
