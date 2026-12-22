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
    <div className="space-y-5">
      <PageTitle
        title="Data Sources"
        description="Connected environment, verified read-only permissions, provider configuration, and explicit integration boundaries."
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
          {/* Compact Access & Security Inventory Strip */}
          <Panel className="overflow-hidden">
            <dl className="grid grid-cols-2 divide-y divide-[#E6EBF0] sm:grid-cols-4 sm:divide-y-0 sm:divide-x">
              <div className="px-4 py-3">
                <dt className="text-[11px] font-medium text-[#576675]">
                  Source access
                </dt>
                <dd className="mt-1">
                  <StatusMark
                    tone={data.source.read_only_enforced ? "ok" : "error"}
                    className="text-[14px] font-semibold"
                  >
                    {data.source.read_only_enforced
                      ? "Read-only enforced"
                      : "Unverified"}
                  </StatusMark>
                </dd>
              </div>
              <div className="border-l border-[#E6EBF0] px-4 py-3 sm:border-l-0">
                <dt className="text-[11px] font-medium text-[#576675]">
                  Granted views
                </dt>
                <dd className="mt-1 text-[16px] font-semibold text-[#17212B] tabular-nums">
                  {data.source.views.length}{" "}
                  <span className="text-[11.5px] font-normal text-[#576675]">
                    SELECT only
                  </span>
                </dd>
              </div>
              <div className="px-4 py-3">
                <dt className="text-[11px] font-medium text-[#576675]">
                  Investigation tools
                </dt>
                <dd className="mt-1 text-[16px] font-semibold text-[#17212B] tabular-nums">
                  {data.tools.length}{" "}
                  <span className="text-[11.5px] font-normal text-[#576675]">
                    no write tools
                  </span>
                </dd>
              </div>
              <div className="border-l border-[#E6EBF0] px-4 py-3 sm:border-l-0">
                <dt className="text-[11px] font-medium text-[#576675]">
                  AI providers
                </dt>
                <dd className="mt-1 text-[16px] font-semibold text-[#17212B] tabular-nums">
                  {data.runtime_policy.providers
                    ? `${data.runtime_policy.providers.filter((p) => p.configured).length}/${data.runtime_policy.providers.length}`
                    : "1"}{" "}
                  <span className="text-[11.5px] font-normal text-[#576675]">
                    configured
                  </span>
                </dd>
              </div>
            </dl>
          </Panel>

          {/* Connection inventory table */}
          <Panel className="overflow-hidden">
            <div className="border-b border-[#E6EBF0] px-4 py-3.5">
              <h2 className="text-[14.5px] font-semibold tracking-[-0.01em] text-[#17212B]">
                Connected databases
              </h2>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[760px] text-left text-xs">
                <thead className="border-b border-[#E6EBF0] bg-[#F8FAFB] text-[11px] font-medium text-[#576675]">
                  <tr>
                    <th className="py-2.5 pl-4 pr-3 font-medium">Source</th>
                    <th className="px-3 py-2.5 font-medium">Status</th>
                    <th className="px-3 py-2.5 font-medium">Role &amp; scope</th>
                    <th className="px-3 py-2.5 font-medium">Freshness / poll</th>
                    <th className="px-3 py-2.5 font-medium text-right">Footprint</th>
                    <th className="py-2.5 pl-3 pr-4 font-medium text-right">Last observation</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E6EBF0]">
                  <tr className="hover:bg-[#F8FAFB]">
                    <td className="py-3.5 pl-4 pr-3">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-semibold text-[#17212B]">
                          {data.source.name}
                        </span>
                        <Tag>Synthetic</Tag>
                      </div>
                      <p className="mt-0.5 text-[11px] text-[#576675]">
                        {data.source.kind}
                        {data.source.run_id ? ` · Run ${shortId(data.source.run_id)}` : ""}
                      </p>
                    </td>
                    <td className="px-3 py-3.5">
                      <StatusMark variant="tag" tone={sourceTone(data.source.status)}>
                        {humanizeCode(data.source.status)}
                      </StatusMark>
                    </td>
                    <td className="px-3 py-3.5">
                      <span className="font-mono text-[11px] font-medium text-[#17212B]">
                        {data.source.db_role ?? "—"}
                      </span>
                      <p className="text-[11px] text-[#15633A]">
                        {data.source.read_only_enforced
                          ? "transaction_read_only = on"
                          : "write check failed"}
                      </p>
                    </td>
                    <td className="px-3 py-3.5 text-[#455464] tabular-nums">
                      {formatAgeSeconds(data.source.freshness_seconds)}
                      {data.source.logical_age_hours !== null &&
                        data.source.logical_age_hours !== undefined && (
                          <p className="text-[11px] text-[#576675]">
                            {data.source.logical_age_hours}h / {data.source.retention_hours_limit}h age
                          </p>
                        )}
                    </td>
                    <td className="px-3 py-3.5 text-right text-[#455464] tabular-nums">
                      {formatBytes(data.source.source_storage_bytes)}
                      <p className="text-[11px] text-[#576675]">
                        {formatNumber(data.source.processed_row_count)} rows
                      </p>
                    </td>
                    <td className="py-3.5 pl-3 pr-4 text-right font-mono text-[11px] text-[#576675] whitespace-nowrap">
                      {formatDateTimeUtc(data.source.last_observed_at)}
                    </td>
                  </tr>

                  <tr className="hover:bg-[#F8FAFB]">
                    <td className="py-3.5 pl-4 pr-3">
                      <span className="font-semibold text-[#17212B]">
                        {data.metadata.name}
                      </span>
                      <p className="mt-0.5 text-[11px] text-[#576675]">
                        {data.metadata.kind}
                      </p>
                    </td>
                    <td className="px-3 py-3.5">
                      <StatusMark variant="tag" tone={sourceTone(data.metadata.status)}>
                        {humanizeCode(data.metadata.status)}
                      </StatusMark>
                    </td>
                    <td className="px-3 py-3.5">
                      <span className="font-mono text-[11px] font-medium text-[#17212B]">
                        custodian_meta
                      </span>
                      <p className="text-[11px] text-[#576675]">
                        App metadata only
                      </p>
                    </td>
                    <td className="px-3 py-3.5 text-[#455464] tabular-nums">
                      {formatNumber(data.metadata.active_jobs)} active ·{" "}
                      {formatNumber(data.metadata.queued_jobs)} queued
                      <p className="text-[11px] text-[#576675]">
                        {data.runtime_policy.auto_monitoring_enabled
                          ? `Monitor poll every ${data.runtime_policy.detect_poll_sec}s`
                          : "Monitor paused"}
                      </p>
                    </td>
                    <td className="px-3 py-3.5 text-right text-[#455464] tabular-nums">
                      {formatNumber(data.metadata.total_incidents)} incidents
                      <p className="text-[11px] text-[#576675]">
                        {formatNumber(data.metadata.total_signals)} signals ·{" "}
                        {formatNumber(data.metadata.total_verifications)} verifications
                      </p>
                    </td>
                    <td className="py-3.5 pl-3 pr-4 text-right font-mono text-[11px] text-[#576675] whitespace-nowrap">
                      {formatDateTimeUtc(data.metadata.monitor_updated_at)}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </Panel>

          {/* AI Provider Policy (promoted for visibility; preserves exact provider logic) */}
          {data.runtime_policy.providers && data.runtime_policy.providers.length > 0 && (
            <Panel className="overflow-hidden">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E6EBF0] px-4 py-3.5">
                <div>
                  <h2 className="text-[14.5px] font-semibold tracking-[-0.01em] text-[#17212B]">
                    AI provider policy
                  </h2>
                  <p className="text-[11.5px] text-[#576675]">
                    Default:{" "}
                    <span className="font-mono font-medium text-[#17212B]">
                      {data.runtime_policy.default_provider ?? "gemini"}
                    </span>{" "}
                    · Mode:{" "}
                    <span className="font-mono font-medium text-[#17212B]">
                      {data.runtime_policy.provider_mode}
                    </span>{" "}
                    · Fallback:{" "}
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
                  <thead className="border-b border-[#E6EBF0] bg-[#F8FAFB] text-[11px] font-medium text-[#576675]">
                    <tr>
                      <th className="py-2.5 pl-4 pr-3 font-medium">Provider</th>
                      <th className="px-3 py-2.5 font-medium">Model</th>
                      <th className="px-3 py-2.5 font-medium">Credential / billing</th>
                      <th className="px-3 py-2.5 font-medium">Capabilities</th>
                      <th className="py-2.5 pl-3 pr-4 font-medium text-right">Caps (RPD/RPM/TPM)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E6EBF0]">
                    {data.runtime_policy.providers.map((p) => (
                      <tr key={p.provider_id} className="hover:bg-[#F8FAFB]">
                        <td className="py-3 pl-4 pr-3">
                          <div className="flex items-center gap-2">
                            <span className="font-mono text-[12px] font-semibold text-[#17212B]">
                              {p.provider_id}
                            </span>
                            {p.provider_id ===
                              (data.runtime_policy.default_provider ?? "gemini") && (
                              <Tag>Default</Tag>
                            )}
                          </div>
                        </td>
                        <td className="px-3 py-3 font-mono text-[11px] text-[#455464]">
                          {p.model}
                        </td>
                        <td className="px-3 py-3">
                          <StatusMark
                            variant="tag"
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
                          <p className="mt-1 text-[11px] text-[#576675]">
                            {humanizeCode(p.billing_mode)}
                          </p>
                        </td>
                        <td className="px-3 py-3 text-[11px] text-[#455464]">
                          {p.supports_json_schema ? "Strict JSON schema" : "JSON mode"} ·{" "}
                          {p.supports_token_count ? "Count API" : "Conservative estimate"}
                        </td>
                        <td className="py-3 pl-3 pr-4 text-right font-mono text-[11px] text-[#455464] tabular-nums">
                          {p.daily_request_cap}/{p.rpm_cap}/{p.tpm_cap}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Panel>
          )}

          {/* Granted views & Read-only tool registry */}
          <div className="grid grid-cols-1 items-start gap-5 xl:grid-cols-[minmax(0,1fr)_minmax(0,1.25fr)]">
            <Panel className="overflow-hidden">
              <div className="flex items-center justify-between border-b border-[#E6EBF0] px-4 py-3.5">
                <div>
                  <h2 className="text-[14.5px] font-semibold tracking-[-0.01em] text-[#17212B]">
                    Accessible observation views
                  </h2>
                  <p className="text-[11px] text-[#576675]">
                    Live PostgreSQL grants in schema <code className="font-mono">observe</code>
                  </p>
                </div>
                <span className="rounded bg-[#E6EBF0] px-1.5 py-0.5 text-[10.5px] font-medium text-[#455464] tabular-nums">
                  {data.source.views.length} granted
                </span>
              </div>
              {data.source.views.length === 0 ? (
                <p className="px-4 py-6 text-xs text-[#576675]">
                  No views visible while source status is {data.source.status}.
                </p>
              ) : (
                <ul className="divide-y divide-[#E6EBF0]">
                  {data.source.views.map((view) => (
                    <li
                      key={view.table_name}
                      className="flex items-center justify-between gap-2 px-4 py-2 text-xs hover:bg-[#F8FAFB]"
                    >
                      <span className="font-mono text-[11.5px] text-[#17212B]">
                        observe.{view.table_name}
                      </span>
                      <span className="shrink-0 rounded border border-[#BCE3CC] bg-[#F1FAF5] px-1.5 py-px font-mono text-[10px] font-medium text-[#15633A]">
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
              <div className="flex items-center justify-between border-b border-[#E6EBF0] px-4 py-3.5">
                <div>
                  <h2 className="text-[14.5px] font-semibold tracking-[-0.01em] text-[#17212B]">
                    Investigation tools ({data.tools.length})
                  </h2>
                  <p className="text-[11px] text-[#576675]">
                    Closed Pydantic-validated registry — all tools are SELECT-only
                  </p>
                </div>
                <Tag>No write tools</Tag>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-[#E6EBF0] bg-[#F8FAFB] text-[11px] font-medium text-[#576675]">
                    <tr>
                      <th className="py-2 pl-4 pr-3 font-medium">Tool name</th>
                      <th className="py-2 pr-4 font-medium">Read-only capability</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E6EBF0]">
                    {data.tools.map((tool) => (
                      <tr key={tool.name} className="hover:bg-[#F8FAFB]">
                        <td className="py-2.5 pl-4 pr-3 font-mono text-[11.5px] font-medium text-[#0F6A6E] whitespace-nowrap">
                          {tool.name}
                        </td>
                        <td className="py-2.5 pr-4 text-[#455464]">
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
          <div className="grid grid-cols-1 items-start gap-5 lg:grid-cols-2">
            <Panel className="overflow-hidden">
              <div className="border-b border-[#E6EBF0] px-4 py-3.5">
                <h2 className="text-[14.5px] font-semibold tracking-[-0.01em] text-[#17212B]">
                  Active artifacts
                </h2>
              </div>
              {data.source.artifacts.length === 0 ? (
                <p className="px-4 py-6 text-xs text-[#576675]">
                  No artifacts available.
                </p>
              ) : (
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-[#E6EBF0] bg-[#F8FAFB] text-[11px] font-medium text-[#576675]">
                    <tr>
                      <th className="py-2 pl-4 pr-3 font-medium">Component</th>
                      <th className="px-3 py-2 font-medium">Kind</th>
                      <th className="px-3 py-2 font-medium">Version</th>
                      <th className="py-2 pl-3 pr-4 font-medium text-right">SHA-256</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E6EBF0]">
                    {data.source.artifacts.map((a) => (
                      <tr key={`${a.component_id}-${a.artifact_kind}`} className="hover:bg-[#F8FAFB]">
                        <td className="py-2.5 pl-4 pr-3 font-mono text-[11px] font-medium text-[#17212B]">
                          {a.component_id}
                        </td>
                        <td className="px-3 py-2.5 text-[#455464]">
                          {humanizeCode(a.artifact_kind)}
                        </td>
                        <td className="px-3 py-2.5 font-mono text-[11px] text-[#17212B]">
                          {a.version}
                        </td>
                        <td className="py-2.5 pl-3 pr-4 text-right font-mono text-[11px] text-[#576675]">
                          {a.sha256_prefix}…
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </Panel>

            <Panel className="overflow-hidden">
              <div className="border-b border-[#E6EBF0] px-4 py-3.5">
                <h2 className="text-[14.5px] font-semibold tracking-[-0.01em] text-[#17212B]">
                  Recent recorded changes
                </h2>
              </div>
              {data.source.recent_changes.length === 0 ? (
                <p className="px-4 py-6 text-xs text-[#576675]">
                  No recorded changes visible.
                </p>
              ) : (
                <ul className="divide-y divide-[#E6EBF0] text-xs">
                  {data.source.recent_changes.slice(0, 6).map((ch) => (
                    <li
                      key={ch.change_id}
                      className="flex flex-wrap items-center justify-between gap-2 px-4 py-2.5 hover:bg-[#F8FAFB]"
                    >
                      <div className="min-w-0">
                        <span className="font-mono text-[11px] font-semibold text-[#17212B]">
                          {ch.component_id}
                        </span>
                        <p className="text-[11px] text-[#576675]">
                          {ch.description}
                        </p>
                      </div>
                      <span className="font-mono text-[11px] text-[#576675] tabular-nums whitespace-nowrap">
                        {formatDateTimeUtc(ch.effective_at)}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </Panel>
          </div>

          {/* Explicit Unavailable / Not Implemented Matrix */}
          <Panel className="overflow-hidden">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E6EBF0] px-4 py-3.5">
              <div>
                <h2 className="text-[14.5px] font-semibold tracking-[-0.01em] text-[#17212B]">
                  Not implemented or disabled integrations
                </h2>
                <p className="text-[11.5px] text-[#576675]">
                  Custodian does not advertise direct cloud, repository, or
                  ticketing connectivity in Level 1.
                </p>
              </div>
              <Tag>Portable snapshots supported offline</Tag>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[640px] text-left text-xs">
                <thead className="border-b border-[#E6EBF0] bg-[#F8FAFB] text-[11px] font-medium text-[#576675]">
                  <tr>
                    <th className="py-2 pl-4 pr-3 font-medium">Integration</th>
                    <th className="px-3 py-2 font-medium">Category</th>
                    <th className="px-3 py-2 font-medium">State</th>
                    <th className="py-2 pl-3 pr-4 font-medium">Scope limitation</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E6EBF0]">
                  {data.unimplemented_integrations.map((item) => (
                    <tr key={item.id} className="hover:bg-[#F8FAFB]">
                      <td className="py-2.5 pl-4 pr-3 font-medium text-[#455464]">
                        {item.name}
                      </td>
                      <td className="px-3 py-2.5 text-[#576675]">
                        {item.category}
                      </td>
                      <td className="px-3 py-2.5">
                        <StatusMark variant="tag" tone="neutral">
                          {humanizeCode(item.status)}
                        </StatusMark>
                      </td>
                      <td className="py-2.5 pl-3 pr-4 text-[#576675]">
                        {item.reason}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="border-t border-[#E6EBF0] bg-[#F8FAFB] px-4 py-2.5 text-[11px] text-[#576675]">
              Offline portable cases ({formatNumber(data.metadata.total_portable_cases)} currently imported) use an owner-defined snapshot bundle evaluated deterministically with zero external model calls.
            </div>
          </Panel>
        </>
      )}
    </div>
  );
}
