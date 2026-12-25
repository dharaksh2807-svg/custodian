import { useCallback, useEffect, useState, type ReactNode } from "react";
import {
  ApiClientError,
  fetchDataSources,
  fetchHealth,
  fetchIncidents,
  fetchPlatform,
  fetchReadiness,
} from "../api/client";
import { RETAINED_DEMO_RECORDS } from "../lib/format";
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
import { ImportIncident } from "../features/incidents/ImportIncident";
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
  { id: "import", label: "Import Incident", icon: Icons.incidents },
  { id: "sources", label: "Data Sources", icon: Icons.sources },
  { id: "demo", label: "Demo Lab", icon: Icons.demo },
];

const NAV_LABELS: Record<NavSection, string> = {
  overview: "Overview",
  monitoring: "Live Monitoring",
  incidents: "Incidents",
  import: "Import Incident",
  sources: "Data Sources",
  demo: "Demo Lab",
};

function readRoute(): {
  nav: NavSection;
  jobId: string | null;
  detailTab: "summary" | "remediation";
} {
  const params = new URLSearchParams(location.search);
  const inv = params.get("investigation");
  const validJob = inv && /^[a-f0-9-]{36}$/i.test(inv) ? inv : null;
  const tabParam = params.get("tab");
  const detailTab = tabParam === "remediation" ? "remediation" : "summary";
  if (validJob) return { nav: "incidents", jobId: validJob, detailTab };
  const view = params.get("view");
  if (
    view === "overview" ||
    view === "monitoring" ||
    view === "incidents" ||
    view === "import" ||
    view === "sources" ||
    view === "demo"
  ) {
    return { nav: view, jobId: null, detailTab };
  }
  return { nav: "overview", jobId: null, detailTab };
}

export function App() {
  const [conn, setConn] = useState<ConnectionState>({ kind: "loading" });
  const [nav, setNav] = useState<NavSection>(() => readRoute().nav);
  const [selectedJob, setSelectedJob] = useState<string | null>(
    () => readRoute().jobId,
  );
  const [detailTab, setDetailTab] = useState<"summary" | "remediation">(
    () => readRoute().detailTab,
  );
  const [operatorAuthConfigured, setOperatorAuthConfigured] = useState<boolean | null>(null);
  const [platform, setPlatform] = useState<PlatformResponse | null>(null);
  const [platformError, setPlatformError] = useState<string | null>(null);
  const [incidents, setIncidents] = useState<IncidentItem[] | null>(null);

  // Support browser back/forward navigation cleanly.
  useEffect(() => {
    const onPop = () => {
      const next = readRoute();
      setNav(next.nav);
      setSelectedJob(next.jobId);
      setDetailTab(next.detailTab);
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

    void fetchDataSources(controller.signal)
      .then((res) => {
        if (!controller.signal.aborted) {
          setOperatorAuthConfigured(
            typeof res.runtime_policy?.operator_decision_auth_configured === "boolean"
              ? res.runtime_policy.operator_decision_auth_configured
              : null,
          );
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) setOperatorAuthConfigured(null);
      });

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
    (
      jobId: string | null,
      switchSection = false,
      targetTab: "summary" | "remediation" = "summary",
    ) => {
      setSelectedJob(jobId);
      setDetailTab(targetTab);
      if (switchSection) setNav("incidents");
      const params = new URLSearchParams(location.search);
      params.set("view", switchSection ? "incidents" : nav);
      if (jobId) params.set("investigation", jobId);
      else params.delete("investigation");
      if (targetTab === "remediation" && jobId) params.set("tab", "remediation");
      else params.delete("tab");
      const nextUrl = `${location.pathname}?${params.toString()}`;
      if (nextUrl !== `${location.pathname}${location.search}`) {
        window.history.pushState(null, "", nextUrl);
      }
    },
    [nav],
  );

  const openInvestigation = useCallback(
    (jobId: string, tab: "summary" | "remediation" = "summary") =>
      selectInvestigation(jobId, true, tab),
    [selectInvestigation],
  );

  const liveTone: Tone = !platform
    ? conn.kind === "loading" || (conn.kind === "connected" && !platformError)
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
          : conn.kind === "loading" || (conn.kind === "connected" && !platformError)
            ? "Checking"
            : "Unavailable";

  return (
    <div className="min-h-screen bg-[#F5F7F9] text-[#17212B]">
      {/* Desktop Architectural Stone Sidebar — fixed to viewport so it never scrolls with page content */}
      <aside className="hidden lg:fixed lg:inset-y-0 lg:left-0 lg:z-40 lg:flex lg:w-[228px] lg:flex-col lg:border-r lg:border-[#D8DFE6] lg:bg-[#ECEFF2] lg:text-[#141E26]">
        <div className="flex h-[56px] items-center gap-2.5 border-b border-[#D8DFE6] px-4">
          {Icons.brand}
          <div className="min-w-0 leading-tight">
            <h1 className="text-[13.5px] font-semibold tracking-[0.05em] text-[#141E26]">
              CUSTODIAN
            </h1>
            <p className="truncate text-[11px] text-[#516070]">
              Incident Intelligence
            </p>
          </div>
        </div>

        <nav
          aria-label="Primary navigation"
          className="flex-1 overflow-y-auto px-2.5 py-4 space-y-0.5"
        >
          <p className="px-2.5 pb-1.5 text-[11px] font-medium text-[#516070]">
            Workspace
          </p>
          {NAV_ITEMS.slice(0, 4).map((item) => {
            const active = nav === item.id;
            return (
              <button
                key={item.id}
                type="button"
                aria-current={active ? "page" : undefined}
                onClick={() => navigate(item.id)}
                className={cn(
                  "flex h-9 w-full items-center gap-2.5 rounded-md px-2.5 text-[13.5px] font-medium transition-colors duration-150",
                  active
                    ? "bg-white text-[#141E26] shadow-[0_1px_2px_rgba(16,24,40,0.06)] ring-1 ring-[#D4DCE4]"
                    : "text-[#435262] hover:bg-[#E2E7EC] hover:text-[#141E26]",
                )}
              >
                <span className={active ? "text-[#0F6A6E]" : "text-[#5D6D7D]"}>
                  {item.icon}
                </span>
                <span>{item.label}</span>
              </button>
            );
          })}

          <p className="px-2.5 pb-1.5 pt-5 text-[11px] font-medium text-[#516070]">
            Environment
          </p>
          {NAV_ITEMS.slice(4).map((item) => {
            const active = nav === item.id;
            return (
              <button
                key={item.id}
                type="button"
                aria-current={active ? "page" : undefined}
                onClick={() => navigate(item.id)}
                className={cn(
                  "flex h-9 w-full items-center gap-2.5 rounded-md px-2.5 text-[13.5px] font-medium transition-colors duration-150",
                  active
                    ? "bg-white text-[#141E26] shadow-[0_1px_2px_rgba(16,24,40,0.06)] ring-1 ring-[#D4DCE4]"
                    : "text-[#435262] hover:bg-[#E2E7EC] hover:text-[#141E26]",
                )}
              >
                <span className={active ? "text-[#0F6A6E]" : "text-[#5D6D7D]"}>
                  {item.icon}
                </span>
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="border-t border-[#D8DFE6] px-4 py-3.5 text-[12px]">
          <div className="flex items-center justify-between gap-2">
            <p className="font-medium text-[#141E26]">LogiFlow (Synthetic)</p>
            {conn.kind === "connected" && (
              <span className="font-mono text-[11px] text-[#516070]">
                v{conn.health.version}
              </span>
            )}
          </div>
          <p className="mt-1 flex items-center gap-1.5 text-[#15633A]">
            {Icons.lock}
            <span>Read-only · SELECT only</span>
          </p>
          {conn.kind === "connected" && (
            <p className="mt-1.5 flex items-center gap-1.5 text-[11.5px] text-[#516070]">
              <span
                className={cn(
                  "h-1.5 w-1.5 rounded-full",
                  conn.ready.status === "ready" ? "bg-[#168449]" : "bg-[#C46E12]",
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
      <div className="flex min-h-screen min-w-0 flex-1 flex-col bg-[#F6F8F9] lg:pl-[228px]">
        {/* Crisp Sticky Top Bar */}
        <header className="sticky top-0 z-30 border-b border-[#E0E6EC] bg-white/95 backdrop-blur-sm">
          <div className="flex h-[56px] items-center justify-between gap-4 px-5 sm:px-8 lg:px-10">
            {/* Left: Mobile Brand or Desktop Breadcrumb */}
            <div className="flex min-w-0 items-center gap-2.5">
              <div className="flex items-center gap-2 lg:hidden">
                {Icons.brand}
                <h1 className="text-[14px] font-semibold tracking-[0.05em] text-[#141E26]">
                  CUSTODIAN
                </h1>
              </div>
              <div className="hidden items-center gap-2 text-[14px] lg:flex">
                <span className="text-[#5A6A79]">LogiFlow</span>
                <span className="text-[#C8D2DC]" aria-hidden="true">/</span>
                <span className="font-semibold text-[#141E26]">
                  {NAV_LABELS[nav]}
                </span>
              </div>
            </div>

            {/* Right: Quiet Runtime Status & Refresh */}
            <div className="flex items-center gap-3">
              <div className="hidden items-center gap-2.5 text-[13px] text-[#5A6A79] sm:flex">
                <StatusMark tone={liveTone} className="text-[13px]">
                  {liveLabel}
                </StatusMark>
                {platform?.freshness_seconds !== undefined && (
                  <span className="tabular-nums text-[#5A6A79]">
                    {formatAgeSeconds(platform.freshness_seconds)}
                  </span>
                )}
                {conn.kind === "connected" && (
                  <span
                    className={cn(
                      "rounded px-2 py-0.5 text-[12px] font-medium",
                      conn.ready.provider_mode === "mock"
                        ? "bg-[#FFF9EE] text-[#8A4B08]"
                        : "bg-[#ECF6F6] text-[#0F6A6E]",
                    )}
                  >
                    {nav === "import" ? "Deterministic verification" : conn.ready.provider_mode === "mock" ? "Mock AI" : "Live AI"}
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
            className="flex gap-2 overflow-x-auto border-t border-[#EAEEF2] bg-white px-4 lg:hidden"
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
                    "inline-flex h-10 shrink-0 items-center gap-1.5 border-b-2 px-2 text-[13px] font-medium whitespace-nowrap transition-colors",
                    active
                      ? "border-[#0F6A6E] text-[#0F6A6E]"
                      : "border-transparent text-[#5A6A79] hover:text-[#141E26]",
                  )}
                >
                  {item.label}
                </button>
              );
            })}
          </nav>
        </header>

        {/* Airy Workspace Canvas */}
        <main className="mx-auto w-full max-w-[1480px] flex-1 px-5 py-7 sm:px-8 sm:py-8 lg:px-10">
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
                  initialDetailTab={detailTab}
                  providerMode={conn.ready.provider_mode}
                  operatorAuthConfigured={operatorAuthConfigured}
                />
              )}
              {nav === "import" && (
                <ImportIncident
                  onOpenRetainedShowcase={() =>
                    openInvestigation(
                      RETAINED_DEMO_RECORDS.t01.jobId,
                      "remediation",
                    )
                  }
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

        <footer className="border-t border-[#E0E6EC] px-5 py-4 text-[12px] text-[#5A6A79] sm:px-8 lg:px-10">
          <div className="mx-auto flex max-w-[1480px] flex-wrap items-center justify-between gap-2">
            <span>
              Synthetic LogiFlow environment · No proprietary FedEx or customer
              data.
            </span>
            <span>Read-only advisory · Level 2 approval workflow (not_applied)</span>
          </div>
        </footer>
      </div>
    </div>
  );
}
