import { useEffect, useState } from "react";
import { fetchPlatformHistory } from "../../api/client";
import type { PlatformHistoryResponse } from "../../types/api";
import {
  METRIC_DESCRIPTIONS,
  formatAgeSeconds,
  formatBucketHm,
  formatBytes,
  formatDateTimeUtc,
  formatNumber,
  formatPct,
  formatTimeShort,
  shortId,
} from "../../lib/format";
import { TimeSeriesChart } from "../../components/charts/TimeSeriesChart";
import {
  Button,
  CapacityBar,
  EmptyState,
  Icons,
  InfoTooltip,
  LoadingRow,
  Notice,
  PageTitle,
  Panel,
  StatusMark,
  cn,
} from "../../components/ui/primitives";

const WINDOW_OPTIONS = [
  { count: 24, label: "12m" },
  { count: 48, label: "24m" },
  { count: 96, label: "48m" },
];

export function LiveMonitoringSection() {
  const [limit, setLimit] = useState(48);
  const [history, setHistory] = useState<PlatformHistoryResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [refreshTick, setRefreshTick] = useState(0);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    let inFlight = false;
    async function load() {
      if (inFlight) return;
      inFlight = true;
      setLoading(true);
      try {
        const res = await fetchPlatformHistory(limit, controller.signal);
        if (!controller.signal.aborted) {
          setHistory(res);
          setError(null);
        }
      } catch {
        if (!controller.signal.aborted) {
          setError(
            "Unable to load LogiFlow time-series observations. Any previously displayed readings may be stale.",
          );
        }
      } finally {
        inFlight = false;
        if (!controller.signal.aborted) setLoading(false);
      }
    }
    void load();
    const timer = setInterval(() => void load(), 15_000);
    return () => {
      controller.abort();
      clearInterval(timer);
    };
  }, [limit, refreshTick]);

  const windows = history?.windows ?? [];
  const latest = windows[windows.length - 1] ?? null;
  const labels = windows.map((w) => formatBucketHm(w.bucket_start));
  const recentTable = [...windows].reverse().slice(0, 16);

  const avgLatency = (() => {
    const vals = windows
      .map((w) => w.latency_ms)
      .filter((v): v is number => v !== null);
    if (vals.length === 0) return null;
    return vals.reduce((a, b) => a + b, 0) / vals.length;
  })();

  const kpis = latest
    ? [
        {
          label: "Ingestion",
          value: formatNumber(latest.input_count),
          meta: "raw rows / 30s",
          tip: METRIC_DESCRIPTIONS.ingestion_count,
          tone: "text-[#111318]",
        },
        {
          label: "Emitted output",
          value: formatNumber(latest.reported_window_output),
          meta: `${formatNumber(latest.distinct_shipments)} shipments`,
          tip: METRIC_DESCRIPTIONS.output_count,
          tone: "text-[#111318]",
        },
        {
          label: "Rejections",
          value: formatNumber(latest.rejected_count),
          meta: formatPct(latest.rejection_rate),
          tip: METRIC_DESCRIPTIONS.rejected_count,
          tone: latest.rejected_count > 0 ? "text-[#9F1239]" : "text-[#111318]",
        },
        {
          label: "Duplicates",
          value: formatNumber(latest.duplicate_count),
          meta: formatPct(latest.duplicate_rate),
          tip: METRIC_DESCRIPTIONS.duplicate_count,
          tone: latest.duplicate_count > 0 ? "text-[#92400E]" : "text-[#111318]",
        },
        {
          label: "Backlog",
          value: formatNumber(latest.backlog_count),
          meta: `pipe ${latest.pipeline_backlog_count} · q ${latest.source_backlog_count}`,
          tip: METRIC_DESCRIPTIONS.backlog_count,
          tone: latest.backlog_count > 0 ? "text-[#92400E]" : "text-[#111318]",
        },
        {
          label: "Event lag",
          value:
            latest.freshness_sec !== null
              ? `${latest.freshness_sec.toFixed(1)}s`
              : "—",
          meta: `wall ${formatAgeSeconds(history?.freshness_seconds)}`,
          tip: METRIC_DESCRIPTIONS.freshness_sec,
          tone:
            latest.freshness_sec !== null && latest.freshness_sec > 60
              ? "text-[#92400E]"
              : "text-[#111318]",
        },
      ]
    : [];

  return (
    <div className="space-y-5">
      <PageTitle
        title="Live Monitoring"
        description={
          <>
            Real PostgreSQL window metrics from synthetic{" "}
            <strong className="font-medium text-[#111318]">LogiFlow</strong>{" "}
            (not mocked UI data) · Refreshes every 15s
            {history?.latest_finished_at ? (
              <>
                {" "}
                · Last received{" "}
                <span className="font-mono text-[12px] text-[#434B56]">
                  {formatDateTimeUtc(history.latest_finished_at)}
                </span>
              </>
            ) : null}
          </>
        }
        actions={
          <>
            <div
              role="group"
              aria-label="Chart time range"
              className="inline-flex rounded-md border border-[#D5DAE0] bg-[#F7F8F9] p-0.5"
            >
              {WINDOW_OPTIONS.map((opt) => (
                <button
                  key={opt.count}
                  type="button"
                  onClick={() => setLimit(opt.count)}
                  aria-pressed={limit === opt.count}
                  className={cn(
                    "h-6 rounded px-2.5 text-xs font-medium tabular-nums transition-colors",
                    limit === opt.count
                      ? "bg-white text-[#111318] shadow-[0_1px_2px_rgba(16,24,40,0.08)]"
                      : "text-[#5D6673] hover:text-[#111318]",
                  )}
                >
                  {opt.label}
                </button>
              ))}
            </div>
            <Button
              size="sm"
              onClick={() => setRefreshTick((t) => t + 1)}
              disabled={loading}
            >
              {Icons.refresh}
              Refresh
            </Button>
          </>
        }
      />

      {error && (
        <Notice tone="error" role="alert" title="Monitoring feed error.">
          {error}
        </Notice>
      )}

      {!history && !error && (
        <LoadingRow label="Loading finalized LogiFlow window series…" />
      )}

      {history && windows.length === 0 && (
        <EmptyState
          title="No finalized windows available"
          description="The LogiFlow simulator has not yet committed a completed 30-second pipeline window for this run."
        />
      )}

      {history && windows.length > 0 && latest && (
        <>
          {/* Unified 6-metric readout bar */}
          <Panel className="overflow-hidden">
            <dl className="grid grid-cols-2 divide-y divide-[#ECEFF2] sm:grid-cols-3 lg:grid-cols-6 lg:divide-y-0 lg:divide-x">
              {kpis.map((item, idx) => (
                <div
                  key={item.label}
                  className={cn(
                    "px-4 py-3",
                    idx % 2 === 1 && "border-l border-[#ECEFF2] sm:border-l-0",
                    idx % 3 !== 0 && "sm:border-l sm:border-[#ECEFF2] lg:border-l-0",
                  )}
                >
                  <dt className="flex items-center justify-between gap-1 text-[11px] font-medium text-[#5D6673]">
                    <span>{item.label}</span>
                    <InfoTooltip text={item.tip} label={`About ${item.label}`} />
                  </dt>
                  <dd
                    className={cn(
                      "mt-1 text-[18px] font-semibold tracking-tight tabular-nums",
                      item.tone,
                    )}
                  >
                    {item.value}
                  </dd>
                  <p className="text-[11px] text-[#5D6673] tabular-nums">
                    {item.meta}
                  </p>
                </div>
              ))}
            </dl>
          </Panel>

          {/* 2x2 Unsmoothed Measured Time-Series Charts */}
          <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
            <TimeSeriesChart
              title="Throughput & reconciliation"
              subtitle="Raw input vs. emitted sink vs. reported window_stats (rows)"
              tooltip={METRIC_DESCRIPTIONS.reported_window_output}
              labels={labels}
              unit=" rows"
              series={[
                {
                  key: "input",
                  label: "Raw input",
                  color: "#0F6A6E",
                  values: windows.map((w) => w.input_count),
                },
                {
                  key: "output",
                  label: "Emitted sink",
                  color: "#15803D",
                  values: windows.map((w) => w.output_count),
                },
                {
                  key: "reported",
                  label: "Reported stats",
                  color: "#64748B",
                  values: windows.map((w) => w.reported_window_output),
                  dashed: true,
                },
              ]}
            />

            <TimeSeriesChart
              title="Rejections, duplicates & backlog"
              subtitle="Measured fault-signal row counts per 30s window"
              tooltip="Shows contract rejections, repeated event_ids, and unvalidated or queued backlog."
              labels={labels}
              unit=" rows"
              series={[
                {
                  key: "rejected",
                  label: "Rejected",
                  color: "#BE123C",
                  values: windows.map((w) => w.rejected_count),
                  type: "bar",
                },
                {
                  key: "duplicate",
                  label: "Duplicates",
                  color: "#B45309",
                  values: windows.map((w) => w.duplicate_count),
                  type: "bar",
                },
                {
                  key: "backlog",
                  label: "Backlog",
                  color: "#475569",
                  values: windows.map((w) => w.backlog_count),
                  dashed: true,
                },
              ]}
            />

            <TimeSeriesChart
              title="Quality & throttling ratios"
              subtitle="Percentage ratios with 90% completeness materiality threshold"
              tooltip={METRIC_DESCRIPTIONS.completeness_ratio}
              labels={labels}
              yMin={0}
              yMaxFixed={100}
              unit="%"
              referenceLine={{
                value: 90,
                label: "90% threshold",
                color: "#B45309",
              }}
              series={[
                {
                  key: "completeness",
                  label: "Completeness",
                  color: "#15803D",
                  values: windows.map((w) =>
                    w.completeness_ratio !== null
                      ? w.completeness_ratio * 100
                      : null,
                  ),
                },
                {
                  key: "rej_rate",
                  label: "Reject %",
                  color: "#BE123C",
                  values: windows.map((w) =>
                    w.rejection_rate !== null ? w.rejection_rate * 100 : null,
                  ),
                },
                {
                  key: "dup_rate",
                  label: "Dup %",
                  color: "#B45309",
                  values: windows.map((w) =>
                    w.duplicate_rate !== null ? w.duplicate_rate * 100 : null,
                  ),
                },
                {
                  key: "rate_429",
                  label: "429 %",
                  color: "#EA580C",
                  values: windows.map((w) =>
                    w.source_429_rate !== null ? w.source_429_rate * 100 : null,
                  ),
                },
                {
                  key: "inv_seq",
                  label: "Invalid seq %",
                  color: "#475569",
                  values: windows.map((w) =>
                    w.invalid_sequence_rate !== null
                      ? w.invalid_sequence_rate * 100
                      : null,
                  ),
                  dashed: true,
                },
              ]}
            />

            <TimeSeriesChart
              title="Transform duration & source latency"
              subtitle={`Mean source API latency ${avgLatency !== null ? `${avgLatency.toFixed(1)} ms` : "—"} (ms)`}
              tooltip={METRIC_DESCRIPTIONS.duration_ms}
              labels={labels}
              unit=" ms"
              series={[
                {
                  key: "duration",
                  label: "Transform duration",
                  color: "#0F6A6E",
                  values: windows.map((w) => w.duration_ms),
                },
                {
                  key: "latency",
                  label: "Source API latency",
                  color: "#B45309",
                  values: windows.map((w) => w.latency_ms),
                },
              ]}
            />
          </div>

          {/* Capacity & retention headroom strip */}
          <Panel className="px-4 py-3.5">
            <div className="mb-3 flex flex-wrap items-baseline justify-between gap-2">
              <h2 className="text-[13px] font-semibold text-[#111318]">
                Source capacity &amp; retention headroom
              </h2>
              <span className="font-mono text-[11px] text-[#5D6673] tabular-nums">
                Run {shortId(history.run_id)} ·{" "}
                {formatNumber(history.total_windows)} total windows
              </span>
            </div>
            <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
              {history.source_storage_bytes !== undefined &&
                history.storage_ceiling_bytes !== undefined && (
                  <CapacityBar
                    label="Database storage (64 MiB reserve tick)"
                    value={history.source_storage_bytes}
                    max={history.storage_ceiling_bytes}
                    display={`${formatBytes(history.source_storage_bytes)} / ${formatBytes(history.storage_ceiling_bytes)}`}
                    reservePct={
                      ((history.storage_reserve_bytes ?? 0) /
                        history.storage_ceiling_bytes) *
                      100
                    }
                  />
                )}
              {history.processed_row_count !== undefined &&
                history.row_ceiling !== undefined && (
                  <CapacityBar
                    label="Processed row ceiling"
                    value={history.processed_row_count}
                    max={history.row_ceiling}
                    display={`${formatNumber(history.processed_row_count)} / ${formatNumber(history.row_ceiling)}`}
                  />
                )}
              {history.logical_age_hours !== undefined &&
                history.retention_hours_limit !== undefined && (
                  <CapacityBar
                    label="Logical age vs. retention horizon"
                    value={history.logical_age_hours}
                    max={history.retention_hours_limit}
                    display={`${history.logical_age_hours.toFixed(1)}h / ${history.retention_hours_limit}h`}
                  />
                )}
            </div>
          </Panel>

          {/* Dense finalized window ledger with explicit dual time */}
          <Panel className="overflow-hidden">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#ECEFF2] px-4 py-3">
              <div>
                <h2 className="text-[13px] font-semibold text-[#111318]">
                  Recent finalized windows
                </h2>
                <p className="text-[11px] text-[#5D6673]">
                  Logical simulation bucket (UTC) shown separately from
                  wall-clock commit time.
                </p>
              </div>
              <span className="text-[11px] text-[#5D6673] tabular-nums">
                {recentTable.length} of {history.returned_windows ?? windows.length} shown
              </span>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[820px] text-left text-xs tabular-nums">
                <thead className="border-b border-[#ECEFF2] bg-[#FAFBFB] text-[11px] font-medium text-[#5D6673]">
                  <tr>
                    <th className="py-2 pl-4 pr-3 font-medium">Logical bucket (UTC)</th>
                    <th className="px-3 py-2 font-medium">Wall committed</th>
                    <th className="px-3 py-2 font-medium">Status</th>
                    <th className="px-2.5 py-2 font-medium text-right">In</th>
                    <th className="px-2.5 py-2 font-medium text-right">Out</th>
                    <th className="px-2.5 py-2 font-medium text-right">Rej</th>
                    <th className="px-2.5 py-2 font-medium text-right">Dup</th>
                    <th className="px-2.5 py-2 font-medium text-right">Backlog</th>
                    <th className="px-2.5 py-2 font-medium text-right">429</th>
                    <th className="px-2.5 py-2 font-medium text-right">Inv seq</th>
                    <th className="px-2.5 py-2 font-medium text-right">Dur (ms)</th>
                    <th className="py-2 pl-2.5 pr-4 font-medium text-right">Lag (s)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#ECEFF2]">
                  {recentTable.map((w) => (
                    <tr
                      key={w.pipeline_run_id}
                      className="transition-colors hover:bg-[#F7F8F9]"
                    >
                      <td className="py-2 pl-4 pr-3 font-mono text-[11px] text-[#111318] whitespace-nowrap">
                        {formatDateTimeUtc(w.bucket_start)}
                      </td>
                      <td className="px-3 py-2 font-mono text-[11px] text-[#5D6673] whitespace-nowrap">
                        {formatTimeShort(w.finished_at)} UTC
                      </td>
                      <td className="px-3 py-2">
                        <StatusMark
                          tone={
                            w.status === "succeeded"
                              ? "ok"
                              : w.status === "partial"
                                ? "warn"
                                : "error"
                          }
                        >
                          {w.status}
                        </StatusMark>
                      </td>
                      <td className="px-2.5 py-2 text-right text-[#111318]">
                        {w.input_count}
                      </td>
                      <td className="px-2.5 py-2 text-right text-[#111318]">
                        {w.reported_window_output}
                      </td>
                      <td
                        className={cn(
                          "px-2.5 py-2 text-right",
                          w.rejected_count > 0
                            ? "font-semibold text-[#9F1239]"
                            : "text-[#5D6673]",
                        )}
                      >
                        {w.rejected_count}
                      </td>
                      <td
                        className={cn(
                          "px-2.5 py-2 text-right",
                          w.duplicate_count > 0
                            ? "font-semibold text-[#92400E]"
                            : "text-[#5D6673]",
                        )}
                      >
                        {w.duplicate_count}
                      </td>
                      <td
                        className={cn(
                          "px-2.5 py-2 text-right",
                          w.backlog_count > 0
                            ? "font-semibold text-[#92400E]"
                            : "text-[#5D6673]",
                        )}
                      >
                        {w.backlog_count}
                      </td>
                      <td
                        className={cn(
                          "px-2.5 py-2 text-right",
                          w.source_429_count > 0
                            ? "font-semibold text-[#9F1239]"
                            : "text-[#5D6673]",
                        )}
                      >
                        {w.source_429_count}
                      </td>
                      <td
                        className={cn(
                          "px-2.5 py-2 text-right",
                          w.invalid_sequence_count > 0
                            ? "font-semibold text-[#9F1239]"
                            : "text-[#5D6673]",
                        )}
                      >
                        {w.invalid_sequence_count}
                      </td>
                      <td className="px-2.5 py-2 text-right text-[#434B56]">
                        {w.duration_ms ?? "—"}
                      </td>
                      <td className="py-2 pl-2.5 pr-4 text-right text-[#434B56]">
                        {w.freshness_sec !== null
                          ? w.freshness_sec.toFixed(1)
                          : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <details className="border-t border-[#ECEFF2] bg-[#FAFBFB] px-4 py-2.5 text-xs">
              <summary className="cursor-pointer text-[#5D6673] hover:text-[#111318]">
                Inspect latest window JSON
              </summary>
              <pre className="mt-2 max-h-64 overflow-auto rounded-md border border-[#E3E6EA] bg-white p-3 text-[11px] text-[#111318]">
                {JSON.stringify(latest, null, 2)}
              </pre>
            </details>
          </Panel>
        </>
      )}
    </div>
  );
}
