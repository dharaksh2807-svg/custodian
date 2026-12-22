import { useEffect, useState } from "react";
import { fetchPlatformHistory } from "../../api/client";
import type {
  CheckState,
  HealthResponse,
  IncidentItem,
  NavSection,
  PlatformHistoryResponse,
  PlatformResponse,
  ReadyResponse,
} from "../../types/api";
import {
  METRIC_DESCRIPTIONS,
  RETAINED_DEMO_RECORDS,
  formatAgeSeconds,
  formatBucketHm,
  formatBytes,
  formatDateShort,
  formatDateTimeUtc,
  formatNumber,
  getEffectiveIncidentStatus,
  humanIncidentTitle,
  shortId,
} from "../../lib/format";
import { TimeSeriesChart } from "../../components/charts/TimeSeriesChart";
import { PipelineTopology } from "../../components/topology/PipelineTopology";
import {
  Button,
  CapacityBar,
  InfoTooltip,
  LoadingRow,
  Notice,
  PageTitle,
  Panel,
  SeverityMark,
  StatusMark,
  Tag,
  type Tone,
} from "../../components/ui/primitives";

function checkTone(state: CheckState): Tone {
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
  const [miniHistory, setMiniHistory] = useState<PlatformHistoryResponse | null>(
    null,
  );

  useEffect(() => {
    const controller = new AbortController();
    void fetchPlatformHistory(24, controller.signal)
      .then((res) => {
        if (!controller.signal.aborted) setMiniHistory(res);
      })
      .catch(() => {
        /* Overview still renders cleanly if history is unavailable */
      });
    return () => controller.abort();
  }, []);

  const activeRunId = platform?.run_id ?? platform?.monitor?.active_run_id ?? null;
  const activeRunIncidents =
    incidents?.filter((i) => i.is_active_run === true) ?? [];
  const historicalIncidents =
    incidents?.filter((i) => i.is_active_run !== true) ?? [];

  const latestWindowMetric = platform?.metrics?.[0] as Record<string, unknown> | undefined;
  const latestIn =
    typeof latestWindowMetric?.raw_count === "number"
      ? latestWindowMetric.raw_count
      : null;
  const latestOut =
    typeof latestWindowMetric?.emitted === "number"
      ? latestWindowMetric.emitted
      : null;
  const latestRej =
    typeof latestWindowMetric?.rejected === "number"
      ? latestWindowMetric.rejected
      : null;

  const platformTone: Tone = !platform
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
      : "Checking"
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
  const keyIncidents = [t01Item, t02Item]
    .filter((item): item is IncidentItem => Boolean(item))
    .concat(
      historicalIncidents.filter(
        (i) =>
          i.investigation_id !== RETAINED_DEMO_RECORDS.t01.jobId &&
          i.investigation_id !== RETAINED_DEMO_RECORDS.t02Latest.jobId,
      ),
    )
    .slice(0, 5);

  const trendWindows = miniHistory?.windows ?? [];
  const trendLabels = trendWindows.map((w) => formatBucketHm(w.bucket_start));
  const autoMonitorOk =
    ready.checks.source_db === "ok" && ready.checks.metadata_db === "ok";

  return (
    <div className="space-y-6">
      <PageTitle
        title="Overview"
        description={
          <>
            Operational health for{" "}
            <strong className="font-medium text-[#111318]">
              LogiFlow (synthetic logistics telemetry)
            </strong>
            {activeRunId ? (
              <>
                {" "}
                · Run <code className="font-mono text-[12px] text-[#434B56]">{shortId(activeRunId)}</code>
              </>
            ) : null}{" "}
            · 30-second finalized windows
          </>
        }
        actions={
          <>
            <Button
              size="sm"
              onClick={() => onNavigate("monitoring")}
            >
              Live Monitoring
            </Button>
            <Button
              size="sm"
              variant="primary"
              onClick={() =>
                onOpenInvestigation(RETAINED_DEMO_RECORDS.t01.jobId)
              }
            >
              Accepted T01 RCA
            </Button>
          </>
        }
      />

      {ready.provider_mode === "mock" && (
        <Notice tone="warn" role="note" title="Mock provider mode is active.">
          External AI dispatch is disabled for local/test safety. Retained live
          Gemini records (T01 and T02) preserve their original recorded
          provenance and immutable assessments.
        </Notice>
      )}

      {platformError && (
        <Notice tone="error" role="alert" title="Source observations unavailable.">
          {platformError}
        </Notice>
      )}

      {/* Unified hairline-divided operational summary strip (no nested card soup) */}
      <Panel className="overflow-hidden">
        <dl className="grid grid-cols-1 divide-y divide-[#ECEFF2] sm:grid-cols-2 sm:divide-y-0 lg:grid-cols-5 lg:divide-x">
          <div className="px-4 py-3.5 sm:border-b sm:border-[#ECEFF2] lg:border-b-0">
            <dt className="flex items-center justify-between text-[11px] font-medium text-[#5D6673]">
              <span>Active run health</span>
              <InfoTooltip
                text="Current health of the live LogiFlow pipeline run only, separate from historical incidents."
                label="About active run health"
              />
            </dt>
            <dd className="mt-1.5 flex items-center gap-2 text-[17px] font-semibold tracking-tight text-[#111318]">
              <StatusMark tone={platformTone} className="text-[17px] font-semibold">
                {platformLabel}
              </StatusMark>
            </dd>
            <p className="mt-0.5 text-[11px] text-[#5D6673]">
              {platform?.pipeline_reconciled !== undefined
                ? platform.pipeline_reconciled
                  ? "Window counts reconciled"
                  : "Reconciliation mismatch"
                : "Awaiting live window"}
            </p>
          </div>

          <div className="px-4 py-3.5 sm:border-b sm:border-l sm:border-[#ECEFF2] lg:border-b-0 lg:border-l-0">
            <dt className="flex items-center justify-between text-[11px] font-medium text-[#5D6673]">
              <span>Data freshness</span>
              <InfoTooltip
                text={METRIC_DESCRIPTIONS.wall_lag}
                label="About data freshness"
              />
            </dt>
            <dd className="mt-1.5 text-[17px] font-semibold tracking-tight text-[#111318] tabular-nums">
              {platform?.freshness_seconds !== undefined
                ? formatAgeSeconds(platform.freshness_seconds)
                : "—"}
            </dd>
            <p className="mt-0.5 text-[11px] text-[#5D6673] tabular-nums">
              {platform?.total_windows
                ? `${formatNumber(platform.total_windows)} finalized windows`
                : "No finalized windows"}
            </p>
          </div>

          <div className="px-4 py-3.5">
            <dt className="flex items-center justify-between text-[11px] font-medium text-[#5D6673]">
              <span>Throughput (30s)</span>
              <InfoTooltip
                text={METRIC_DESCRIPTIONS.output_count}
                label="About throughput"
              />
            </dt>
            <dd className="mt-1.5 text-[17px] font-semibold tracking-tight text-[#111318] tabular-nums">
              {latestIn !== null && latestOut !== null
                ? `${latestIn} → ${latestOut}`
                : "—"}
            </dd>
            <p className="mt-0.5 text-[11px] text-[#5D6673] tabular-nums">
              {latestRej !== null
                ? `${latestRej} rejected · lag ${platform?.event_freshness_seconds?.toFixed(1) ?? "—"}s`
                : "Latest window counts"}
            </p>
          </div>

          <div className="px-4 py-3.5 sm:border-l sm:border-[#ECEFF2] lg:border-l-0">
            <dt className="flex items-center justify-between text-[11px] font-medium text-[#5D6673]">
              <span>Incidents</span>
              <InfoTooltip
                text="Incidents tied to the current run vs. preserved historical incidents across earlier runs."
                label="About incident counts"
              />
            </dt>
            <dd className="mt-1.5 text-[17px] font-semibold tracking-tight text-[#111318] tabular-nums">
              {incidents ? activeRunIncidents.length : "—"}{" "}
              <span className="text-[12px] font-normal text-[#5D6673]">
                current run
              </span>
            </dd>
            <p className="mt-0.5 text-[11px] text-[#5D6673] tabular-nums">
              {incidents
                ? `${historicalIncidents.length} retained historical`
                : "Loading ledger…"}
            </p>
          </div>

          <div className="px-4 py-3.5 sm:col-span-2 sm:border-t sm:border-[#ECEFF2] lg:col-span-1 lg:border-t-0">
            <dt className="flex items-center justify-between text-[11px] font-medium text-[#5D6673]">
              <span>Monitoring / AI</span>
              <InfoTooltip
                text="Deterministic anomaly monitoring polls every 5s. External AI investigation calls remain disabled by default."
                label="About monitoring vs AI dispatch"
              />
            </dt>
            <dd className="mt-1.5 text-[17px] font-semibold tracking-tight text-[#111318]">
              {autoMonitorOk ? "Monitor on" : "Degraded"}
            </dd>
            <p className="mt-0.5 text-[11px] text-[#5D6673]">
              Auto-AI off · Read-only
            </p>
          </div>
        </dl>
      </Panel>

      {/* Live Pipeline Data Flow */}
      <section className="space-y-2.5">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <div>
            <h2 className="text-[15px] font-semibold tracking-[-0.01em] text-[#111318]">
              Pipeline data flow
            </h2>
            <p className="text-xs text-[#5D6673]">
              Component-level observations from the latest finalized window
              {platform?.latest_window
                ? ` · ${formatDateTimeUtc(platform.latest_window.finished_at)}`
                : ""}
            </p>
          </div>
          <Button
            variant="link"
            size="sm"
            onClick={() => onNavigate("sources")}
          >
            View access grants
          </Button>
        </div>

        {!platform && !platformError ? (
          <LoadingRow label="Loading pipeline component observations…" />
        ) : (
          <PipelineTopology
            components={platform?.components ?? []}
            edges={platform?.dependencies ?? []}
            onInspectMonitoring={() => onNavigate("monitoring")}
          />
        )}
      </section>

      {/* Asymmetric two-column operational workspace */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-[minmax(0,1.45fr)_minmax(0,1fr)]">
        {/* Left: Live 12-min trend + Key historical incidents table */}
        <div className="min-w-0 space-y-6">
          {trendWindows.length > 0 && (
            <Panel className="p-4">
              <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
                <TimeSeriesChart
                  compact
                  height={118}
                  title="Throughput (last 12m)"
                  labels={trendLabels}
                  series={[
                    {
                      key: "in",
                      label: "In",
                      color: "#0F6A6E",
                      values: trendWindows.map((w) => w.input_count),
                    },
                    {
                      key: "out",
                      label: "Out",
                      color: "#15803D",
                      values: trendWindows.map((w) => w.output_count),
                      dashed: true,
                    },
                  ]}
                />
                <TimeSeriesChart
                  compact
                  height={118}
                  title="Batch duration (ms)"
                  labels={trendLabels}
                  series={[
                    {
                      key: "dur",
                      label: "Transform",
                      color: "#434B56",
                      values: trendWindows.map((w) => w.duration_ms),
                    },
                  ]}
                />
              </div>
            </Panel>
          )}

          <Panel className="overflow-hidden">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#ECEFF2] px-4 py-3">
              <div>
                <h2 className="text-[14px] font-semibold text-[#111318]">
                  Recent &amp; retained incidents
                </h2>
                <p className="text-[11px] text-[#5D6673]">
                  Historical records are shown separately from live run health.
                </p>
              </div>
              <Button
                variant="link"
                size="sm"
                className="shrink-0 whitespace-nowrap"
                onClick={() => onNavigate("incidents")}
              >
                All incidents ({platform?.monitor?.total_incidents ?? incidents?.length ?? 0})
              </Button>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full min-w-[520px] text-left text-xs">
                <thead className="border-b border-[#ECEFF2] bg-[#FAFBFB] text-[11px] font-medium text-[#5D6673]">
                  <tr>
                    <th className="py-2 pl-4 pr-3 font-medium">Incident</th>
                    <th className="px-3 py-2 font-medium">Severity</th>
                    <th className="px-3 py-2 font-medium">Assessment</th>
                    <th className="px-3 py-2 font-medium">Run</th>
                    <th className="py-2 pl-3 pr-4 font-medium text-right">Detected</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#ECEFF2]">
                  {keyIncidents.length === 0 && (
                    <tr>
                      <td
                        colSpan={5}
                        className="px-4 py-6 text-center text-[#5D6673]"
                      >
                        {incidents === null
                          ? "Loading incident history…"
                          : "No incidents recorded."}
                      </td>
                    </tr>
                  )}
                  {keyIncidents.map((item) => {
                    const eff = getEffectiveIncidentStatus(item);
                    const isT01 =
                      item.investigation_id === RETAINED_DEMO_RECORDS.t01.jobId;
                    const isT02 =
                      item.investigation_id ===
                      RETAINED_DEMO_RECORDS.t02Latest.jobId;
                    return (
                      <tr
                        key={item.incident_id}
                        className={
                          item.investigation_id
                            ? "cursor-pointer transition-colors hover:bg-[#F7F8F9]"
                            : "text-[#434B56]"
                        }
                        onClick={() => {
                          if (item.investigation_id) {
                            onOpenInvestigation(item.investigation_id);
                          }
                        }}
                      >
                        <td className="py-2.5 pl-4 pr-3">
                          <div className="flex flex-wrap items-center gap-1.5">
                            <span className="font-medium text-[#111318]">
                              {humanIncidentTitle(item)}
                            </span>
                            {isT01 && <Tag>T01</Tag>}
                            {isT02 && <Tag>T02 · 503</Tag>}
                          </div>
                          <p className="font-mono text-[10px] text-[#5D6673]">
                            {item.component_id} · {item.metric_name}
                          </p>
                        </td>
                        <td className="px-3 py-2.5">
                          <SeverityMark severity={item.severity} />
                        </td>
                        <td className="px-3 py-2.5">
                          <StatusMark tone={eff.tone}>
                            {eff.label}
                          </StatusMark>
                        </td>
                        <td className="px-3 py-2.5 text-[11px] text-[#5D6673]">
                          {item.is_active_run ? "Current" : "Historical"}
                        </td>
                        <td className="py-2.5 pl-3 pr-4 text-right font-mono text-[11px] text-[#5D6673] tabular-nums whitespace-nowrap">
                          {formatDateShort(item.opened_at)}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </Panel>
        </div>

        {/* Right: System Readiness, Capacity & Qualifications */}
        <div className="min-w-0 space-y-5">
          <Panel className="overflow-hidden">
            <div className="flex items-center justify-between border-b border-[#ECEFF2] px-4 py-3">
              <h2 className="text-[14px] font-semibold text-[#111318]">
                Backend Connectivity
              </h2>
              <StatusMark
                variant="tag"
                tone={ready.status === "ready" ? "ok" : "warn"}
              >
                {ready.status === "ready" ? "Ready" : "Degraded"}
              </StatusMark>
            </div>

            <dl className="grid grid-cols-3 divide-x divide-[#ECEFF2] border-b border-[#ECEFF2] bg-[#FAFBFB] text-[11px]">
              <div className="px-3.5 py-2.5">
                <dt className="text-[#5D6673]">API health</dt>
                <dd className="mt-0.5 font-medium text-[#166534]">
                  {health.status} (v{health.version})
                </dd>
              </div>
              <div className="px-3.5 py-2.5 min-w-0">
                <dt className="text-[#5D6673]">Model</dt>
                <dd className="mt-0.5 truncate font-mono font-medium text-[#111318]">
                  {ready.provider_model}
                </dd>
              </div>
              <div className="px-3.5 py-2.5">
                <dt className="text-[#5D6673]">Daily cap</dt>
                <dd className="mt-0.5 font-medium text-[#111318] tabular-nums">
                  {ready.daily_request_cap}/day
                </dd>
              </div>
            </dl>

            <ul className="divide-y divide-[#ECEFF2]">
              {Object.entries(ready.checks).map(([name, status]) => (
                <li
                  key={name}
                  className="flex items-center justify-between px-4 py-2 text-xs"
                >
                  <span className="font-mono text-[11px] text-[#434B56]">
                    {name}
                  </span>
                  <StatusMark tone={checkTone(status)}>{status}</StatusMark>
                </li>
              ))}
            </ul>

            {platform?.source_storage_bytes !== undefined &&
              platform.storage_ceiling_bytes !== undefined && (
                <div className="space-y-3 border-t border-[#ECEFF2] bg-[#FAFBFB] px-4 py-3.5">
                  <CapacityBar
                    label="Source DB storage"
                    value={platform.source_storage_bytes}
                    max={platform.storage_ceiling_bytes}
                    display={`${formatBytes(platform.source_storage_bytes)} / ${formatBytes(platform.storage_ceiling_bytes)}`}
                    reservePct={
                      ((platform.storage_reserve_bytes ?? 0) /
                        platform.storage_ceiling_bytes) *
                      100
                    }
                  />
                  {platform.processed_row_count !== undefined &&
                    platform.row_ceiling !== undefined && (
                      <CapacityBar
                        label="Processed rows ceiling"
                        value={platform.processed_row_count}
                        max={platform.row_ceiling}
                        display={`${formatNumber(platform.processed_row_count)} / ${formatNumber(platform.row_ceiling)}`}
                      />
                    )}
                </div>
              )}
          </Panel>

          <details className="rounded-lg border border-[#E3E6EA] bg-white px-4 py-3 text-xs">
            <summary className="cursor-pointer font-medium text-[#434B56] hover:text-[#111318]">
              Qualification ledger ({ready.implemented_features.length}{" "}
              implemented · {ready.pending_features.length} pending)
            </summary>
            <div className="mt-3 space-y-3 border-t border-[#ECEFF2] pt-3">
              <div>
                <h3 className="text-[11px] font-semibold uppercase tracking-[0.04em] text-[#5D6673]">
                  Implemented
                </h3>
                <ul className="mt-1.5 space-y-1 font-mono text-[11px] text-[#434B56]">
                  {ready.implemented_features.map((item) => (
                    <li key={item}>· {item}</li>
                  ))}
                </ul>
              </div>
              <div>
                <h3 className="text-[11px] font-semibold uppercase tracking-[0.04em] text-[#5D6673]">
                  Pending qualification
                </h3>
                <ul className="mt-1.5 space-y-1 font-mono text-[11px] text-[#5D6673]">
                  {ready.pending_features.map((item) => (
                    <li key={item}>○ {item}</li>
                  ))}
                </ul>
              </div>
            </div>
          </details>
        </div>
      </div>
    </div>
  );
}
