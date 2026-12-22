import { useCallback, useEffect, useState, type ReactNode } from "react";
import {
  ApiClientError,
  fetchHealth,
  fetchIncidents,
  fetchPlatform,
  fetchReadiness,
} from "../api/client";
import type {
  HealthResponse,
  IncidentItem,
  NavSection,
  PlatformResponse,
  ReadyResponse,
} from "../types/api";
import { OverviewSection } from "../features/overview/OverviewSection";
import { LiveMonitoringSection } from "../features/monitoring/LiveMonitoringSection";
import { IncidentsSection } from "../features/incidents/IncidentsSection";
import { DataSourcesSection } from "../features/sources/DataSourcesSection";
import { DemoLabSection } from "../features/demo/DemoLabSection";
import {
  Badge,
  Button,
  Icons,
  LoadingBlock,
  StatusDot,
  cn,
} from "../components/ui/primitives";

type ConnectionState =
  | { kind: "loading" }
  | { kind: "connected"; health: HealthResponse; ready: ReadyResponse }
  | { kind: "unavailable"; message: string; requestId: string | null };

const NAV_ITEMS: { id: NavSection; label: string; icon: ReactNode }[] = [
  { id: "overview", label: "Overview", icon: Icons.overview },
  { id: "monitoring", label: "Live Monitoring", icon: Icons.monitoring },
  { id: "incidents", label: "Incidents", icon: Icons.incidents },
  { id: "sources", label: "Data Sources", icon: Icons.sources },
  { id: "demo", label: "Demo Lab", icon: Icons.demo },
];

function initialNav(): NavSection {
  const params = new URLSearchParams(location.search);
  const inv = params.get("investigation");
  if (inv && /^[a-f0-9-]{36}$/i.test(inv)) return "incidents";
  const view = params.get("view");
  if (
    view === "overview" ||
    view === "monitoring" ||
    view === "incidents" ||
    view === "sources" ||
    view === "demo"
  ) {
    return view;
  }
  return "overview";
}

function initialInvestigation(): string | null {
  const value = new URLSearchParams(location.search).get("investigation");
  return value && /^[a-f0-9-]{36}$/i.test(value) ? value : null;
}

export function App() {
  const [conn, setConn] = useState<ConnectionState>({ kind: "loading" });
  const [nav, setNav] = useState<NavSection>(initialNav);
  const [selectedJob, setSelectedJob] = useState<string | null>(
    initialInvestigation,
  );
  const [platform, setPlatform] = useState<PlatformResponse | null>(null);
  const [platformError, setPlatformError] = useState<string | null>(null);
  const [incidents, setIncidents] = useState<IncidentItem[] | null>(null);

  const loadStatus = useCallback(async (signal?: AbortSignal) => {
    setConn({ kind: "loading" });
    try {
      const [health, ready] = await Promise.all([
        fetchHealth(signal),
        fetchReadiness(signal),
      ]);
      if (signal?.aborted) return;
      setConn({ kind: "connected", health, ready });
    } catch (err) {
      if (signal?.aborted) return;
      if (err instanceof ApiClientError) {
        setConn({
          kind: "unavailable",
          message: err.message,
          requestId: err.requestId,
        });
      } else {
        setConn({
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

  // Poll live platform + incident summary while connected (zero external AI calls).
  useEffect(() => {
    if (conn.kind !== "connected") return;
    const controller = new AbortController();
    let inFlight = false;

    async function loadSummary() {
      if (inFlight) return;
      inFlight = true;
      try {
        const [platRes, incRes] = await Promise.allSettled([
          fetchPlatform(controller.signal),
          fetchIncidents({ limit: 50 }, controller.signal),
        ]);
        if (controller.signal.aborted) return;
        if (platRes.status === "fulfilled") {
          setPlatform(platRes.value);
          setPlatformError(null);
        } else {
          setPlatformError("Source database unavailable or unconfigured.");
        }
        if (incRes.status === "fulfilled") {
          setIncidents(incRes.value.items);
        } else {
          setIncidents([]);
        }
      } finally {
        inFlight = false;
      }
    }

    void loadSummary();
    const timer = setInterval(() => void loadSummary(), 15_000);
    return () => {
      controller.abort();
      clearInterval(timer);
    };
  }, [conn.kind]);

  const navigate = useCallback((section: NavSection) => {
    setNav(section);
    const params = new URLSearchParams(location.search);
    params.set("view", section);
    if (section !== "incidents") params.delete("investigation");
    const nextUrl = `${location.pathname}?${params.toString()}`;
    window.history.replaceState(null, "", nextUrl);
  }, []);

  const openInvestigation = useCallback((jobId: string) => {
    setSelectedJob(jobId);
    setNav("incidents");
    const params = new URLSearchParams(location.search);
    params.set("view", "incidents");
    params.set("investigation", jobId);
    window.history.replaceState(null, "", `${location.pathname}?${params.toString()}`);
  }, []);

  const topStatusTone =
    platform?.status === "healthy"
      ? "ok"
      : platform?.status === "stale"
        ? "warn"
        : platform
          ? "error"
          : "neutral";

  return (
    <div className="min-h-screen bg-[#090d14] text-slate-100 lg:flex">
      {/* Persistent Desktop Sidebar */}
      <aside className="hidden lg:flex lg:w-60 lg:shrink-0 lg:flex-col lg:border-r lg:border-slate-800/90 lg:bg-[#0c111b]">
        <div className="flex items-center gap-2.5 border-b border-slate-800/90 px-5 py-4">
          <span
            className="flex h-8 w-8 items-center justify-center rounded-lg border border-sky-500/40 bg-sky-500/15 text-sky-300"
            aria-hidden="true"
          >
            {Icons.shield}
          </span>
          <div className="min-w-0">
            <h1 className="text-sm font-bold tracking-wider text-slate-50">
              CUSTODIAN
            </h1>
            <p className="truncate text-[10px] text-slate-400">
              Incident Intelligence · Read-only
            </p>
          </div>
        </div>

        <nav
          aria-label="Primary navigation"
          className="flex-1 space-y-1 px-3 py-4"
        >
          {NAV_ITEMS.map((item) => {
            const active = nav === item.id;
            return (
              <button
                key={item.id}
                type="button"
                aria-current={active ? "page" : undefined}
                onClick={() => navigate(item.id)}
                className={cn(
                  "flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition focus-visible:outline-2 focus-visible:outline-sky-400",
                  active
                    ? "bg-sky-500/15 text-sky-200 border border-sky-500/30"
                    : "border border-transparent text-slate-400 hover:bg-slate-800/60 hover:text-slate-100",
                )}
              >
                {item.icon}
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="space-y-2 border-t border-slate-800/90 p-4 text-[11px] text-slate-400">
          <div className="flex items-center justify-between">
            <span>Target</span>
            <span className="font-medium text-slate-200">LogiFlow</span>
          </div>
          <div className="flex items-center justify-between">
            <span>Source Access</span>
            <span className="text-emerald-300">SELECT-only</span>
          </div>
          <div className="flex items-center justify-between">
            <span>Auto AI Dispatch</span>
            <span className="text-amber-200">OFF</span>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top Utility Header */}
        <header className="sticky top-0 z-30 border-b border-slate-800/90 bg-[#090d14]/95 backdrop-blur">
          <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
            {/* Mobile Brand */}
            <div className="flex items-center gap-2 lg:hidden">
              <span className="flex h-7 w-7 items-center justify-center rounded-md border border-sky-500/40 bg-sky-500/15 text-sky-300">
                {Icons.shield}
              </span>
              <div>
                <h1 className="text-sm font-bold tracking-wider text-slate-50">
                  CUSTODIAN
                </h1>
                <p className="text-[10px] text-slate-400">Read-only</p>
              </div>
            </div>

            {/* Live status pills */}
            <div className="hidden flex-wrap items-center gap-2 lg:flex">
              <Badge tone={topStatusTone}>
                <StatusDot
                  tone={topStatusTone}
                  pulse={platform?.status === "healthy"}
                />
                LogiFlow: {platform?.status ?? (conn.kind === "loading" ? "checking" : "unavailable")}
              </Badge>
              {conn.kind === "connected" && (
                <Badge tone={conn.ready.status === "ready" ? "ok" : "warn"}>
                  API: {conn.ready.status === "ready" ? "Ready" : "Degraded"}
                </Badge>
              )}
              <Badge tone="neutral">Auto-AI: OFF</Badge>
            </div>

            <div className="flex items-center gap-2">
              <Button
                size="sm"
                onClick={() => void loadStatus()}
                disabled={conn.kind === "loading"}
              >
                {Icons.refresh}
                {conn.kind === "loading" ? "Checking…" : "Refresh status"}
              </Button>
            </div>
          </div>

          {/* Responsive Mobile/Tablet Nav Tabs */}
          <nav
            aria-label="Mobile navigation"
            className="flex gap-1 overflow-x-auto border-t border-slate-800/70 px-3 py-2 lg:hidden"
          >
            {NAV_ITEMS.map((item) => {
              const active = nav === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  aria-current={active ? "page" : undefined}
                  onClick={() => navigate(item.id)}
                  className={cn(
                    "inline-flex shrink-0 items-center gap-1.5 rounded-md px-2.5 py-1.5 text-xs font-medium transition",
                    active
                      ? "bg-sky-500/20 text-sky-200"
                      : "text-slate-400 hover:bg-slate-800/60 hover:text-slate-100",
                  )}
                >
                  {item.icon}
                  <span>{item.label}</span>
                </button>
              );
            })}
          </nav>
        </header>

        <main className="mx-auto w-full max-w-[1440px] flex-1 px-4 py-6 sm:px-6">
          {conn.kind === "loading" && (
            <LoadingBlock label="Checking backend health and readiness endpoints…" />
          )}

          {conn.kind === "unavailable" && (
            <div
              role="alert"
              className="rounded-xl border border-rose-800/60 bg-rose-950/35 p-5 text-sm text-rose-200"
            >
              <div className="flex items-center gap-2">
                <Badge tone="error">Unavailable</Badge>
                <span className="font-semibold">Backend API Unreachable</span>
              </div>
              <p className="mt-2">{conn.message}</p>
              {conn.requestId && (
                <p className="mt-1 font-mono text-xs text-slate-400">
                  Request ID: {conn.requestId}
                </p>
              )}
            </div>
          )}

          {conn.kind === "connected" && (
            <>
              {nav === "overview" && (
                <OverviewSection
                  health={conn.health}
                  ready={conn.ready}
                  platform={platform}
                  platformError={platformError}
                  incidents={incidents}
                  onNavigate={navigate}
                  onOpenInvestigation={openInvestigation}
                />
              )}
              {nav === "monitoring" && <LiveMonitoringSection />}
              {nav === "incidents" && (
                <IncidentsSection
                  selectedJobId={selectedJob}
                  onSelectJob={setSelectedJob}
                  initialIncidents={incidents}
                />
              )}
              {nav === "sources" && <DataSourcesSection />}
              {nav === "demo" && (
                <DemoLabSection
                  onNavigate={navigate}
                  onOpenInvestigation={openInvestigation}
                />
              )}
            </>
          )}
        </main>

        <footer className="border-t border-slate-800/70 px-4 py-3 text-[11px] text-slate-500 sm:px-6">
          Synthetic LogiFlow observations (no proprietary FedEx or customer
          data). Captured investigations retain their original provenance,
          policies, and immutable assessments. Level 1 read-only advisory.
        </footer>
      </div>
    </div>
  );
}
