import { Dashboard } from "./Dashboard";
import { useCallback, useEffect, useState } from "react";
import { ApiClientError, fetchHealth, fetchReadiness } from "../api/client";
import { Badge, Button, Card } from "../components/ui/primitives";
import type { CheckState, HealthResponse, ReadyResponse } from "../types/api";

type ViewState =
  | { kind: "loading" }
  | { kind: "connected"; health: HealthResponse; ready: ReadyResponse }
  | { kind: "unavailable"; message: string; requestId: string | null };

function badgeToneForCheck(
  state: CheckState,
): "ok" | "warn" | "error" | "neutral" {
  switch (state) {
    case "ok":
      return "ok";
    case "unconfigured":
    case "unknown":
      return "warn";
    case "unavailable":
      return "error";
    case "not_implemented":
    default:
      return "neutral";
  }
}

export function App() {
  const [state, setState] = useState<ViewState>({ kind: "loading" });

  const loadStatus = useCallback(async (signal?: AbortSignal) => {
    setState({ kind: "loading" });
    try {
      const [health, ready] = await Promise.all([
        fetchHealth(signal),
        fetchReadiness(signal),
      ]);
      if (signal?.aborted) return;
      setState({ kind: "connected", health, ready });
    } catch (err) {
      if (signal?.aborted) return;
      if (err instanceof ApiClientError) {
        setState({
          kind: "unavailable",
          message: err.message,
          requestId: err.requestId,
        });
      } else {
        setState({
          kind: "unavailable",
          message: "Unable to reach the CUSTODIAN backend API.",
          requestId: null,
        });
      }
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void loadStatus(controller.signal);
    return () => controller.abort();
  }, [loadStatus]);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <header className="border-b border-slate-800 bg-slate-900/60">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-6 py-4">
          <div>
            <h1 className="text-xl font-semibold tracking-tight">CUSTODIAN</h1>
            <p className="text-xs text-slate-400">
              Evidence-verified incident intelligence · Read-only
            </p>
          </div>
          <Button
            onClick={() => void loadStatus()}
            disabled={state.kind === "loading"}
          >
            {state.kind === "loading" ? "Checking…" : "Refresh status"}
          </Button>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-5 px-6 py-8">
        {state.kind === "connected" && <Dashboard />}
        <Card>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-medium">Backend Connectivity</h2>
            {state.kind === "loading" && <Badge tone="neutral">Loading</Badge>}
            {state.kind === "connected" && (
              <Badge tone={state.ready.status === "ready" ? "ok" : "warn"}>
                {state.ready.status === "ready" ? "Ready" : "Degraded"}
              </Badge>
            )}
            {state.kind === "unavailable" && (
              <Badge tone="error">Unavailable</Badge>
            )}
          </div>

          {state.kind === "loading" && (
            <p className="mt-3 text-sm text-slate-400" role="status">
              Checking backend health and readiness endpoints…
            </p>
          )}

          {state.kind === "unavailable" && (
            <div className="mt-3 space-y-2 text-sm text-rose-300" role="alert">
              <p>{state.message}</p>
              {state.requestId && (
                <p className="font-mono text-xs text-slate-400">
                  Request ID: {state.requestId}
                </p>
              )}
            </div>
          )}

          {state.kind === "connected" && (
            <div className="mt-4 space-y-4">
              <dl className="grid grid-cols-1 gap-3 text-sm sm:grid-cols-3">
                <div className="rounded border border-slate-800 bg-slate-950/60 p-3">
                  <dt className="text-xs text-slate-400">API Health</dt>
                  <dd className="mt-1 font-medium text-emerald-300">
                    {state.health.status} (v{state.health.version})
                  </dd>
                </div>
                <div className="rounded border border-slate-800 bg-slate-950/60 p-3">
                  <dt className="text-xs text-slate-400">Provider Mode</dt>
                  <dd className="mt-1 font-medium">
                    {state.ready.provider_mode}{" "}
                    <span className="text-xs text-slate-400">
                      ({state.ready.provider_model})
                    </span>
                  </dd>
                </div>
                <div className="rounded border border-slate-800 bg-slate-950/60 p-3">
                  <dt className="text-xs text-slate-400">Daily Request Cap</dt>
                  <dd className="mt-1 font-medium">
                    {state.ready.daily_request_cap} req/day
                  </dd>
                </div>
              </dl>

              {state.ready.provider_mode === "mock" && (
                <p
                  className="rounded border border-amber-800/60 bg-amber-950/40 px-3 py-2 text-xs text-amber-200"
                  role="note"
                >
                  Mock provider mode is active for local/test verification. Mock
                  output does not represent live AI investigation capability.
                </p>
              )}

              <div>
                <h3 className="mb-2 text-xs font-medium uppercase tracking-wider text-slate-400">
                  Dependency Checks
                </h3>
                <ul className="divide-y divide-slate-800 rounded border border-slate-800">
                  {Object.entries(state.ready.checks).map(([name, status]) => (
                    <li
                      key={name}
                      className="flex items-center justify-between px-3 py-2 text-sm"
                    >
                      <span className="font-mono text-xs text-slate-300">
                        {name}
                      </span>
                      <Badge tone={badgeToneForCheck(status)}>{status}</Badge>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          )}
        </Card>

        {state.kind === "connected" && (
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
            <Card>
              <h2 className="text-sm font-medium">Implemented capabilities</h2>
              <ul className="mt-3 space-y-1.5 text-xs text-slate-300">
                {state.ready.implemented_features.map((item) => (
                  <li key={item} className="font-mono">
                    • {item}
                  </li>
                ))}
              </ul>
            </Card>
            <Card>
              <h2 className="text-sm font-medium">Pending qualification</h2>
              <ul className="mt-3 space-y-1.5 text-xs text-slate-400">
                {state.ready.pending_features.map((item) => (
                  <li key={item} className="font-mono">
                    ○ {item}
                  </li>
                ))}
              </ul>
            </Card>
          </div>
        )}

        <footer className="text-xs text-slate-500">
          Synthetic LogiFlow observations. Captured investigations retain their
          original provenance, policies and immutable assessments.
        </footer>
      </main>
    </div>
  );
}
