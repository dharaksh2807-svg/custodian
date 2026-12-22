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
  Badge,
  Button,
  Card,
  ErrorBanner,
  Icons,
  LoadingBlock,
  SectionHeader,
  StatusDot,
  type BadgeTone,
} from "../../components/ui/primitives";

function sourceTone(status: string): BadgeTone {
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
      <SectionHeader
        title="Data Sources"
        subtitle="Connected read-only observation environment, granted views, and explicit integration boundaries."
        action={
          <Button size="sm" onClick={() => setRefreshTick((t) => t + 1)}>
            {Icons.refresh}
            Refresh sources
          </Button>
        }
      />

      {error && <ErrorBanner message={error} />}
      {!data && !error && (
        <LoadingBlock label="Checking connected data sources and role grants…" />
      )}

      {data && (
        <>
          {/* Primary connected databases */}
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
            <Card className="space-y-4">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    <StatusDot
                      tone={sourceTone(data.source.status)}
                      pulse={data.source.status === "ok"}
                    />
                    <h3 className="text-base font-semibold text-slate-50">
                      {data.source.name}
                    </h3>
                  </div>
                  <p className="mt-0.5 text-xs text-slate-400">
                    {data.source.kind}
                  </p>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  <Badge tone="info">Synthetic</Badge>
                  <Badge tone={sourceTone(data.source.status)}>
                    {data.source.status}
                  </Badge>
                  {data.source.read_only_enforced && (
                    <Badge tone="ok">{Icons.shield} Read-only</Badge>
                  )}
                </div>
              </div>

              <dl className="grid grid-cols-2 gap-3 text-xs sm:grid-cols-3">
                <div className="rounded-lg border border-slate-800/80 bg-slate-950/50 p-2.5">
                  <dt className="text-slate-400">Database / Role</dt>
                  <dd className="mt-1 font-mono text-slate-100">
                    {data.source.database_name ?? "—"} /{" "}
                    {data.source.db_role ?? "—"}
                  </dd>
                </div>
                <div className="rounded-lg border border-slate-800/80 bg-slate-950/50 p-2.5">
                  <dt className="text-slate-400">Last Observation</dt>
                  <dd className="mt-1 text-slate-100 tabular-nums">
                    {formatAgeSeconds(data.source.freshness_seconds)}
                  </dd>
                </div>
                <div className="rounded-lg border border-slate-800/80 bg-slate-950/50 p-2.5">
                  <dt className="text-slate-400">Active Run</dt>
                  <dd className="mt-1 font-mono text-slate-100">
                    {shortId(data.source.run_id)}
                  </dd>
                </div>
                <div className="rounded-lg border border-slate-800/80 bg-slate-950/50 p-2.5">
                  <dt className="text-slate-400">Processed Rows</dt>
                  <dd className="mt-1 text-slate-100 tabular-nums">
                    {formatNumber(data.source.processed_row_count)}
                  </dd>
                </div>
                <div className="rounded-lg border border-slate-800/80 bg-slate-950/50 p-2.5">
                  <dt className="text-slate-400">Storage Used</dt>
                  <dd className="mt-1 text-slate-100 tabular-nums">
                    {formatBytes(data.source.source_storage_bytes)}
                  </dd>
                </div>
                <div className="rounded-lg border border-slate-800/80 bg-slate-950/50 p-2.5">
                  <dt className="text-slate-400">Logical Age</dt>
                  <dd className="mt-1 text-slate-100 tabular-nums">
                    {data.source.logical_age_hours !== undefined &&
                    data.source.logical_age_hours !== null
                      ? `${data.source.logical_age_hours}h / ${data.source.retention_hours_limit}h`
                      : "—"}
                  </dd>
                </div>
              </dl>

              {data.source.last_observed_at && (
                <p className="text-[11px] text-slate-400">
                  Last finalized window committed at{" "}
                  <span className="font-mono text-slate-300">
                    {formatDateTimeUtc(data.source.last_observed_at)}
                  </span>
                  . Credentials and writer DSNs are never provided to the API or
                  investigation agent.
                </p>
              )}
            </Card>

            <Card className="space-y-4">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    <StatusDot
                      tone={sourceTone(data.metadata.status)}
                      pulse={data.metadata.status === "ok"}
                    />
                    <h3 className="text-base font-semibold text-slate-50">
                      {data.metadata.name}
                    </h3>
                  </div>
                  <p className="mt-0.5 text-xs text-slate-400">
                    {data.metadata.kind}
                  </p>
                </div>
                <Badge tone={sourceTone(data.metadata.status)}>
                  {data.metadata.status}
                </Badge>
              </div>

              <dl className="grid grid-cols-2 gap-3 text-xs sm:grid-cols-3">
                <div className="rounded-lg border border-slate-800/80 bg-slate-950/50 p-2.5">
                  <dt className="text-slate-400">Signals</dt>
                  <dd className="mt-1 text-slate-100 tabular-nums">
                    {formatNumber(data.metadata.total_signals)}
                  </dd>
                </div>
                <div className="rounded-lg border border-slate-800/80 bg-slate-950/50 p-2.5">
                  <dt className="text-slate-400">Incidents</dt>
                  <dd className="mt-1 text-slate-100 tabular-nums">
                    {formatNumber(data.metadata.total_incidents)}
                  </dd>
                </div>
                <div className="rounded-lg border border-slate-800/80 bg-slate-950/50 p-2.5">
                  <dt className="text-slate-400">Investigations</dt>
                  <dd className="mt-1 text-slate-100 tabular-nums">
                    {formatNumber(data.metadata.total_investigations)}
                  </dd>
                </div>
                <div className="rounded-lg border border-slate-800/80 bg-slate-950/50 p-2.5">
                  <dt className="text-slate-400">Verifications</dt>
                  <dd className="mt-1 text-slate-100 tabular-nums">
                    {formatNumber(data.metadata.total_verifications)}
                  </dd>
                </div>
                <div className="rounded-lg border border-slate-800/80 bg-slate-950/50 p-2.5">
                  <dt className="text-slate-400">Portable Cases</dt>
                  <dd className="mt-1 text-slate-100 tabular-nums">
                    {formatNumber(data.metadata.total_portable_cases)}
                  </dd>
                </div>
                <div className="rounded-lg border border-slate-800/80 bg-slate-950/50 p-2.5">
                  <dt className="text-slate-400">Active / Queued</dt>
                  <dd className="mt-1 text-slate-100 tabular-nums">
                    {formatNumber(data.metadata.active_jobs)} /{" "}
                    {formatNumber(data.metadata.queued_jobs)}
                  </dd>
                </div>
              </dl>

              <p className="text-[11px] text-slate-400">
                Role scope:{" "}
                <span className="font-mono text-slate-300">
                  {data.metadata.role_scope}
                </span>
                . Last monitor poll:{" "}
                <span className="font-mono text-slate-300">
                  {formatDateTimeUtc(data.metadata.monitor_updated_at)}
                </span>
                .
              </p>
            </Card>
          </div>

          {/* Granted Observe Views */}
          <Card>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="text-base font-semibold text-slate-50">
                  Accessible observation views (observe schema)
                </h3>
                <p className="mt-0.5 text-xs text-slate-400">
                  Queried live from PostgreSQL{" "}
                  <code className="text-slate-300">
                    information_schema.role_table_grants
                  </code>
                  . Custodian has zero write, DDL, or raw-payload access.
                </p>
              </div>
              <Badge tone="ok">{data.source.views.length} views granted</Badge>
            </div>
            {data.source.views.length === 0 ? (
              <p className="mt-3 text-xs text-slate-400">
                No granted views visible because the source database is{" "}
                {data.source.status}.
              </p>
            ) : (
              <div className="mt-4 grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
                {data.source.views.map((view) => (
                  <div
                    key={view.table_name}
                    className="flex items-center justify-between rounded-lg border border-slate-800/80 bg-slate-950/50 px-3 py-2 text-xs"
                  >
                    <span className="font-mono text-slate-200">
                      observe.{view.table_name}
                    </span>
                    <Badge tone="ok">
                      {Array.isArray(view.privileges)
                        ? view.privileges.join(", ")
                        : String(view.privileges)}
                    </Badge>
                  </div>
                ))}
              </div>
            )}
          </Card>

          {/* 11 Read-only Investigation Tools */}
          <Card>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="text-base font-semibold text-slate-50">
                  Read-only investigation tools ({data.tools.length})
                </h3>
                <p className="mt-0.5 text-xs text-slate-400">
                  Closed Pydantic-validated tool registry. No arbitrary SQL,
                  shell execution, HTTP fetch, or remediation tool exists.
                </p>
              </div>
              <Badge tone="ok">SELECT-only gateway</Badge>
            </div>
            <div className="mt-4 grid grid-cols-1 gap-2.5 md:grid-cols-2 xl:grid-cols-3">
              {data.tools.map((tool) => (
                <div
                  key={tool.name}
                  className="rounded-lg border border-slate-800/80 bg-slate-950/50 p-3 text-xs"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono font-semibold text-sky-300">
                      {tool.name}
                    </span>
                    <Badge tone="neutral">read-only</Badge>
                  </div>
                  <p className="mt-1.5 leading-5 text-slate-400">
                    {tool.summary}
                  </p>
                </div>
              ))}
            </div>
          </Card>

          {/* Recent artifacts & changes */}
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
            <Card>
              <h3 className="text-sm font-semibold text-slate-100">
                Registered component artifacts
              </h3>
              <p className="mt-0.5 text-xs text-slate-400">
                Latest version per component &amp; kind observed in LogiFlow
              </p>
              {data.source.artifacts.length === 0 ? (
                <p className="mt-3 text-xs text-slate-400">
                  No artifacts available.
                </p>
              ) : (
                <div className="mt-3 overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-slate-800 text-[11px] text-slate-400">
                      <tr>
                        <th className="py-2 pr-3 font-medium">Component</th>
                        <th className="py-2 pr-3 font-medium">Kind</th>
                        <th className="py-2 pr-3 font-medium">Version</th>
                        <th className="py-2 font-medium">SHA-256</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/70">
                      {data.source.artifacts.map((a) => (
                        <tr key={`${a.component_id}-${a.artifact_kind}`}>
                          <td className="py-2 pr-3 font-mono text-slate-200">
                            {a.component_id}
                          </td>
                          <td className="py-2 pr-3 text-slate-400">
                            {humanizeCode(a.artifact_kind)}
                          </td>
                          <td className="py-2 pr-3 font-mono text-slate-200">
                            {a.version}
                          </td>
                          <td className="py-2 font-mono text-slate-400">
                            {a.sha256_prefix}…
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </Card>

            <Card>
              <h3 className="text-sm font-semibold text-slate-100">
                Recent observed changes
              </h3>
              <p className="mt-0.5 text-xs text-slate-400">
                Sanitized revision records from{" "}
                <code className="text-slate-300">observe.changes</code>
              </p>
              {data.source.recent_changes.length === 0 ? (
                <p className="mt-3 text-xs text-slate-400">
                  No recorded changes visible.
                </p>
              ) : (
                <ul className="mt-3 divide-y divide-slate-800/70 text-xs">
                  {data.source.recent_changes.slice(0, 6).map((ch) => (
                    <li key={ch.change_id} className="py-2">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-mono font-medium text-slate-200">
                          {ch.component_id}
                        </span>
                        <span className="font-mono text-[11px] text-slate-500">
                          {formatDateTimeUtc(ch.effective_at)}
                        </span>
                      </div>
                      <p className="mt-0.5 text-slate-400">{ch.description}</p>
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          </div>

          {/* Honest Not-Implemented Integrations */}
          <Card>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="text-base font-semibold text-slate-50">
                  Not implemented or disabled integrations
                </h3>
                <p className="mt-0.5 text-xs text-slate-400">
                  Listed explicitly for transparency. None of these are active
                  or claimed functional in Level 1.
                </p>
              </div>
              <Badge tone="neutral">Not connected</Badge>
            </div>
            <div className="mt-4 grid grid-cols-1 gap-3 md:grid-cols-2">
              {data.unimplemented_integrations.map((item) => (
                <div
                  key={item.id}
                  className="rounded-lg border border-dashed border-slate-800 bg-slate-950/35 p-3.5 text-xs"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-medium text-slate-300">
                      {item.name}
                    </span>
                    <Badge tone="neutral">{humanizeCode(item.status)}</Badge>
                  </div>
                  <p className="mt-1 text-[11px] leading-5 text-slate-500">
                    {item.category} · {item.reason}
                  </p>
                </div>
              ))}
            </div>
          </Card>
        </>
      )}
    </div>
  );
}
