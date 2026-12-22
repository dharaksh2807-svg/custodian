import type {
  CheckState,
  HealthResponse,
  IncidentItem,
  NavSection,
  PlatformResponse,
  ReadyResponse,
} from "../../types/api";
import {
  RETAINED_DEMO_RECORDS,
  formatAgeSeconds,
  formatBytes,
  formatDateTimeUtc,
  formatNumber,
  getEffectiveIncidentStatus,
  shortId,
} from "../../lib/format";
import { PipelineTopology } from "../../components/topology/PipelineTopology";
import {
  Badge,
  Button,
  Card,
  ErrorBanner,
  LoadingBlock,
  MeterBar,
  StatCard,
  StatusDot,
  type BadgeTone,
} from "../../components/ui/primitives";

function checkTone(state: CheckState): BadgeTone {
  switch (state) {
    case "ok":
      return "ok";
    case "unconfigured":
    case "unknown":
      return "warn";
    case "unavailable":
      return "error";
    default:
      return "neutral";
  }
}

export function OverviewSection({
  health,
  ready,
  platform,
  platformError,
  incidents,
  onNavigate,
  onOpenInvestigation,
}: {
  health: HealthResponse;
  ready: ReadyResponse;
  platform: PlatformResponse | null;
  platformError: string | null;
  incidents: IncidentItem[] | null;
  onNavigate: (section: NavSection) => void;
  onOpenInvestigation: (jobId: string) => void;
}) {
  const activeRunId = platform?.run_id ?? platform?.monitor?.active_run_id ?? null;
  const activeRunIncidents =
    incidents?.filter((i) => i.is_active_run === true) ?? [];
  const historicalIncidents =
    incidents?.filter((i) => i.is_active_run !== true) ?? [];

  const platformTone: BadgeTone = !platform
    ? platformError
      ? "error"
      : "neutral"
    : platform.status === "healthy"
      ? "ok"
      : platform.status === "stale"
        ? "warn"
        : "error";

  const platformLabel = !platform
    ? platformError
      ? "Unavailable"
      : "Connecting…"
    : platform.status === "healthy"
      ? "Healthy"
      : platform.status === "stale"
        ? "Stale"
        : platform.status === "empty"
          ? "Empty"
          : "Degraded";

  const t01Item = incidents?.find(
    (i) => i.investigation_id === RETAINED_DEMO_RECORDS.t01.jobId,
  );
  const t02Item = incidents?.find(
    (i) => i.investigation_id === RETAINED_DEMO_RECORDS.t02Latest.jobId,
  );

  const highlightIncidents = [t01Item, t02Item]
    .filter((item): item is IncidentItem => Boolean(item))
    .concat(
      historicalIncidents.filter(
        (i) =>
          i.investigation_id !== RETAINED_DEMO_RECORDS.t01.jobId &&
          i.investigation_id !== RETAINED_DEMO_RECORDS.t02Latest.jobId,
      ),
    )
    .slice(0, 4);

  const autoMonitorActive =
    ready.checks.source_db === "ok" && ready.checks.metadata_db === "ok";

  return (
    <div className="space-y-5">
      {/* Executive hero banner for 15-second judge comprehension */}
      <Card className="bg-gradient-to-br from-[#11192a] via-[#101622] to-[#0c121e] p-5 sm:p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-2xl">
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone="info">Monitored: LogiFlow (Synthetic)</Badge>
              <Badge tone="neutral">Read-only · Zero remediation</Badge>
              <Badge tone={ready.provider_mode === "mock" ? "warn" : "ok"}>
                Provider: {ready.provider_mode}
              </Badge>
            </div>
            <h2 className="mt-3 text-xl font-semibold tracking-tight text-slate-50 sm:text-2xl">
              Autonomous incident intelligence for live data pipelines
            </h2>
            <p className="mt-1.5 text-sm leading-6 text-slate-300">
              Custodian continuously monitors finalized 30-second{" "}
              <strong className="font-medium text-slate-100">LogiFlow</strong>{" "}
              logistics telemetry windows, detects real anomalies with
              deterministic statistics, investigates via read-only tools, and
              verifies every root-cause claim before reporting.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button
              variant="primary"
              onClick={() => onOpenInvestigation(RETAINED_DEMO_RECORDS.t01.jobId)}
            >
              Open Accepted T01 RCA
            </Button>
            <Button onClick={() => onNavigate("monitoring")}>
              Live Monitoring
            </Button>
          </div>
        </div>

        {/* 4-step workflow strip */}
        <ol
          className="mt-5 grid grid-cols-1 gap-2.5 border-t border-slate-800/80 pt-4 sm:grid-cols-4"
          aria-label="Custodian investigation workflow"
        >
          {[
            {
              step: "1. Observe",
              desc: "Read-only SQL views over 5 pipeline stages (5s poll)",
              tone: autoMonitorActive ? "ok" : "warn",
            },
            {
              step: "2. Detect",
              desc: "MAD z-score & materiality rules separate real incidents from surge",
              tone: "info",
            },
            {
              step: "3. Investigate",
              desc: "11 bounded tools gather evidence & build causal hypotheses",
              tone: "info",
            },
            {
              step: "4. Verify",
              desc: "Host checks typed operands, rivals & abstains when weak",
              tone: "ok",
            },
          ].map((item) => (
            <li
              key={item.step}
              className="rounded-lg border border-slate-800/70 bg-slate-950/40 px-3 py-2.5"
            >
              <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-100">
                <StatusDot tone={item.tone as BadgeTone} />
                {item.step}
              </div>
              <p className="mt-1 text-[11px] leading-4 text-slate-400">
                {item.desc}
              </p>
            </li>
          ))}
        </ol>
      </Card>

      {ready.provider_mode === "mock" && (
        <div
          role="note"
          className="rounded-xl border border-amber-800/50 bg-amber-950/30 px-4 py-2.5 text-xs leading-5 text-amber-200"
        >
          <strong className="font-semibold">
            Mock provider mode is active
          </strong>{" "}
          for local/test safety. Automatic external AI dispatch is{" "}
          <strong>OFF</strong>; retained live Gemini reports (such as T01 and
          T02) preserve their original recorded provenance.
        </div>
      )}

      {platformError && (
        <ErrorBanner
          message="Live LogiFlow platform observations are currently unavailable."
          detail={platformError}
        />
      )}

      {/* KPI Strip */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Active Run Health"
          value={
            <span className="inline-flex items-center gap-2">
              <StatusDot
                tone={platformTone}
                pulse={platform?.status === "healthy"}
              />
              {platformLabel}
            </span>
          }
          sublabel={
            platform?.pipeline_reconciled !== undefined
              ? `${platform.pipeline_reconciled ? "Counts reconciled" : "Reconciliation mismatch"} · Run ${shortId(activeRunId)}`
              : "Awaiting live window"
          }
          tone={platformTone}
          tooltip="Current status of the live LogiFlow pipeline run only, completely separate from historical incidents."
        />
        <StatCard
          label="Data Freshness"
          value={
            platform?.freshness_seconds !== undefined
              ? formatAgeSeconds(platform.freshness_seconds)
              : "—"
          }
          sublabel={
            platform?.latest_window
              ? `${formatNumber(platform.total_windows)} finalized 30s windows`
              : "No finalized window yet"
          }
          tone={
            platform?.freshness_seconds !== undefined &&
            platform.freshness_seconds < 90
              ? "ok"
              : "warn"
          }
          tooltip="Wall-clock seconds since the simulator committed its most recent 30-second finalized window."
        />
        <StatCard
          label="Active-Run Incidents"
          value={incidents ? String(activeRunIncidents.length) : "—"}
          sublabel={
            incidents
              ? `${historicalIncidents.length} historical retained across prior runs`
              : "Loading incident ledger…"
          }
          tone={activeRunIncidents.length === 0 ? "ok" : "warn"}
          tooltip="Incidents linked to the currently active LogiFlow run vs. historical incidents preserved from earlier test/demo runs."
        />
        <StatCard
          label="Monitoring vs. AI Dispatch"
          value={autoMonitorActive ? "Monitor ON" : "Monitor Degraded"}
          sublabel="Auto AI dispatch OFF · Read-only"
          tone={autoMonitorActive ? "info" : "warn"}
          tooltip="Automatic statistical monitoring polls every 5s. External AI investigation calls are disabled by default to protect quota."
        />
      </div>

      {/* Live Pipeline Topology */}
      <Card>
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-base font-semibold text-slate-50">
              LogiFlow pipeline topology
            </h3>
            <p className="mt-0.5 text-xs text-slate-400">
              Actual component-level observations from the latest finalized
              window
              {platform?.latest_window
                ? ` (${formatDateTimeUtc(platform.latest_window.finished_at)})`
                : ""}
              . Select a stage to inspect its role.
            </p>
          </div>
          <Button
            size="sm"
            onClick={() => onNavigate("monitoring")}
          >
            View charts
          </Button>
        </div>
        {!platform && !platformError ? (
          <LoadingBlock label="Loading live pipeline topology…" />
        ) : (
          <PipelineTopology
            components={platform?.components ?? []}
            edges={platform?.dependencies ?? []}
            onInspectMonitoring={() => onNavigate("monitoring")}
          />
        )}
      </Card>

      {/* Operational Split: Current Capacity vs Historical Incidents */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">
        <Card className="flex flex-col justify-between gap-4">
          <div>
            <div className="flex items-center justify-between gap-2">
              <h3 className="text-base font-semibold text-slate-50">
                Historical &amp; retained incidents
              </h3>
              <Button
                size="sm"
                variant="ghost"
                className="shrink-0 whitespace-nowrap"
                onClick={() => onNavigate("incidents")}
              >
                Browse all ({platform?.monitor?.total_incidents ?? incidents?.length ?? 0}) →
              </Button>
            </div>
            <p className="mt-0.5 text-xs text-slate-400">
              Separated from current live health. Original execution states and
              immutable host verifications are both preserved.
            </p>

            <ul className="mt-4 divide-y divide-slate-800/80">
              {highlightIncidents.length === 0 && (
                <li className="py-6 text-center text-xs text-slate-400">
                  {incidents === null
                    ? "Loading historical records…"
                    : "No incidents recorded yet."}
                </li>
              )}
              {highlightIncidents.map((item) => {
                const eff = getEffectiveIncidentStatus(item);
                const isT01 =
                  item.investigation_id === RETAINED_DEMO_RECORDS.t01.jobId;
                const isT02 =
                  item.investigation_id === RETAINED_DEMO_RECORDS.t02Latest.jobId;
                return (
                  <li
                    key={item.incident_id}
                    className="flex flex-wrap items-center justify-between gap-3 py-3"
                  >
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <Badge tone={eff.tone}>{eff.label}</Badge>
                        {isT01 && <Badge tone="info">Accepted T01</Badge>}
                        {isT02 && <Badge tone="warn">Latest T02 · 503</Badge>}
                        <Badge tone="neutral">
                          {item.is_active_run ? "Active run" : "Historical run"}
                        </Badge>
                      </div>
                      <p className="mt-1.5 truncate text-sm font-medium text-slate-100">
                        {item.title}
                      </p>
                      <p className="mt-0.5 text-xs text-slate-400">
                        {item.component_id} · {item.severity} severity ·{" "}
                        {item.provider_mode ?? "uninvestigated"} ·{" "}
                        {formatDateTimeUtc(item.opened_at)}
                      </p>
                    </div>
                    {item.investigation_id && (
                      <Button
                        size="sm"
                        onClick={() =>
                          onOpenInvestigation(item.investigation_id!)
                        }
                      >
                        Inspect
                      </Button>
                    )}
                  </li>
                );
              })}
            </ul>
          </div>
        </Card>

        {/* System Readiness & Capacity */}
        <Card className="space-y-5">
          <div>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-base font-semibold text-slate-50">
                Backend Connectivity
              </h3>
              <Badge tone={ready.status === "ready" ? "ok" : "warn"}>
                {ready.status === "ready" ? "Ready" : "Degraded"}
              </Badge>
            </div>
            <dl className="mt-3 grid grid-cols-1 gap-2.5 text-xs sm:grid-cols-3">
              <div className="rounded-lg border border-slate-800/80 bg-slate-950/50 p-2.5">
                <dt className="text-slate-400">API Health</dt>
                <dd className="mt-1 font-medium text-emerald-300">
                  {health.status} (v{health.version})
                </dd>
              </div>
              <div className="rounded-lg border border-slate-800/80 bg-slate-950/50 p-2.5">
                <dt className="text-slate-400">Provider Model</dt>
                <dd className="mt-1 truncate font-medium text-slate-100">
                  {ready.provider_model}
                </dd>
              </div>
              <div className="rounded-lg border border-slate-800/80 bg-slate-950/50 p-2.5">
                <dt className="text-slate-400">Daily Cap</dt>
                <dd className="mt-1 font-medium text-slate-100 tabular-nums">
                  {ready.daily_request_cap} req/day
                </dd>
              </div>
            </dl>

            <ul className="mt-3 divide-y divide-slate-800/80 rounded-lg border border-slate-800/80">
              {Object.entries(ready.checks).map(([name, status]) => (
                <li
                  key={name}
                  className="flex items-center justify-between px-3 py-2 text-xs"
                >
                  <span className="font-mono text-slate-300">{name}</span>
                  <Badge tone={checkTone(status)}>{status}</Badge>
                </li>
              ))}
            </ul>
          </div>

          {platform?.source_storage_bytes !== undefined &&
            platform.storage_ceiling_bytes !== undefined && (
              <div className="space-y-3 border-t border-slate-800/80 pt-4">
                <MeterBar
                  label="Source DB storage ceiling"
                  value={platform.source_storage_bytes}
                  max={platform.storage_ceiling_bytes}
                  display={`${formatBytes(platform.source_storage_bytes)} / ${formatBytes(platform.storage_ceiling_bytes)}`}
                  reservePct={
                    ((platform.storage_reserve_bytes ?? 0) /
                      platform.storage_ceiling_bytes) *
                    100
                  }
                  tone="info"
                />
                {platform.processed_row_count !== undefined &&
                  platform.row_ceiling !== undefined && (
                    <MeterBar
                      label="Processed source rows ceiling"
                      value={platform.processed_row_count}
                      max={platform.row_ceiling}
                      display={`${formatNumber(platform.processed_row_count)} / ${formatNumber(platform.row_ceiling)}`}
                      tone="ok"
                    />
                  )}
              </div>
            )}
        </Card>
      </div>

      {/* Capability transparency (compact collapsible so it never clutters Overview) */}
      <details className="rounded-xl border border-slate-800/90 bg-[#101622] px-5 py-3.5 text-xs">
        <summary className="cursor-pointer font-medium text-slate-300 hover:text-slate-100">
          Implemented capabilities ({ready.implemented_features.length}) &amp;
          pending qualification ({ready.pending_features.length})
        </summary>
        <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <h4 className="mb-2 font-semibold text-slate-200">
              Implemented capabilities
            </h4>
            <ul className="space-y-1 font-mono text-slate-300">
              {ready.implemented_features.map((item) => (
                <li key={item}>• {item}</li>
              ))}
            </ul>
          </div>
          <div>
            <h4 className="mb-2 font-semibold text-slate-200">
              Pending qualification
            </h4>
            <ul className="space-y-1 font-mono text-slate-400">
              {ready.pending_features.map((item) => (
                <li key={item}>○ {item}</li>
              ))}
            </ul>
          </div>
        </div>
      </details>
    </div>
  );
}
