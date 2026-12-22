import { useEffect, useState } from "react";
import { fetchDataSources } from "../../api/client";
import type { DataSourcesResponse } from "../../types/api";
import {
  formatAgeSeconds,
  formatBytes,
  formatDateTimeUtc,
  formatNumber,
  humanizeCode,
  shortId,
} from "../../lib/format";
import {
  Button,
  Icons,
  LoadingRow,
  Notice,
  PageTitle,
  Panel,
  StatusMark,
  Tag,
  type Tone,
} from "../../components/ui/primitives";

function sourceTone(status: string): Tone {
  switch (status) {
    case "ok":
      return "ok";
    case "stale":
    case "empty":
    case "unconfigured":
      return "warn";
    case "unavailable":
      return "error";
    default:
      return "neutral";
  }
}

export function DataSourcesSection() {
  const [data, setData] = useState<DataSourcesResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [refreshTick, setRefreshTick] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      try {
        const res = await fetchDataSources(controller.signal);
        if (!controller.signal.aborted) {
          setData(res);
          setError(null);
        }
      } catch {
        if (!controller.signal.aborted) {
          setError("Unable to load data-source metadata from the backend API.");
        }
      }
    }
    void load();
    return () => controller.abort();
  }, [refreshTick]);

  return (
    <div className="space-y-6">
      <PageTitle
        title="Data Sources"
        description="Connected environment, verified read-only permissions, observation capabilities, and explicit integration boundaries."
        actions={
          <Button size="sm" onClick={() => setRefreshTick((t) => t + 1)}>
            {Icons.refresh}
            Refresh
          </Button>
        }
      />

      {error && (
        <Notice tone="error" role="alert" title="Metadata unavailable.">
          {error}
        </Notice>
      )}
      {!data && !error && (
        <LoadingRow label="Checking connected sources and PostgreSQL role grants…" />
      )}

      {data && (
        <>
          {/* Connection inventory table */}
          <Panel className="overflow-hidden">
            <div className="border-b border-[#ECEFF2] px-4 py-3">
              <h2 className="text-[14px] font-semibold text-[#111318]">
                Connected databases
              </h2>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[760px] text-left text-xs">
                <thead className="border-b border-[#ECEFF2] bg-[#FAFBFB] text-[11px] font-medium text-[#5D6673]">
                  <tr>
                    <th className="py-2 pl-4 pr-3 font-medium">Source</th>
                    <th className="px-3 py-2 font-medium">Status</th>
                    <th className="px-3 py-2 font-medium">Role &amp; scope</th>
                    <th className="px-3 py-2 font-medium">Freshness / poll</th>
                    <th className="px-3 py-2 font-medium text-right">Footprint</th>
                    <th className="py-2 pl-3 pr-4 font-medium text-right">Last observation</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#ECEFF2]">
                  <tr>
                    <td className="py-3 pl-4 pr-3">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-medium text-[#111318]">
                          {data.source.name}
                        </span>
                        <Tag>Synthetic</Tag>
                      </div>
                      <p className="mt-0.5 text-[11px] text-[#5D6673]">
                        {data.source.kind}
                        {data.source.run_id ? ` · Run ${shortId(data.source.run_id)}` : ""}
                      </p>
                    </td>
                    <td className="px-3 py-3">
                      <StatusMark tone={sourceTone(data.source.status)}>
                        {humanizeCode(data.source.status)}
                      </StatusMark>
                    </td>
                    <td className="px-3 py-3">
                      <span className="font-mono text-[11px] text-[#111318]">
                        {data.source.db_role ?? "—"}
                      </span>
                      <p className="text-[11px] text-[#166534]">
                        {data.source.read_only_enforced
                          ? "transaction_read_only = on"
                          : "write check failed"}
                      </p>
                    </td>
                    <td className="px-3 py-3 text-[#434B56] tabular-nums">
                      {formatAgeSeconds(data.source.freshness_seconds)}
                      {data.source.logical_age_hours !== null &&
                        data.source.logical_age_hours !== undefined && (
                          <p className="text-[11px] text-[#5D6673]">
                            {data.source.logical_age_hours}h / {data.source.retention_hours_limit}h age
                          </p>
                        )}
                    </td>
                    <td className="px-3 py-3 text-right text-[#434B56] tabular-nums">
                      {formatBytes(data.source.source_storage_bytes)}
                      <p className="text-[11px] text-[#5D6673]">
                        {formatNumber(data.source.processed_row_count)} rows
                      </p>
                    </td>
                    <td className="py-3 pl-3 pr-4 text-right font-mono text-[11px] text-[#5D6673] whitespace-nowrap">
                      {formatDateTimeUtc(data.source.last_observed_at)}
                    </td>
                  </tr>

                  <tr>
                    <td className="py-3 pl-4 pr-3">
                      <span className="font-medium text-[#111318]">
                        {data.metadata.name}
                      </span>
                      <p className="mt-0.5 text-[11px] text-[#5D6673]">
                        {data.metadata.kind}
                      </p>
                    </td>
                    <td className="px-3 py-3">
                      <StatusMark tone={sourceTone(data.metadata.status)}>
                        {humanizeCode(data.metadata.status)}
                      </StatusMark>
                    </td>
                    <td className="px-3 py-3">
                      <span className="font-mono text-[11px] text-[#111318]">
                        custodian_meta
                      </span>
                      <p className="text-[11px] text-[#5D6673]">
                        App metadata only
                      </p>
                    </td>
                    <td className="px-3 py-3 text-[#434B56] tabular-nums">
                      {formatNumber(data.metadata.active_jobs)} active ·{" "}
                      {formatNumber(data.metadata.queued_jobs)} queued
                      <p className="text-[11px] text-[#5D6673]">
                        {data.runtime_policy.auto_monitoring_enabled
                          ? `Monitor poll every ${data.runtime_policy.detect_poll_sec}s`
                          : "Monitor paused"}
                      </p>
                    </td>
                    <td className="px-3 py-3 text-right text-[#434B56] tabular-nums">
                      {formatNumber(data.metadata.total_incidents)} incidents
                      <p className="text-[11px] text-[#5D6673]">
                        {formatNumber(data.metadata.total_signals)} signals ·{" "}
                        {formatNumber(data.metadata.total_verifications)} verifications
                      </p>
                    </td>
                    <td className="py-3 pl-3 pr-4 text-right font-mono text-[11px] text-[#5D6673] whitespace-nowrap">
                      {formatDateTimeUtc(data.metadata.monitor_updated_at)}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </Panel>

          {/* Granted views & Read-only tool registry */}
          <div className="grid grid-cols-1 items-start gap-6 xl:grid-cols-[minmax(0,1fr)_minmax(0,1.25fr)]">
            <Panel className="overflow-hidden">
              <div className="flex items-center justify-between border-b border-[#ECEFF2] px-4 py-3">
                <div>
                  <h2 className="text-[14px] font-semibold text-[#111318]">
                    Accessible observation views
                  </h2>
                  <p className="text-[11px] text-[#5D6673]">
                    Live PostgreSQL grants in schema <code className="font-mono">observe</code>
                  </p>
                </div>
                <span className="text-[11px] text-[#5D6673] tabular-nums">
                  {data.source.views.length} granted
                </span>
              </div>
              {data.source.views.length === 0 ? (
                <p className="px-4 py-6 text-xs text-[#5D6673]">
                  No views visible while source status is {data.source.status}.
                </p>
              ) : (
                <ul className="divide-y divide-[#ECEFF2]">
                  {data.source.views.map((view) => (
                    <li
                      key={view.table_name}
                      className="flex items-center justify-between gap-2 px-4 py-2 text-xs"
                    >
                      <span className="font-mono text-[11px] text-[#111318]">
                        observe.{view.table_name}
                      </span>
                      <span className="shrink-0 font-mono text-[10px] font-medium text-[#166534]">
                        {Array.isArray(view.privileges)
                          ? view.privileges.join(", ")
                          : String(view.privileges)}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </Panel>

            <Panel className="overflow-hidden">
              <div className="flex items-center justify-between border-b border-[#ECEFF2] px-4 py-3">
                <div>
                  <h2 className="text-[14px] font-semibold text-[#111318]">
                    Investigation tools ({data.tools.length})
                  </h2>
                  <p className="text-[11px] text-[#5D6673]">
                    Closed Pydantic-validated registry — all tools are SELECT-only
                  </p>
                </div>
                <Tag>No write tools</Tag>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-[#ECEFF2] bg-[#FAFBFB] text-[11px] font-medium text-[#5D6673]">
                    <tr>
                      <th className="py-2 pl-4 pr-3 font-medium">Tool name</th>
                      <th className="py-2 pr-4 font-medium">Read-only capability</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#ECEFF2]">
                    {data.tools.map((tool) => (
                      <tr key={tool.name}>
                        <td className="py-2 pl-4 pr-3 font-mono text-[11px] font-medium text-[#0F6A6E] whitespace-nowrap">
                          {tool.name}
                        </td>
                        <td className="py-2 pr-4 text-[#434B56]">
                          {tool.summary}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Panel>
          </div>

          {/* Artifacts & Changes */}
          <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-2">
            <Panel className="overflow-hidden">
              <div className="border-b border-[#ECEFF2] px-4 py-3">
                <h2 className="text-[14px] font-semibold text-[#111318]">
                  Active artifacts
                </h2>
              </div>
              {data.source.artifacts.length === 0 ? (
                <p className="px-4 py-6 text-xs text-[#5D6673]">
                  No artifacts available.
                </p>
              ) : (
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-[#ECEFF2] bg-[#FAFBFB] text-[11px] font-medium text-[#5D6673]">
                    <tr>
                      <th className="py-2 pl-4 pr-3 font-medium">Component</th>
                      <th className="px-3 py-2 font-medium">Kind</th>
                      <th className="px-3 py-2 font-medium">Version</th>
                      <th className="py-2 pl-3 pr-4 font-medium text-right">SHA-256</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#ECEFF2]">
                    {data.source.artifacts.map((a) => (
                      <tr key={`${a.component_id}-${a.artifact_kind}`}>
                        <td className="py-2 pl-4 pr-3 font-mono text-[11px] text-[#111318]">
                          {a.component_id}
                        </td>
                        <td className="px-3 py-2 text-[#434B56]">
                          {humanizeCode(a.artifact_kind)}
                        </td>
                        <td className="px-3 py-2 font-mono text-[11px] text-[#111318]">
                          {a.version}
                        </td>
                        <td className="py-2 pl-3 pr-4 text-right font-mono text-[11px] text-[#5D6673]">
                          {a.sha256_prefix}…
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </Panel>

            <Panel className="overflow-hidden">
              <div className="border-b border-[#ECEFF2] px-4 py-3">
                <h2 className="text-[14px] font-semibold text-[#111318]">
                  Recent recorded changes
                </h2>
              </div>
              {data.source.recent_changes.length === 0 ? (
                <p className="px-4 py-6 text-xs text-[#5D6673]">
                  No recorded changes visible.
                </p>
              ) : (
                <ul className="divide-y divide-[#ECEFF2] text-xs">
                  {data.source.recent_changes.slice(0, 6).map((ch) => (
                    <li
                      key={ch.change_id}
                      className="flex flex-wrap items-center justify-between gap-2 px-4 py-2.5"
                    >
                      <div className="min-w-0">
                        <span className="font-mono text-[11px] font-medium text-[#111318]">
                          {ch.component_id}
                        </span>
                        <p className="text-[11px] text-[#5D6673]">
                          {ch.description}
                        </p>
                      </div>
                      <span className="font-mono text-[11px] text-[#5D6673] tabular-nums whitespace-nowrap">
                        {formatDateTimeUtc(ch.effective_at)}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </Panel>
          </div>

          {/* AI Provider Policy */}
          {data.runtime_policy.providers && data.runtime_policy.providers.length > 0 && (
            <Panel className="overflow-hidden">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#ECEFF2] px-4 py-3">
                <div>
                  <h2 className="text-[14px] font-semibold text-[#111318]">
                    AI provider policy
                  </h2>
                  <p className="text-[11px] text-[#5D6673]">
                    Default: <span className="font-mono">{data.runtime_policy.default_provider ?? "gemini"}</span> ·{" "}
                    Fallback:{" "}
                    {data.runtime_policy.provider_fallback_enabled &&
                    data.runtime_policy.provider_fallback_provider
                      ? `authorized → ${data.runtime_policy.provider_fallback_provider}`
                      : "disabled by default"}
                  </p>
                </div>
                <Tag>No keys exposed</Tag>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full min-w-[680px] text-left text-xs">
                  <thead className="border-b border-[#ECEFF2] bg-[#FAFBFB] text-[11px] font-medium text-[#5D6673]">
                    <tr>
                      <th className="py-2 pl-4 pr-3 font-medium">Provider</th>
                      <th className="px-3 py-2 font-medium">Model</th>
                      <th className="px-3 py-2 font-medium">Credential / billing</th>
                      <th className="px-3 py-2 font-medium">Capabilities</th>
                      <th className="py-2 pl-3 pr-4 font-medium text-right">Caps (RPD/RPM/TPM)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#ECEFF2]">
                    {data.runtime_policy.providers.map((p) => (
                      <tr key={p.provider_id}>
                        <td className="py-2.5 pl-4 pr-3 font-mono text-[11px] font-medium text-[#111318]">
                          {p.provider_id}
                        </td>
                        <td className="px-3 py-2.5 font-mono text-[11px] text-[#434B56]">
                          {p.model}
                        </td>
                        <td className="px-3 py-2.5">
                          <StatusMark
                            tone={
                              p.configured && p.paid_authorized
                                ? "ok"
                                : p.configured
                                  ? "warn"
                                  : "neutral"
                            }
                          >
                            {!p.configured
                              ? "unconfigured"
                              : !p.paid_authorized
                                ? "paid not authorized"
                                : "configured"}
                          </StatusMark>
                          <p className="mt-0.5 text-[11px] text-[#5D6673]">
                            {humanizeCode(p.billing_mode)}
                          </p>
                        </td>
                        <td className="px-3 py-2.5 text-[11px] text-[#434B56]">
                          {p.supports_json_schema ? "Strict JSON schema" : "JSON mode"} ·{" "}
                          {p.supports_token_count ? "Count API" : "Conservative estimate"}
                        </td>
                        <td className="py-2.5 pl-3 pr-4 text-right font-mono text-[11px] text-[#434B56] tabular-nums">
                          {p.daily_request_cap}/{p.rpm_cap}/{p.tpm_cap}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Panel>
          )}

          {/* Explicit Unavailable / Not Implemented Matrix */}
          <Panel className="overflow-hidden">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#ECEFF2] px-4 py-3">
              <div>
                <h2 className="text-[14px] font-semibold text-[#111318]">
                  Not implemented or disabled integrations
                </h2>
                <p className="text-[11px] text-[#5D6673]">
                  Custodian does not advertise direct cloud, repository, or
                  ticketing connectivity in Level 1.
                </p>
              </div>
              <Tag>Portable snapshots supported offline</Tag>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[640px] text-left text-xs">
                <thead className="border-b border-[#ECEFF2] bg-[#FAFBFB] text-[11px] font-medium text-[#5D6673]">
                  <tr>
                    <th className="py-2 pl-4 pr-3 font-medium">Integration</th>
                    <th className="px-3 py-2 font-medium">Category</th>
                    <th className="px-3 py-2 font-medium">State</th>
                    <th className="py-2 pl-3 pr-4 font-medium">Scope limitation</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#ECEFF2]">
                  {data.unimplemented_integrations.map((item) => (
                    <tr key={item.id}>
                      <td className="py-2.5 pl-4 pr-3 font-medium text-[#434B56]">
                        {item.name}
                      </td>
                      <td className="px-3 py-2.5 text-[#5D6673]">
                        {item.category}
                      </td>
                      <td className="px-3 py-2.5">
                        <StatusMark tone="neutral">
                          {humanizeCode(item.status)}
                        </StatusMark>
                      </td>
                      <td className="py-2.5 pl-3 pr-4 text-[#5D6673]">
                        {item.reason}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="border-t border-[#ECEFF2] bg-[#FAFBFB] px-4 py-2.5 text-[11px] text-[#5D6673]">
              Offline portable cases ({formatNumber(data.metadata.total_portable_cases)} currently imported) use an owner-defined snapshot bundle evaluated deterministically with zero external model calls.
            </div>
          </Panel>
        </>
      )}
    </div>
  );
}
