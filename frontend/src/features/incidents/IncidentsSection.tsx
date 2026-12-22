import { useEffect, useMemo, useRef, useState } from "react";
import { fetchIncidents } from "../../api/client";
import type { IncidentItem } from "../../types/api";
import {
  RETAINED_DEMO_RECORDS,
  formatDateShort,
  getEffectiveIncidentStatus,
  humanIncidentTitle,
  severityRank,
  shortId,
} from "../../lib/format";
import { IncidentDetail } from "./IncidentDetail";
import { PortableCases } from "./PortableCases";
import {
  Button,
  EmptyState,
  Icons,
  LoadingRow,
  Notice,
  PageTitle,
  Panel,
  SeverityMark,
  StatusMark,
  cn,
} from "../../components/ui/primitives";

type IncidentMode = "incidents" | "portable";
type SortOrder = "newest" | "severity" | "confidence";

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
  const [sortOrder, setSortOrder] = useState<SortOrder>("newest");
  const [refreshTick, setRefreshTick] = useState(0);

  const selectedJobRef = useRef(selectedJobId);
  selectedJobRef.current = selectedJobId;
  const searchInputRef = useRef<HTMLInputElement>(null);
  const listRef = useRef<HTMLUListElement>(null);

  // Press "/" outside form inputs to jump straight to incident search.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (
        e.key === "/" &&
        mode === "incidents" &&
        document.activeElement?.tagName !== "INPUT" &&
        document.activeElement?.tagName !== "TEXTAREA" &&
        document.activeElement?.tagName !== "SELECT"
      ) {
        e.preventDefault();
        searchInputRef.current?.focus();
      }
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [mode]);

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
            "Live incident data is unavailable. Previously loaded rows may be stale.",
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

  const sortedItems = useMemo(() => {
    if (!items) return null;
    const copy = [...items];
    if (sortOrder === "severity") {
      copy.sort((a, b) => severityRank(b.severity) - severityRank(a.severity));
    } else if (sortOrder === "confidence") {
      copy.sort(
        (a, b) =>
          (b.latest_confidence_score ?? -1) - (a.latest_confidence_score ?? -1),
      );
    }
    return copy;
  }, [items, sortOrder]);

  // Keep the selected incident row visible inside the scrollable master list without scrolling the window.
  useEffect(() => {
    const listEl = listRef.current;
    if (!selectedJobId || !listEl) return;
    const itemEl = listEl.querySelector<HTMLElement>(
      `[data-investigation="${CSS.escape(selectedJobId)}"]`,
    );
    if (!itemEl) return;
    const listRect = listEl.getBoundingClientRect();
    const itemRect = itemEl.getBoundingClientRect();
    if (itemRect.top < listRect.top) {
      listEl.scrollTop -= listRect.top - itemRect.top + 8;
    } else if (itemRect.bottom > listRect.bottom) {
      listEl.scrollTop += itemRect.bottom - listRect.bottom + 8;
    }
  }, [selectedJobId, sortedItems?.length]);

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

  function onRowKeyDown(e: React.KeyboardEvent, jobId: string) {
    if (!sortedItems) return;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      const investigated = sortedItems
        .map((i) => i.investigation_id)
        .filter((id): id is string => Boolean(id));
      const idx = investigated.indexOf(jobId);
      if (idx < 0) return;
      e.preventDefault();
      const targetIdx =
        e.key === "ArrowDown"
          ? Math.min(investigated.length - 1, idx + 1)
          : Math.max(0, idx - 1);
      const next = investigated[targetIdx];
      if (next) {
        onSelectJob(next);
        const btn = listRef.current?.querySelector<HTMLButtonElement>(
          `[data-investigation="${CSS.escape(next)}"] button`,
        );
        btn?.focus();
      }
    }
  }

  const selectClass =
    "h-8 rounded-md border border-[#CFD7E0] bg-white px-2.5 text-xs text-[#17212B] transition-colors hover:border-[#A8B4C2] focus:border-[#0F6A6E] focus:outline-none";

  return (
    <div className="space-y-4">
      <PageTitle
        title="Incidents"
        description="Search incident history and inspect host-verified root-cause evidence, causal chains, and execution traces."
        actions={
          mode === "incidents" ? (
            <Button
              size="sm"
              onClick={() => setRefreshTick((n) => n + 1)}
              disabled={loading}
            >
              {Icons.refresh}
              Refresh
            </Button>
          ) : undefined
        }
      />

      {/* Underline Mode Tabs */}
      <div
        role="tablist"
        aria-label="Incident source view"
        className="flex gap-5 border-b border-[#DDE3EA]"
      >
        <button
          type="button"
          role="tab"
          aria-selected={mode === "incidents"}
          onClick={() => setMode("incidents")}
          className={cn(
            "-mb-px border-b-2 pb-2.5 text-[13px] font-medium transition-colors",
            mode === "incidents"
              ? "border-[#0F6A6E] text-[#0F6A6E]"
              : "border-transparent text-[#576675] hover:text-[#17212B]",
          )}
        >
          Incidents &amp; investigations
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={mode === "portable"}
          onClick={() => setMode("portable")}
          className={cn(
            "-mb-px border-b-2 pb-2.5 text-[13px] font-medium transition-colors",
            mode === "portable"
              ? "border-[#0F6A6E] text-[#0F6A6E]"
              : "border-transparent text-[#576675] hover:text-[#17212B]",
          )}
        >
          Offline snapshots
        </button>
      </div>

      {mode === "portable" ? (
        <PortableCases />
      ) : (
        <>
          {/* Elevated Compact Filter Toolbar */}
          <Panel className="p-3 space-y-2.5">
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-[minmax(0,1fr)_122px_138px_162px_124px_126px]">
              <div className="relative">
                <span className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-[#758494]">
                  {Icons.search}
                </span>
                <input
                  ref={searchInputRef}
                  type="search"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="Search title, component, metric, or UUID"
                  aria-label="Search incidents"
                  className="h-8 w-full rounded-md border border-[#CFD7E0] bg-white pl-8 pr-8 text-xs text-[#17212B] placeholder:text-[#6B7A8A] transition-colors hover:border-[#A8B4C2] focus:border-[#0F6A6E] focus:outline-none"
                />
                {!query && (
                  <kbd
                    aria-hidden="true"
                    className="pointer-events-none absolute right-2 top-1/2 hidden -translate-y-1/2 rounded border border-[#DDE3EA] bg-[#F4F6F8] px-1.5 py-px font-mono text-[10px] text-[#576675] sm:inline-block"
                  >
                    /
                  </kbd>
                )}
              </div>
              <select
                aria-label="Filter by severity"
                value={severity}
                onChange={(e) => setSeverity(e.target.value)}
                className={selectClass}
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
                className={selectClass}
              >
                <option value="">All outcomes</option>
                <option value="diagnosed">Verified</option>
                <option value="inconclusive">Inconclusive</option>
                <option value="unverified">Unverified</option>
                <option value="open">Uninvestigated</option>
                <option value="interrupted">Interrupted</option>
              </select>
              <select
                aria-label="Filter by component"
                value={componentId}
                onChange={(e) => setComponentId(e.target.value)}
                className={selectClass}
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
                className={selectClass}
              >
                <option value="all">All runs</option>
                <option value="active">Current run</option>
                <option value="historical">Historical</option>
              </select>
              <select
                aria-label="Sort incidents"
                value={sortOrder}
                onChange={(e) => setSortOrder(e.target.value as SortOrder)}
                className={selectClass}
              >
                <option value="newest">Sort: Newest</option>
                <option value="severity">Sort: Severity</option>
                <option value="confidence">Sort: Score</option>
              </select>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[#E6EBF0] pt-2 text-xs">
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-[11px] font-medium text-[#576675]">
                  Quick jump
                </span>
                <button
                  type="button"
                  onClick={() => onSelectJob(RETAINED_DEMO_RECORDS.t01.jobId)}
                  className={cn(
                    "inline-flex items-center gap-1 rounded border px-2 py-0.5 text-[11px] font-medium transition-colors",
                    selectedJobId === RETAINED_DEMO_RECORDS.t01.jobId
                      ? "border-[#B4D6D8] bg-[#ECF6F6] text-[#0F6A6E]"
                      : "border-[#DDE3EA] bg-[#F8FAFB] text-[#455464] hover:border-[#B4D6D8] hover:text-[#0F6A6E]",
                  )}
                >
                  Accepted T01 (100/100)
                </button>
                <button
                  type="button"
                  onClick={() =>
                    onSelectJob(RETAINED_DEMO_RECORDS.t02Latest.jobId)
                  }
                  className={cn(
                    "inline-flex items-center gap-1 rounded border px-2 py-0.5 text-[11px] font-medium transition-colors",
                    selectedJobId === RETAINED_DEMO_RECORDS.t02Latest.jobId
                      ? "border-[#F5C2CA] bg-[#FFF3F4] text-[#9E1C36]"
                      : "border-[#DDE3EA] bg-[#F8FAFB] text-[#455464] hover:border-[#F5C2CA] hover:text-[#9E1C36]",
                  )}
                >
                  Latest T02 (503)
                </button>
                {hasFilters && (
                  <Button variant="link" size="sm" onClick={clearFilters}>
                    Clear filters
                  </Button>
                )}
              </div>
              <span className="text-[11px] font-medium text-[#576675] tabular-nums">
                {sortedItems ? `${totalMatching} matching` : "Loading…"}
              </span>
            </div>
          </Panel>

          {error && (
            <Notice tone="error" role="alert">
              {error}
            </Notice>
          )}

          {/* Master-Detail Investigation Workspace */}
          <div className="grid grid-cols-1 items-start gap-5 xl:grid-cols-[348px_minmax(0,1fr)]">
            <Panel className="overflow-hidden xl:sticky xl:top-[68px]">
              <div className="flex items-center justify-between border-b border-[#E6EBF0] bg-[#F8FAFB] px-4 py-2.5">
                <h2 className="text-xs font-semibold tracking-[0.01em] text-[#17212B]">
                  Detected incidents
                </h2>
                <span className="rounded bg-[#E6EBF0] px-1.5 py-0.5 text-[10.5px] font-medium text-[#455464] tabular-nums">
                  {sortedItems?.length ?? 0}
                </span>
              </div>

              {sortedItems === null && !error && (
                <div className="px-4">
                  <LoadingRow label="Loading incident history…" />
                </div>
              )}

              {sortedItems && sortedItems.length === 0 && (
                <div className="p-4">
                  <EmptyState
                    title="No detected incidents match."
                    description={
                      hasFilters
                        ? "Adjust your search or filters to view retained incidents."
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

              {sortedItems && sortedItems.length > 0 && (
                <ul
                  ref={listRef}
                  role="listbox"
                  aria-label="Incident list"
                  className="max-h-[420px] divide-y divide-[#E6EBF0] overflow-y-auto xl:max-h-[calc(100vh-164px)]"
                >
                  {sortedItems.map((i) => {
                    const eff = getEffectiveIncidentStatus(i);
                    const isSelected =
                      Boolean(i.investigation_id) &&
                      selectedJobId === i.investigation_id;
                    const isT01 =
                      i.investigation_id === RETAINED_DEMO_RECORDS.t01.jobId;
                    const isT02 =
                      i.investigation_id ===
                      RETAINED_DEMO_RECORDS.t02Latest.jobId;
                    const clickable = Boolean(i.investigation_id);

                    const content = (
                      <>
                        <div className="flex items-center justify-between gap-2">
                          <SeverityMark severity={i.severity} />
                          <span className="font-mono text-[10.5px] text-[#576675] tabular-nums whitespace-nowrap">
                            {formatDateShort(i.opened_at)}
                          </span>
                        </div>
                        <p className="mt-1 flex flex-wrap items-center gap-1.5 text-[13px] font-semibold text-[#17212B] leading-5">
                          <span>{humanIncidentTitle(i)}</span>
                          {isT01 && (
                            <span className="rounded border border-[#B4D6D8] bg-[#ECF6F6] px-1 py-px font-mono text-[9.5px] font-semibold text-[#0F6A6E]">
                              T01
                            </span>
                          )}
                          {isT02 && (
                            <span className="rounded border border-[#F5C2CA] bg-[#FFF3F4] px-1 py-px font-mono text-[9.5px] font-semibold text-[#9E1C36]">
                              T02
                            </span>
                          )}
                        </p>
                        <p className="mt-0.5 truncate font-mono text-[10.5px] text-[#576675]">
                          {i.component_id} · {i.metric_name}
                        </p>
                        <div className="mt-2 flex items-center justify-between gap-2 text-[11px]">
                          <StatusMark tone={eff.tone}>{eff.label}</StatusMark>
                          <span className="font-mono text-[10px] text-[#576675]">
                            {i.is_active_run ? "current" : "hist"} ·{" "}
                            {shortId(i.source_run_id, 6)}
                          </span>
                        </div>
                      </>
                    );

                    return (
                      <li
                        key={i.incident_id}
                        data-investigation={i.investigation_id ?? undefined}
                        className={cn(
                          "border-l-[3px] transition-colors",
                          isSelected
                            ? "border-l-[#0F6A6E] bg-[#ECF6F6]/70"
                            : "border-l-transparent bg-white",
                        )}
                      >
                        {clickable ? (
                          <button
                            type="button"
                            role="option"
                            aria-selected={isSelected}
                            onKeyDown={(e) =>
                              onRowKeyDown(e, i.investigation_id!)
                            }
                            onClick={() => onSelectJob(i.investigation_id)}
                            className="w-full px-4 py-3 text-left transition-colors hover:bg-[#F5F7F9]/80"
                          >
                            {content}
                          </button>
                        ) : (
                          <div className="px-4 py-3 opacity-80">{content}</div>
                        )}
                      </li>
                    );
                  })}
                </ul>
              )}
            </Panel>

            <div className="min-w-0">
              {selectedJobId ? (
                <IncidentDetail key={selectedJobId} jobId={selectedJobId} />
              ) : (
                <Panel className="p-6">
                  <EmptyState
                    title="Select an investigated incident"
                    description="Choose any investigated row from the left list to inspect its verified RCA summary, causal chain, evidence snapshots, and execution trace."
                  />
                </Panel>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
