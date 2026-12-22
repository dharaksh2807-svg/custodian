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
import { formatAgeSeconds } from "../lib/format";
import { OverviewSection } from "../features/overview/OverviewSection";
import { LiveMonitoringSection } from "../features/monitoring/LiveMonitoringSection";
import { IncidentsSection } from "../features/incidents/IncidentsSection";
import { DataSourcesSection } from "../features/sources/DataSourcesSection";
import { DemoLabSection } from "../features/demo/DemoLabSection";
import {
  Button,
  Icons,
  LoadingRow,
  Notice,
  StatusMark,
  cn,
  type Tone,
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

const NAV_LABELS: Record<NavSection, string> = {
  overview: "Overview",
  monitoring: "Live Monitoring",
  incidents: "Incidents",
  sources: "Data Sources",
  demo: "Demo Lab",
};

function readRoute(): { nav: NavSection; jobId: string | null } {
  const params = new URLSearchParams(location.search);
  const inv = params.get("investigation");
  const validJob = inv && /^[a-f0-9-]{36}$/i.test(inv) ? inv : null;
  if (validJob) return { nav: "incidents", jobId: validJob };
  const view = params.get("view");
  if (
    view === "overview" ||
    view === "monitoring" ||
    view === "incidents" ||
    view === "sources" ||
    view === "demo"
  ) {
    return { nav: view, jobId: null };
  }
  return { nav: "overview", jobId: null };
}

export function App() {
  const [conn, setConn] = useState<ConnectionState>({ kind: "loading" });
  const [nav, setNav] = useState<NavSection>(() => readRoute().nav);
  const [selectedJob, setSelectedJob] = useState<string | null>(
    () => readRoute().jobId,
  );
  const [platform, setPlatform] = useState<PlatformResponse | null>(null);
  const [platformError, setPlatformError] = useState<string | null>(null);
  const [incidents, setIncidents] = useState<IncidentItem[] | null>(null);

  // Support browser back/forward navigation cleanly.
  useEffect(() => {
    const onPop = () => {
      const next = readRoute();
      setNav(next.nav);
      setSelectedJob(next.jobId);
    };
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, []);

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
    if (nextUrl !== `${location.pathname}${location.search}`) {
      window.history.pushState(null, "", nextUrl);
    }
  }, []);

  const selectInvestigation = useCallback(
    (jobId: string | null, switchSection = false) => {
      setSelectedJob(jobId);
      if (switchSection) setNav("incidents");
      const params = new URLSearchParams(location.search);
      params.set("view", switchSection ? "incidents" : nav);
      if (jobId) params.set("investigation", jobId);
      else params.delete("investigation");
      const nextUrl = `${location.pathname}?${params.toString()}`;
      if (nextUrl !== `${location.pathname}${location.search}`) {
        window.history.pushState(null, "", nextUrl);
      }
    },
    [nav],
  );

  const openInvestigation = useCallback(
    (jobId: string) => selectInvestigation(jobId, true),
    [selectInvestigation],
  );

  const liveTone: Tone = !platform
    ? conn.kind === "loading"
      ? "neutral"
      : "error"
    : platform.status === "healthy"
      ? "ok"
      : platform.status === "stale"
        ? "warn"
        : "error";

  const liveLabel =
    platform?.status === "healthy"
      ? "Healthy"
      : platform?.status === "stale"
        ? "Stale"
        : platform
          ? "Degraded"
          : conn.kind === "loading"
            ? "Checking"
            : "Unavailable";

  return (
    <div className="min-h-screen bg-[#F5F7F9] text-[#17212B]">
      {/* Desktop Deep-Graphite Sidebar — fixed to viewport so it never scrolls with page content */}
      <aside className="hidden lg:fixed lg:inset-y-0 lg:left-0 lg:z-40 lg:flex lg:w-[228px] lg:flex-col lg:bg-[#111820] lg:text-[#F1F5F9]">
        <div className="flex h-[56px] items-center gap-2.5 border-b border-[#1E2A36] px-4">
          {Icons.brand}
          <div className="min-w-0 leading-tight">
            <h1 className="text-[13.5px] font-semibold tracking-[0.06em] text-white">
              CUSTODIAN
            </h1>
            <p className="truncate text-[10.5px] text-[#8FA0B2]">
              Incident Intelligence
            </p>
          </div>
        </div>

        <nav
          aria-label="Primary navigation"
          className="flex-1 overflow-y-auto px-2.5 py-4 space-y-0.5"
        >
          <p className="px-2.5 pb-1.5 text-[10px] font-semibold uppercase tracking-[0.08em] text-[#8FA0B2]">
            Workspace
          </p>
          {NAV_ITEMS.slice(0, 3).map((item) => {
            const active = nav === item.id;
            return (
              <button
                key={item.id}
                type="button"
                aria-current={active ? "page" : undefined}
                onClick={() => navigate(item.id)}
                className={cn(
                  "relative flex h-9 w-full items-center gap-2.5 rounded-md px-2.5 text-[13px] font-medium transition-colors duration-150",
                  active
                    ? "bg-[#162B30] text-white"
                    : "text-[#B2C0CE] hover:bg-[#1A2430] hover:text-white",
                )}
              >
                {active && (
                  <span
                    className="absolute inset-y-1.5 left-0 w-[2.5px] rounded-r bg-[#4DD0D5]"
                    aria-hidden="true"
                  />
                )}
                <span className={active ? "text-[#4DD0D5]" : "text-[#8FA0B2]"}>
                  {item.icon}
                </span>
                <span>{item.label}</span>
              </button>
            );
          })}

          <p className="px-2.5 pb-1.5 pt-5 text-[10px] font-semibold uppercase tracking-[0.08em] text-[#8FA0B2]">
            Environment
          </p>
          {NAV_ITEMS.slice(3).map((item) => {
            const active = nav === item.id;
            return (
              <button
                key={item.id}
                type="button"
                aria-current={active ? "page" : undefined}
                onClick={() => navigate(item.id)}
                className={cn(
                  "relative flex h-9 w-full items-center gap-2.5 rounded-md px-2.5 text-[13px] font-medium transition-colors duration-150",
                  active
                    ? "bg-[#162B30] text-white"
                    : "text-[#B2C0CE] hover:bg-[#1A2430] hover:text-white",
                )}
              >
                {active && (
                  <span
                    className="absolute inset-y-1.5 left-0 w-[2.5px] rounded-r bg-[#4DD0D5]"
                    aria-hidden="true"
                  />
                )}
                <span className={active ? "text-[#4DD0D5]" : "text-[#8FA0B2]"}>
                  {item.icon}
                </span>
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="border-t border-[#1E2A36] px-4 py-3.5 text-[11px]">
          <div className="flex items-center justify-between gap-2">
            <p className="font-medium text-[#E6EDF3]">LogiFlow (Synthetic)</p>
            {conn.kind === "connected" && (
              <span className="font-mono text-[10px] text-[#8FA0B2]">
                v{conn.health.version}
              </span>
            )}
          </div>
          <p className="mt-1 flex items-center gap-1.5 text-[#6EE7B7]">
            {Icons.lock}
            <span>Read-only · SELECT only</span>
          </p>
          {conn.kind === "connected" && (
            <p className="mt-1.5 flex items-center gap-1.5 text-[10.5px] text-[#8FA0B2]">
              <span
                className={cn(
                  "h-1.5 w-1.5 rounded-full",
                  conn.ready.status === "ready" ? "bg-[#34D399]" : "bg-[#FBBF24]",
                )}
                aria-hidden="true"
              />
              <span>
                API {conn.ready.status} · {conn.ready.provider_mode} mode
              </span>
            </p>
          )}
        </div>
      </aside>

      {/* Main Column */}
      <div className="flex min-h-screen min-w-0 flex-1 flex-col bg-[#F5F7F9] lg:pl-[228px]">
        {/* Crisp Sticky Top Bar */}
        <header className="sticky top-0 z-30 border-b border-[#DDE3EA] bg-white/95 backdrop-blur-sm">
          <div className="flex h-[52px] items-center justify-between gap-3 px-4 sm:px-6 lg:px-7">
            {/* Left: Mobile Brand or Desktop Breadcrumb */}
            <div className="flex min-w-0 items-center gap-2.5">
              <div className="flex items-center gap-2 lg:hidden">
                {Icons.brand}
                <h1 className="text-[13.5px] font-semibold tracking-[0.05em] text-[#17212B]">
                  CUSTODIAN
                </h1>
              </div>
              <div className="hidden items-center gap-2 text-[13px] lg:flex">
                <span className="font-medium text-[#576675]">LogiFlow</span>
                <span className="text-[#C5CED8]" aria-hidden="true">/</span>
                <span className="font-semibold text-[#17212B]">
                  {NAV_LABELS[nav]}
                </span>
                <span className="ml-1 rounded border border-[#DDE3EA] bg-[#F4F6F8] px-1.5 py-0.5 text-[10px] font-medium text-[#576675]">
                  Synthetic
                </span>
              </div>
            </div>

            {/* Right: Runtime Status & Refresh */}
            <div className="flex items-center gap-2.5">
              <div className="hidden items-center gap-2.5 rounded-md border border-[#E6EBF0] bg-[#F8FAFB] px-2.5 py-1 text-[11.5px] text-[#576675] sm:flex">
                <StatusMark tone={liveTone}>{liveLabel}</StatusMark>
                {platform?.freshness_seconds !== undefined && (
                  <>
                    <span className="text-[#CFD7E0]" aria-hidden="true">·</span>
                    <span className="tabular-nums text-[#455464]">
                      {formatAgeSeconds(platform.freshness_seconds)}
                    </span>
                  </>
                )}
                {conn.kind === "connected" && (
                  <>
                    <span className="text-[#CFD7E0]" aria-hidden="true">·</span>
                    <span
                      className={cn(
                        "font-medium",
                        conn.ready.provider_mode === "mock"
                          ? "text-[#8A4B08]"
                          : "text-[#0F6A6E]",
                      )}
                    >
                      {conn.ready.provider_mode === "mock" ? "Mock AI" : "Live AI"}
                    </span>
                  </>
                )}
              </div>
              <Button
                size="sm"
                onClick={() => void loadStatus()}
                disabled={conn.kind === "loading"}
              >
                {Icons.refresh}
                <span className="hidden sm:inline">
                  {conn.kind === "loading" ? "Checking…" : "Refresh status"}
                </span>
              </Button>
            </div>
          </div>

          {/* Mobile / Tablet Underline Navigation */}
          <nav
            aria-label="Mobile navigation"
            className="flex gap-1 overflow-x-auto border-t border-[#E6EBF0] bg-white px-3 lg:hidden"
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
                    "inline-flex h-9 shrink-0 items-center gap-1.5 border-b-2 px-2.5 text-xs font-medium whitespace-nowrap transition-colors",
                    active
                      ? "border-[#0F6A6E] text-[#0F6A6E]"
                      : "border-transparent text-[#576675] hover:text-[#17212B]",
                  )}
                >
                  {item.label}
                </button>
              );
            })}
          </nav>
        </header>

        {/* Workspace Canvas */}
        <main className="mx-auto w-full max-w-[1560px] flex-1 px-4 py-5 sm:px-6 sm:py-6 lg:px-7">
          {conn.kind === "loading" && (
            <LoadingRow label="Checking backend health and readiness endpoints…" />
          )}

          {conn.kind === "unavailable" && (
            <Notice tone="error" role="alert" title="Backend unavailable.">
              <p className="mt-1">{conn.message}</p>
              {conn.requestId && (
                <p className="mt-1 font-mono text-[11px]">
                  Request ID: {conn.requestId}
                </p>
              )}
            </Notice>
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
                  onSelectJob={(id) => selectInvestigation(id, false)}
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

        <footer className="border-t border-[#DDE3EA] bg-white/60 px-4 py-3 text-[11px] text-[#576675] sm:px-6 lg:px-7">
          <div className="mx-auto flex max-w-[1560px] flex-wrap items-center justify-between gap-2">
            <span>
              Synthetic LogiFlow environment · No proprietary FedEx or customer
              data.
            </span>
            <span>Read-only advisory · Level 1</span>
          </div>
        </footer>
      </div>
    </div>
  );
}
