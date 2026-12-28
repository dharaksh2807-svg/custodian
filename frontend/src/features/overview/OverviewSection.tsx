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
  formatAgeSeconds,
  formatBucketHm,
  formatBytes,
  formatDateShort,
  formatDateTimeUtc,
  formatNumber,
  getEffectiveIncidentStatus,
  humanIncidentTitle,
  selectKeyIncidents,
  shortId,
} from "../../lib/format";
import { TimeSeriesChart } from "../../components/charts/TimeSeriesChart";
import { PipelineTopology } from "../../components/topology/PipelineTopology";
import {
  Button,
  CapacityBar,
  Icons,
  InfoTooltip,
  LoadingRow,
  Notice,
  PageTitle,
  Panel,
  SeverityMark,
  StatusMark,
  cn,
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
  onOpenInvestigation: (jobId: string, tab?: "summary" | "remediation") => void;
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

  const { acceptedT01: t01Item, latestT02: t02Item } = selectKeyIncidents(incidents);
  const keyIncidents = [t01Item, t02Item]
    .filter((item): item is IncidentItem => Boolean(item))
    .filter(
      (item, idx, arr) =>
        arr.findIndex((o) => o.incident_id === item.incident_id) === idx,
    )
    .concat(
      historicalIncidents.filter(
        (i) =>
          i.incident_id !== t01Item?.incident_id &&
          i.incident_id !== t02Item?.incident_id,
      ),
    )
    .slice(0, 5);

  const trendWindows = miniHistory?.windows ?? [];
  const trendLabels = trendWindows.map((w) => formatBucketHm(w.bucket_start));
  const lastTrend = trendWindows[trendWindows.length - 1];
  const autoMonitorOk =
    ready.checks.source_db === "ok" && ready.checks.metadata_db === "ok";

  return (
    <div className="space-y-7">
      <PageTitle
        title="Overview"
        description={
          <>
            LogiFlow synthetic pipeline
            {activeRunId ? (
              <>
                {" · "}
                <code className="font-mono text-[13px] text-[#3F4E5E]">
                  {shortId(activeRunId)}
                </code>
              </>
            ) : null}
            {ready.provider_mode === "mock" ? (
              <>
                {" · "}
                <span className="font-medium text-[#8A4B08]">
                  Mock provider mode is active
                </span>
              </>
            ) : null}
          </>
        }
        actions={
          <>
            <Button size="sm" onClick={() => onNavigate("monitoring")}>
              Live Monitoring
            </Button>
            {t01Item?.investigation_id && (
              <Button
                size="sm"
                variant="primary"
                onClick={() => onOpenInvestigation(t01Item.investigation_id!)}
              >
                Accepted T01 RCA
              </Button>
            )}
          </>
        }
      />

      {platformError && (
        <Notice tone="error" role="alert" title="Source observations unavailable.">
          {platformError}
        </Notice>
      )}

      {/* Level 2 End-to-End Hackathon Workflow Entry Card */}
      <Panel className="border-[#B4D6D8] bg-[#F4F9F9] px-5 py-4 sm:px-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="min-w-0 space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-[14.5px] font-semibold text-[#141E26]">
                Level 2 end-to-end engineering review workflow
              </h2>
              <StatusMark variant="tag" tone="accent">
                Advisory · not_applied
              </StatusMark>
            </div>
            <p className="text-[12.5px] text-[#3F4E5E]">
              Abnormal signal → Investigation → Verified RCA → Recommendation → Engineering assessment → Approval package → Human decision
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {t01Item?.investigation_id && (
              <Button
                size="sm"
                variant="primary"
                onClick={() =>
                  onOpenInvestigation(t01Item.investigation_id!, "remediation")
                }
              >
                Open approval package →
              </Button>
            )}
            <Button size="sm" onClick={() => onNavigate("import")}>
              Judge workspace
            </Button>
          </div>
        </div>
      </Panel>

      {/* Airy 5-column KPI strip */}
      <Panel>
        <dl className="grid grid-cols-1 divide-y divide-[#EAEEF2] sm:grid-cols-2 sm:divide-y-0 lg:grid-cols-5 lg:divide-x">
          <div className="px-5 py-5 sm:border-b sm:border-[#EAEEF2] lg:border-b-0">
            <dt className="flex items-center justify-between text-[12.5px] font-medium text-[#5A6A79]">
              <span>Active run</span>
              <InfoTooltip
                text="Current health of the live LogiFlow pipeline run, separate from historical incidents."
                label="About active run health"
              />
            </dt>
            <dd className="mt-2.5">
              <StatusMark
                tone={platformTone}
                className="text-[24px] font-semibold tracking-[-0.02em] leading-8"
              >
                {platformLabel}
              </StatusMark>
            </dd>
            <p className="mt-1.5 text-[12.5px] text-[#5A6A79]">
              {platform?.pipeline_reconciled !== undefined
                ? platform.pipeline_reconciled
                  ? "Counts reconciled"
                  : "Reconciliation mismatch"
                : "Awaiting live window"}
            </p>
          </div>

          <div className="px-5 py-5 sm:border-b sm:border-l sm:border-[#EAEEF2] lg:border-b-0 lg:border-l-0">
            <dt className="flex items-center justify-between text-[12.5px] font-medium text-[#5A6A79]">
              <span>Freshness</span>
              <InfoTooltip
                text={METRIC_DESCRIPTIONS.wall_lag}
                label="About data freshness"
              />
            </dt>
            <dd className="mt-2.5 text-[24px] font-semibold tracking-[-0.02em] text-[#141E26] leading-8 tabular-nums">
              {platform?.freshness_seconds !== undefined
                ? formatAgeSeconds(platform.freshness_seconds)
                : "—"}
            </dd>
            <p className="mt-1.5 text-[12.5px] text-[#5A6A79] tabular-nums">
              {platform?.total_windows
                ? `${formatNumber(platform.total_windows)} windows`
                : "No finalized windows"}
            </p>
          </div>

          <div className="px-5 py-5">
            <dt className="flex items-center justify-between text-[12.5px] font-medium text-[#5A6A79]">
              <span>Throughput</span>
              <InfoTooltip
                text={METRIC_DESCRIPTIONS.output_count}
                label="About throughput"
              />
            </dt>
            <dd className="mt-2.5 text-[24px] font-semibold tracking-[-0.02em] text-[#141E26] leading-8 tabular-nums">
              {latestIn !== null && latestOut !== null
                ? `${latestIn} → ${latestOut}`
                : "—"}
            </dd>
            <p className="mt-1.5 text-[12.5px] text-[#5A6A79] tabular-nums">
              {latestRej !== null
                ? `${latestRej} rejected / 30s`
                : "Latest window counts"}
            </p>
          </div>

          <div className="px-5 py-5 sm:border-l sm:border-[#EAEEF2] lg:border-l-0">
            <dt className="flex items-center justify-between text-[12.5px] font-medium text-[#5A6A79]">
              <span>Incidents</span>
              <InfoTooltip
                text="Incidents tied to the current run vs. preserved historical incidents across earlier runs."
                label="About incident counts"
              />
            </dt>
            <dd className="mt-2.5 flex items-baseline gap-2 text-[24px] font-semibold tracking-[-0.02em] text-[#141E26] leading-8 tabular-nums">
              <span>{incidents ? activeRunIncidents.length : "—"}</span>
              <span className="text-[13px] font-normal text-[#5A6A79]">
                active
              </span>
            </dd>
            <p className="mt-1.5 text-[12.5px] text-[#5A6A79] tabular-nums">
              {incidents
                ? `${historicalIncidents.length} retained historical`
                : "Loading ledger…"}
            </p>
          </div>

          <div className="px-5 py-5 sm:col-span-2 sm:border-t sm:border-[#EAEEF2] lg:col-span-1 lg:border-t-0">
            <dt className="flex items-center justify-between text-[12.5px] font-medium text-[#5A6A79]">
              <span>Monitoring</span>
              <InfoTooltip
                text="Deterministic anomaly monitoring polls every 5s. External AI investigation calls remain disabled by default."
                label="About monitoring vs AI dispatch"
              />
            </dt>
            <dd className="mt-2.5 text-[24px] font-semibold tracking-[-0.02em] text-[#141E26] leading-8">
              {autoMonitorOk ? "On" : "Degraded"}
            </dd>
            <p className="mt-1.5 text-[12.5px] text-[#5A6A79]">
              Auto-AI off · Read-only
            </p>
          </div>
        </dl>
      </Panel>

      {/* Calm Pipeline Data Flow */}
      <Panel className="p-6 space-y-5">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <div>
            <h2 className="text-[15.5px] font-semibold text-[#141E26]">
              Pipeline data flow
            </h2>
            <p className="mt-0.5 text-[13px] text-[#5A6A79]">
              Select any stage to inspect breakdown metrics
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
            Access grants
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
      </Panel>

      {/* Asymmetric two-column workspace with generous spacing */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-[minmax(0,1.52fr)_minmax(0,1fr)]">
        <div className="min-w-0 space-y-6">
          {trendWindows.length > 0 && (
            <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
              <TimeSeriesChart
                compact
                fillPrimary
                height={158}
                title="Throughput (12m)"
                headerValue={
                  lastTrend
                    ? `${lastTrend.input_count} → ${lastTrend.output_count}`
                    : undefined
                }
                labels={trendLabels}
                unit=" rows"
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
                    color: "#168449",
                    values: trendWindows.map((w) => w.output_count),
                    dashed: true,
                  },
                ]}
              />
              <TimeSeriesChart
                compact
                fillPrimary
                height={158}
                title="Batch duration"
                headerValue={
                  lastTrend?.duration_ms !== null &&
                  lastTrend?.duration_ms !== undefined
                    ? `${lastTrend.duration_ms} ms`
                    : undefined
                }
                labels={trendLabels}
                unit=" ms"
                series={[
                  {
                    key: "dur",
                    label: "Transform",
                    color: "#0F6A6E",
                    values: trendWindows.map((w) => w.duration_ms),
                  },
                ]}
              />
            </div>
          )}

          <Panel className="overflow-hidden">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#EAEEF2] px-5 py-4">
              <div>
                <h2 className="text-[15px] font-semibold text-[#141E26]">
                  Recent &amp; retained incidents
                </h2>
                <p className="mt-0.5 text-[12.5px] text-[#5A6A79]">
                  Historical records are separated from live run health.
                </p>
              </div>
              <Button
                variant="link"
                size="sm"
                className="shrink-0 whitespace-nowrap"
                onClick={() => onNavigate("incidents")}
              >
                All ({platform?.monitor?.total_incidents ?? incidents?.length ?? 0}) →
              </Button>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full min-w-[540px] text-left text-[13.5px]">
                <thead className="border-b border-[#EAEEF2] text-[12px] font-medium text-[#5A6A79]">
                  <tr>
                    <th className="py-2.5 pl-5 pr-3 font-medium">Incident</th>
                    <th className="px-3 py-2.5 font-medium">Severity</th>
                    <th className="px-3 py-2.5 font-medium">Assessment</th>
                    <th className="py-2.5 pl-3 pr-5 text-right font-medium">Detected</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#EAEEF2]">
                  {keyIncidents.length === 0 && (
                    <tr>
                      <td
                        colSpan={4}
                        className="px-5 py-8 text-center text-[#5A6A79]"
                      >
                        {incidents === null
                          ? "Loading incident history…"
                          : "No incidents recorded."}
                      </td>
                    </tr>
                  )}
                  {keyIncidents.map((item) => {
                    const eff = getEffectiveIncidentStatus(item);
                    const isT01 = Boolean(
                      t01Item?.incident_id && item.incident_id === t01Item.incident_id,
                    );
                    const isT02 = Boolean(
                      t02Item?.incident_id && item.incident_id === t02Item.incident_id,
                    );
                    return (
                      <tr
                        key={item.incident_id}
                        className={cn(
                          "transition-colors",
                          item.investigation_id
                            ? "cursor-pointer hover:bg-[#F6F8F9]"
                            : "text-[#3F4E5E]",
                        )}
                        onClick={() => {
                          if (item.investigation_id) {
                            onOpenInvestigation(item.investigation_id);
                          }
                        }}
                      >
                        <td className="py-3.5 pl-5 pr-3">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="font-semibold text-[#141E26]">
                              {humanIncidentTitle(item)}
                            </span>
                            {isT01 && (
                              <span className="rounded bg-[#ECF6F6] px-1.5 py-px text-[11px] font-semibold text-[#0F6A6E]">
                                T01
                              </span>
                            )}
                            {isT02 && (
                              <span
                                className={cn(
                                  "rounded px-1.5 py-px text-[11px] font-semibold",
                                  eff.tone === "ok"
                                    ? "bg-[#ECF6F6] text-[#0F6A6E]"
                                    : "bg-[#FFF4F5] text-[#9E1C36]",
                                )}
                              >
                                Latest T02
                              </span>
                            )}
                          </div>
                          <p className="mt-0.5 text-[12.5px] text-[#5A6A79]">
                            {item.component_id}
                          </p>
                        </td>
                        <td className="px-3 py-3.5">
                          <SeverityMark severity={item.severity} />
                        </td>
                        <td className="px-3 py-3.5">
                          <StatusMark tone={eff.tone}>{eff.label}</StatusMark>
                        </td>
                        <td className="py-3.5 pl-3 pr-5 text-right text-[12.5px] text-[#5A6A79] tabular-nums whitespace-nowrap">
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

        {/* Right column */}
        <div className="min-w-0 space-y-5">
          <Panel className="overflow-hidden">
            <div className="flex items-center justify-between border-b border-[#EAEEF2] px-5 py-4">
              <h2 className="text-[15px] font-semibold text-[#141E26]">
                Backend Connectivity
              </h2>
              <StatusMark
                variant="tag"
                tone={ready.status === "ready" ? "ok" : "warn"}
              >
                {ready.status === "ready" ? "Ready" : "Degraded"}
              </StatusMark>
            </div>

            {ready.source_generation_enabled === false && (
              <p className="border-b border-[#EAEEF2] bg-amber-50 px-5 py-3 text-sm text-amber-900">
                Automatic source generation is held to preserve storage and evidence.
                Live freshness is paused. Historical review and imported workspaces remain available.
              </p>
            )}
            <dl className="grid grid-cols-3 divide-x divide-[#EAEEF2] border-b border-[#EAEEF2] bg-[#F8FAFB] text-[12.5px]">
              <div className="px-4 py-3">
                <dt className="text-[#5A6A79]">API</dt>
                <dd className="mt-0.5 font-semibold text-[#15633A]">
                  {health.status} (v{health.version})
                </dd>
              </div>
              <div className="min-w-0 px-4 py-3">
                <dt className="text-[#5A6A79]">Model</dt>
                <dd className="mt-0.5 truncate font-mono text-[12px] font-semibold text-[#141E26]">
                  {ready.provider_model}
                </dd>
              </div>
              <div className="px-4 py-3">
                <dt className="text-[#5A6A79]">Cap</dt>
                <dd className="mt-0.5 font-semibold text-[#141E26] tabular-nums">
                  {ready.daily_request_cap}/day
                </dd>
              </div>
            </dl>

            <ul className="divide-y divide-[#EAEEF2]">
              {Object.entries(ready.checks).map(([name, status]) => (
                <li
                  key={name}
                  className="flex items-center justify-between px-5 py-3 text-[13px]"
                >
                  <span className="font-mono text-[12.5px] text-[#3F4E5E]">
                    {name}
                  </span>
                  <StatusMark tone={checkTone(status)}>{status}</StatusMark>
                </li>
              ))}
            </ul>

            {platform?.source_storage_bytes !== undefined &&
              platform.storage_ceiling_bytes !== undefined && (
                <div className="space-y-4 border-t border-[#EAEEF2] bg-[#F8FAFB] px-5 py-4">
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
                        label="Processed rows"
                        value={platform.processed_row_count}
                        max={platform.row_ceiling}
                        display={`${formatNumber(platform.processed_row_count)} / ${formatNumber(platform.row_ceiling)}`}
                      />
                    )}
                </div>
              )}
          </Panel>

          <details className="rounded-[10px] border border-[#E0E6EC] bg-white px-5 py-3.5 text-[13px] shadow-[0_1px_2px_rgba(16,24,40,0.03)]">
            <summary className="flex cursor-pointer items-center gap-2 font-medium text-[#3F4E5E] hover:text-[#141E26]">
              <span
                className="details-chevron text-[#758494] transition-transform duration-150"
                aria-hidden="true"
              >
                {Icons.chevronRight}
              </span>
              <span>
                Qualification ledger ({ready.implemented_features.length}{" "}
                implemented · {ready.pending_features.length} pending)
              </span>
            </summary>
            <div className="mt-3.5 space-y-4 border-t border-[#EAEEF2] pt-3.5">
              <div>
                <h3 className="text-[12px] font-semibold text-[#5A6A79]">
                  Implemented
                </h3>
                <ul className="mt-1.5 space-y-1 font-mono text-[12px] text-[#3F4E5E]">
                  {ready.implemented_features.map((item) => (
                    <li key={item}>· {item}</li>
                  ))}
                </ul>
              </div>
              <div>
                <h3 className="text-[12px] font-semibold text-[#5A6A79]">
                  Pending qualification
                </h3>
                <ul className="mt-1.5 space-y-1 font-mono text-[12px] text-[#5A6A79]">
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
