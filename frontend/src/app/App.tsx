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

  return (
    <div className="min-h-screen bg-white text-[#111318] lg:flex">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:sticky lg:top-0 lg:flex lg:h-screen lg:w-[220px] lg:shrink-0 lg:flex-col lg:border-r lg:border-[#E3E6EA] lg:bg-[#F7F8F9]">
        <div className="flex h-12 items-center gap-2.5 border-b border-[#E3E6EA] px-4">
          {Icons.brand}
          <div className="min-w-0 leading-tight">
            <h1 className="text-[13px] font-semibold tracking-[0.04em] text-[#111318]">
              CUSTODIAN
            </h1>
            <p className="truncate text-[10px] text-[#5D6673]">
              Incident intelligence
            </p>
          </div>
        </div>

        <nav
          aria-label="Primary navigation"
          className="flex-1 px-2.5 py-3 space-y-0.5"
        >
          <p className="px-2.5 pb-1.5 text-[10px] font-medium uppercase tracking-[0.06em] text-[#5D6673]">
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
                  "flex h-8 w-full items-center gap-2.5 rounded-md px-2.5 text-[13px] font-medium transition-colors duration-150",
                  active
                    ? "bg-white text-[#0F6A6E] shadow-[0_1px_2px_rgba(16,24,40,0.06)] ring-1 ring-[#E3E6EA]"
                    : "text-[#434B56] hover:bg-[#ECEFF2] hover:text-[#111318]",
                )}
              >
                <span className={active ? "text-[#0F6A6E]" : "text-[#5D6673]"}>
                  {item.icon}
                </span>
                <span>{item.label}</span>
              </button>
            );
          })}

          <p className="px-2.5 pb-1.5 pt-4 text-[10px] font-medium uppercase tracking-[0.06em] text-[#5D6673]">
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
                  "flex h-8 w-full items-center gap-2.5 rounded-md px-2.5 text-[13px] font-medium transition-colors duration-150",
                  active
                    ? "bg-white text-[#0F6A6E] shadow-[0_1px_2px_rgba(16,24,40,0.06)] ring-1 ring-[#E3E6EA]"
                    : "text-[#434B56] hover:bg-[#ECEFF2] hover:text-[#111318]",
                )}
              >
                <span className={active ? "text-[#0F6A6E]" : "text-[#5D6673]"}>
                  {item.icon}
                </span>
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="border-t border-[#E3E6EA] px-4 py-3 text-[11px] text-[#5D6673]">
          <p className="font-medium text-[#111318]">LogiFlow (Synthetic)</p>
          <p className="mt-0.5 flex items-center gap-1 text-[#166534]">
            {Icons.lock}
            <span>Read-only · SELECT only</span>
          </p>
        </div>
      </aside>

      {/* Main Column */}
      <div className="flex min-w-0 flex-1 flex-col bg-white">
        {/* Slim Sticky Top Bar */}
        <header className="sticky top-0 z-30 border-b border-[#E3E6EA] bg-white/95 backdrop-blur-sm">
          <div className="flex h-12 items-center justify-between gap-3 px-4 sm:px-6">
            {/* Left: Mobile Brand or Desktop Breadcrumb */}
            <div className="flex min-w-0 items-center gap-2">
              <div className="flex items-center gap-2 lg:hidden">
                {Icons.brand}
                <h1 className="text-[13px] font-semibold tracking-[0.04em] text-[#111318]">
                  CUSTODIAN
                </h1>
              </div>
              <div className="hidden items-center gap-1.5 text-[12px] lg:flex">
                <span className="text-[#5D6673]">LogiFlow</span>
                <span className="text-[#B8C0CA]" aria-hidden="true">/</span>
                <span className="font-medium text-[#111318]">
                  {NAV_LABELS[nav]}
                </span>
              </div>
            </div>

            {/* Right: Quiet Live Status + Refresh */}
            <div className="flex items-center gap-3">
              <div className="hidden items-center gap-3 text-[11px] text-[#5D6673] sm:flex">
                <StatusMark tone={liveTone}>
                  {platform?.status === "healthy"
                    ? "Healthy"
                    : platform?.status === "stale"
                      ? "Stale"
                      : platform
                        ? "Degraded"
                        : conn.kind === "loading"
                          ? "Checking"
                          : "Unavailable"}
                </StatusMark>
                {platform?.freshness_seconds !== undefined && (
                  <span className="tabular-nums">
                    {formatAgeSeconds(platform.freshness_seconds)}
                  </span>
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
            className="flex gap-1 overflow-x-auto border-t border-[#ECEFF2] px-3 lg:hidden"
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
                      : "border-transparent text-[#5D6673] hover:text-[#111318]",
                  )}
                >
                  {item.label}
                </button>
              );
            })}
          </nav>
        </header>

        {/* Workspace Canvas */}
        <main className="mx-auto w-full max-w-[1440px] flex-1 px-4 py-5 sm:px-6 sm:py-6">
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

        <footer className="border-t border-[#ECEFF2] px-4 py-3 text-[11px] text-[#5D6673] sm:px-6">
          <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-2">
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
