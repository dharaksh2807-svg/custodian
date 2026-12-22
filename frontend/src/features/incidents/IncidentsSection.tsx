import { useEffect, useRef, useState } from "react";
import { fetchIncidents } from "../../api/client";
import type { IncidentItem } from "../../types/api";
import {
  RETAINED_DEMO_RECORDS,
  formatDateTimeUtc,
  getEffectiveIncidentStatus,
  severityTone,
  shortId,
} from "../../lib/format";
import { IncidentDetail } from "./IncidentDetail";
import { PortableCases } from "./PortableCases";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorBanner,
  Icons,
  LoadingBlock,
  SectionHeader,
  cn,
} from "../../components/ui/primitives";

type IncidentMode = "incidents" | "portable";

export function IncidentsSection({
  selectedJobId,
  onSelectJob,
  initialIncidents,
}: {
  selectedJobId: string | null;
  onSelectJob: (jobId: string | null) => void;
  initialIncidents?: IncidentItem[] | null;
}) {
  const [mode, setMode] = useState<IncidentMode>("incidents");
  const [items, setItems] = useState<IncidentItem[] | null>(
    initialIncidents ?? null,
  );
  const [totalMatching, setTotalMatching] = useState<number>(0);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const [query, setQuery] = useState("");
  const [severity, setSeverity] = useState("");
  const [outcome, setOutcome] = useState("");
  const [componentId, setComponentId] = useState("");
  const [runScope, setRunScope] = useState<"all" | "active" | "historical">("all");
  const [refreshTick, setRefreshTick] = useState(0);
  const selectedJobRef = useRef(selectedJobId);
  selectedJobRef.current = selectedJobId;

  useEffect(() => {
    const controller = new AbortController();
    const timerHandle = setTimeout(async () => {
      setLoading(true);
      try {
        const res = await fetchIncidents(
          {
            limit: 100,
            q: query || undefined,
            severity: severity || undefined,
            outcome: outcome || undefined,
            component_id: componentId || undefined,
            run_scope: runScope,
          },
          controller.signal,
        );
        if (!controller.signal.aborted) {
          setItems(res.items);
          setTotalMatching(res.total_matching ?? res.items.length);
          setError(null);
          if (!selectedJobRef.current) {
            const preferred =
              res.items.find(
                (i) => i.investigation_id === RETAINED_DEMO_RECORDS.t01.jobId,
              )?.investigation_id ??
              res.items.find((i) => i.investigation_id)?.investigation_id ??
              null;
            if (preferred) onSelectJob(preferred);
          }
        }
      } catch {
        if (!controller.signal.aborted) {
          setError(
            "Live incident data is unavailable. Previously loaded data may be stale.",
          );
        }
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }, query ? 180 : 0);

    return () => {
      clearTimeout(timerHandle);
      controller.abort();
    };
  }, [query, severity, outcome, componentId, runScope, refreshTick, onSelectJob]);

  function clearFilters() {
    setQuery("");
    setSeverity("");
    setOutcome("");
    setComponentId("");
    setRunScope("all");
  }

  const hasFilters = Boolean(
    query || severity || outcome || componentId || runScope !== "all",
  );

  return (
    <div className="space-y-5">
      <SectionHeader
        title="Incidents"
        subtitle="Searchable incident history with one-screen verified RCA, causal chains, evidence, and traces."
        action={
          <>
            <div
              role="group"
              aria-label="Incident source view"
              className="inline-flex rounded-lg border border-slate-800 bg-slate-950/70 p-0.5"
            >
              <button
                type="button"
                aria-pressed={mode === "incidents"}
                onClick={() => setMode("incidents")}
                className={cn(
                  "rounded-md px-3 py-1 text-xs font-medium transition",
                  mode === "incidents"
                    ? "bg-slate-800 text-slate-50"
                    : "text-slate-400 hover:text-slate-200",
                )}
              >
                Live &amp; Historical
              </button>
              <button
                type="button"
                aria-pressed={mode === "portable"}
                onClick={() => setMode("portable")}
                className={cn(
                  "rounded-md px-3 py-1 text-xs font-medium transition",
                  mode === "portable"
                    ? "bg-slate-800 text-slate-50"
                    : "text-slate-400 hover:text-slate-200",
                )}
              >
                Offline Snapshots
              </button>
            </div>
            {mode === "incidents" && (
              <Button
                size="sm"
                onClick={() => setRefreshTick((n) => n + 1)}
                disabled={loading}
              >
                {Icons.refresh}
                Refresh
              </Button>
            )}
          </>
        }
      />

      {mode === "portable" ? (
        <PortableCases />
      ) : (
        <>
          {/* Search & filter bar */}
          <Card className="p-3.5 space-y-3">
            <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-[minmax(0,1fr)_130px_150px_165px_140px]">
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search title, component, metric, or UUID…"
                aria-label="Search incidents"
                className="w-full rounded-lg border border-slate-700/80 bg-slate-950/70 px-3 py-1.5 text-xs text-slate-100 placeholder:text-slate-500 focus:border-sky-500 focus:outline-none"
              />
              <select
                aria-label="Filter by severity"
                value={severity}
                onChange={(e) => setSeverity(e.target.value)}
                className="rounded-lg border border-slate-700/80 bg-slate-950/70 px-2.5 py-1.5 text-xs text-slate-200 focus:border-sky-500 focus:outline-none"
              >
                <option value="">All severities</option>
                <option value="critical">Critical</option>
                <option value="high">High</option>
                <option value="medium">Medium</option>
                <option value="low">Low</option>
                <option value="info">Info</option>
              </select>
              <select
                aria-label="Filter by outcome"
                value={outcome}
                onChange={(e) => setOutcome(e.target.value)}
                className="rounded-lg border border-slate-700/80 bg-slate-950/70 px-2.5 py-1.5 text-xs text-slate-200 focus:border-sky-500 focus:outline-none"
              >
                <option value="">All outcomes</option>
                <option value="diagnosed">Diagnosed</option>
                <option value="inconclusive">Inconclusive</option>
                <option value="unverified">Unverified draft</option>
                <option value="open">Open (no job)</option>
                <option value="interrupted">Interrupted</option>
              </select>
              <select
                aria-label="Filter by component"
                value={componentId}
                onChange={(e) => setComponentId(e.target.value)}
                className="rounded-lg border border-slate-700/80 bg-slate-950/70 px-2.5 py-1.5 text-xs text-slate-200 focus:border-sky-500 focus:outline-none"
              >
                <option value="">All components</option>
                <option value="source_api">source_api</option>
                <option value="raw_ingest">raw_ingest</option>
                <option value="contract_validate">contract_validate</option>
                <option value="normalize_transform">normalize_transform</option>
                <option value="tracking_mart">tracking_mart</option>
              </select>
              <select
                aria-label="Filter by run scope"
                value={runScope}
                onChange={(e) =>
                  setRunScope(e.target.value as "all" | "active" | "historical")
                }
                className="rounded-lg border border-slate-700/80 bg-slate-950/70 px-2.5 py-1.5 text-xs text-slate-200 focus:border-sky-500 focus:outline-none"
              >
                <option value="all">All runs</option>
                <option value="active">Active run only</option>
                <option value="historical">Historical only</option>
              </select>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="text-[11px] text-slate-500">Quick jump:</span>
                <Button
                  size="sm"
                  variant="ghost"
                  className="text-emerald-300"
                  onClick={() => onSelectJob(RETAINED_DEMO_RECORDS.t01.jobId)}
                >
                  Accepted T01 (100/100)
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  className="text-amber-200"
                  onClick={() =>
                    onSelectJob(RETAINED_DEMO_RECORDS.t02Latest.jobId)
                  }
                >
                  Latest T02 (503)
                </Button>
                {hasFilters && (
                  <Button size="sm" variant="ghost" onClick={clearFilters}>
                    Clear filters
                  </Button>
                )}
              </div>
              <span className="text-[11px] text-slate-400 tabular-nums">
                {items ? `${totalMatching} matching` : "Loading…"}
              </span>
            </div>
          </Card>

          {error && <ErrorBanner message={error} />}

          {/* Responsive Master-Detail Grid */}
          <div className="grid grid-cols-1 items-start gap-5 xl:grid-cols-[380px_minmax(0,1fr)]">
            <Card className="p-0 overflow-hidden">
              <div className="flex items-center justify-between border-b border-slate-800 px-4 py-3">
                <h3 className="text-sm font-semibold text-slate-100">
                  Detected incidents
                </h3>
                <span className="text-[11px] text-slate-400 tabular-nums">
                  {items?.length ?? 0} loaded
                </span>
              </div>

              {items === null && !error && (
                <div className="p-4">
                  <LoadingBlock label="Loading incident history…" />
                </div>
              )}

              {items && items.length === 0 && (
                <div className="p-4">
                  <EmptyState
                    title="No detected incidents match."
                    description={
                      hasFilters
                        ? "Adjust your search or filter selections to view retained incidents."
                        : "No detected incidents in this page."
                    }
                    action={
                      hasFilters ? (
                        <Button size="sm" onClick={clearFilters}>
                          Clear filters
                        </Button>
                      ) : undefined
                    }
                  />
                </div>
              )}

              {items && items.length > 0 && (
                <ul className="max-h-[76vh] divide-y divide-slate-800/80 overflow-y-auto">
                  {items.map((i) => {
                    const eff = getEffectiveIncidentStatus(i);
                    const isSelected =
                      Boolean(i.investigation_id) &&
                      selectedJobId === i.investigation_id;
                    const isT01 =
                      i.investigation_id === RETAINED_DEMO_RECORDS.t01.jobId;
                    const isT02 =
                      i.investigation_id ===
                      RETAINED_DEMO_RECORDS.t02Latest.jobId;

                    return (
                      <li
                        key={i.incident_id}
                        data-investigation={i.investigation_id ?? undefined}
                        className={cn(
                          "px-4 py-3 transition",
                          isSelected
                            ? "border-l-2 border-l-sky-400 bg-sky-950/20"
                            : "hover:bg-slate-800/25",
                        )}
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div className="flex flex-wrap items-center gap-1.5">
                            <Badge tone={severityTone(i.severity)}>
                              {i.severity}
                            </Badge>
                            <Badge tone={eff.tone}>{eff.label}</Badge>
                            {isT01 && <Badge tone="info">T01</Badge>}
                            {isT02 && <Badge tone="warn">T02 · 503</Badge>}
                          </div>
                          <span className="font-mono text-[10px] text-slate-500">
                            {i.is_active_run ? "active" : "historical"}
                          </span>
                        </div>

                        <p className="mt-1.5 text-sm font-medium text-slate-100 leading-5">
                          {i.title}
                        </p>

                        <div className="mt-1 flex flex-wrap items-center gap-x-2 gap-y-0.5 text-[11px] text-slate-400 tabular-nums">
                          <span className="font-mono">{i.component_id}</span>
                          <span>·</span>
                          <span>
                            {i.metric_name}: {String(i.observed)}
                            {i.baseline !== null ? ` (base ${String(i.baseline)})` : ""}
                          </span>
                        </div>

                        <div className="mt-1.5 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500">
                          <span>
                            Impact: Unknown ·{" "}
                            {i.tool_count !== null && i.tool_count !== undefined
                              ? `${i.tool_count} tools`
                              : "no job"}
                            {i.provider_mode ? ` · ${i.provider_mode}` : ""}
                          </span>
                          <span className="font-mono text-[10px]">
                            {shortId(i.source_run_id)} ·{" "}
                            {formatDateTimeUtc(i.opened_at).slice(0, 16)}
                          </span>
                        </div>

                        {i.investigation_id && (
                          <div className="mt-2">
                            <Button
                              size="sm"
                              variant={isSelected ? "primary" : "default"}
                              onClick={() => onSelectJob(i.investigation_id)}
                            >
                              {isSelected
                                ? "Viewing investigation"
                                : "Review investigation"}
                            </Button>
                          </div>
                        )}
                      </li>
                    );
                  })}
                </ul>
              )}
            </Card>

            <div className="min-w-0">
              {selectedJobId ? (
                <IncidentDetail key={selectedJobId} jobId={selectedJobId} />
              ) : (
                <Card>
                  <EmptyState
                    title="Select an investigated incident"
                    description="Choose an incident from the list to inspect its verified root-cause summary, causal chain, evidence snapshots, and investigation trace."
                  />
                </Card>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
