import { useEffect, useMemo, useRef, useState } from "react";
import { fetchIncidents } from "../../api/client";
import type { IncidentItem } from "../../types/api";
import {
  formatDateShort,
  formatIncidentShortcutLabel,
  getEffectiveIncidentStatus,
  humanIncidentTitle,
  selectKeyIncidents,
  severityRank,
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
  initialDetailTab,
  providerMode = null,
  operatorAuthConfigured = null,
}: {
  selectedJobId: string | null;
  onSelectJob: (jobId: string | null) => void;
  initialIncidents?: IncidentItem[] | null;
  initialDetailTab?: "summary" | "remediation";
  providerMode?: string | null;
  operatorAuthConfigured?: boolean | null;
}) {
  const [mode, setMode] = useState<IncidentMode>("incidents");
  const [items, setItems] = useState<IncidentItem[] | null>(
    initialIncidents ?? null,
  );
  const [unfilteredSnapshot, setUnfilteredSnapshot] = useState<IncidentItem[] | null>(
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
  const [showMoreFilters, setShowMoreFilters] = useState(false);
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
          const isUnfiltered = !query && !severity && !outcome && !componentId && runScope === "all";
          if (isUnfiltered) setUnfilteredSnapshot(res.items);
          setError(null);
          if (!selectedJobRef.current) {
            const { acceptedT01, latestT02 } = selectKeyIncidents(res.items);
            const preferred =
              acceptedT01?.investigation_id ??
              latestT02?.investigation_id ??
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

  // Keep the selected row visible inside the scrollable list without moving the window.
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
    setSortOrder("newest");
  }

  const extraFilterCount =
    (componentId ? 1 : 0) +
    (runScope !== "all" ? 1 : 0) +
    (sortOrder !== "newest" ? 1 : 0);

  const { acceptedT01, latestT02 } = useMemo(
    () => selectKeyIncidents(unfilteredSnapshot ?? items),
    [unfilteredSnapshot, items],
  );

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
    "h-9 rounded-md border border-[#CFD7E0] bg-white px-3 text-[13px] text-[#141E26] transition-colors hover:border-[#AEBAC6] focus:border-[#0F6A6E] focus:outline-none";

  return (
    <div className="space-y-6">
      <PageTitle
        title="Incidents"
        description="Rapidly triage anomalies and inspect host-verified root-cause evidence."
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

      {/* Mode Tabs */}
      <div
        role="tablist"
        aria-label="Incident source view"
        className="flex gap-6 border-b border-[#E0E6EC]"
      >
        <button
          type="button"
          role="tab"
          aria-selected={mode === "incidents"}
          onClick={() => setMode("incidents")}
          className={cn(
            "-mb-px border-b-2 pb-2.5 text-[14px] font-medium transition-colors",
            mode === "incidents"
              ? "border-[#0F6A6E] text-[#0F6A6E]"
              : "border-transparent text-[#5A6A79] hover:text-[#141E26]",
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
            "-mb-px border-b-2 pb-2.5 text-[14px] font-medium transition-colors",
            mode === "portable"
              ? "border-[#0F6A6E] text-[#0F6A6E]"
              : "border-transparent text-[#5A6A79] hover:text-[#141E26]",
          )}
        >
          Offline snapshots
        </button>
      </div>

      {mode === "portable" ? (
        <PortableCases />
      ) : (
        <>
          {/* Calm open filter bar — no extra surrounding box */}
          <div className="space-y-3">
            <div className="flex flex-wrap items-center gap-2.5">
              <div className="relative min-w-[220px] flex-1">
                <span className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[#758494]">
                  {Icons.search}
                </span>
                <input
                  ref={searchInputRef}
                  type="search"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="Search incidents, components, or UUID"
                  aria-label="Search incidents"
                  className="h-9 w-full rounded-md border border-[#CFD7E0] bg-white pl-9 pr-9 text-[13.5px] text-[#141E26] placeholder:text-[#6B7A8A] transition-colors hover:border-[#AEBAC6] focus:border-[#0F6A6E] focus:outline-none"
                />
                {!query && (
                  <kbd
                    aria-hidden="true"
                    className="pointer-events-none absolute right-2.5 top-1/2 hidden -translate-y-1/2 rounded bg-[#EEF2F4] px-1.5 py-0.5 font-mono text-[11px] text-[#5A6A79] sm:inline-block"
                  >
                    /
                  </kbd>
                )}
              </div>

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

              <Button
                size="md"
                onClick={() => setShowMoreFilters((s) => !s)}
                ariaLabel="Toggle additional filters"
                className={cn(
                  (showMoreFilters || extraFilterCount > 0) &&
                    "border-[#B4D6D8] bg-[#ECF6F6] text-[#0F6A6E]",
                )}
              >
                {Icons.filter}
                <span>
                  Filters{extraFilterCount > 0 ? ` (${extraFilterCount})` : ""}
                </span>
              </Button>
            </div>

            {showMoreFilters && (
              <div className="flex flex-wrap items-center gap-2.5 pt-0.5">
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
            )}

            <div className="flex flex-wrap items-center justify-between gap-2 text-[13px]">
              <div className="flex flex-wrap items-center gap-3">
                {(acceptedT01?.investigation_id || latestT02?.investigation_id) && (
                  <span className="text-[#5A6A79]">Jump to:</span>
                )}
                {acceptedT01?.investigation_id && (
                  <button
                    type="button"
                    onClick={() => onSelectJob(acceptedT01.investigation_id!)}
                    className={cn(
                      "font-medium transition-colors hover:underline",
                      selectedJobId === acceptedT01.investigation_id
                        ? "text-[#0F6A6E] underline underline-offset-4"
                        : "text-[#3F4E5E] hover:text-[#0F6A6E]",
                    )}
                  >
                    {formatIncidentShortcutLabel("T01", acceptedT01)}
                  </button>
                )}
                {latestT02?.investigation_id && (
                  <button
                    type="button"
                    onClick={() => onSelectJob(latestT02.investigation_id!)}
                    className={cn(
                      "font-medium transition-colors hover:underline",
                      selectedJobId === latestT02.investigation_id
                        ? latestT02.latest_verification_outcome === "diagnosed"
                          ? "text-[#0F6A6E] underline underline-offset-4"
                          : "text-[#9E1C36] underline underline-offset-4"
                        : "text-[#3F4E5E] hover:text-[#0F6A6E]",
                    )}
                  >
                    {formatIncidentShortcutLabel("Latest T02", latestT02)}
                  </button>
                )}
                {hasFilters && (
                  <Button variant="link" size="sm" onClick={clearFilters}>
                    Clear filters
                  </Button>
                )}
              </div>
              <span className="text-[12.5px] text-[#5A6A79] tabular-nums">
                {sortedItems ? `${totalMatching} incidents` : "Loading…"}
              </span>
            </div>
          </div>

          {error && (
            <Notice tone="error" role="alert">
              {error}
            </Notice>
          )}

          {/* Master-Detail Investigation Workspace */}
          <div className="grid grid-cols-1 items-start gap-6 xl:grid-cols-[324px_minmax(0,1fr)]">
            <Panel className="overflow-hidden xl:sticky xl:top-[76px]">
              <div className="flex items-center justify-between border-b border-[#EAEEF2] px-4 py-3">
                <h2 className="text-[13.5px] font-semibold text-[#141E26]">
                  Detected incidents
                </h2>
                <span className="text-[12.5px] text-[#5A6A79] tabular-nums">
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
                  className="max-h-[420px] divide-y divide-[#EAEEF2] overflow-y-auto xl:max-h-[calc(100vh-170px)]"
                >
                  {sortedItems.map((i) => {
                    const eff = getEffectiveIncidentStatus(i);
                    const isSelected =
                      Boolean(i.investigation_id) &&
                      selectedJobId === i.investigation_id;
                    const isT01 = Boolean(
                      acceptedT01?.investigation_id &&
                        i.investigation_id === acceptedT01.investigation_id,
                    );
                    const isT02 = Boolean(
                      latestT02?.investigation_id &&
                        i.investigation_id === latestT02.investigation_id,
                    );
                    const providerLabel =
                      i.actual_provider ?? i.requested_provider ?? null;
                    const clickable = Boolean(i.investigation_id);

                    const content = (
                      <div className="space-y-1.5">
                        {/* Line 1: Title + timestamp */}
                        <div className="flex items-start justify-between gap-2">
                          <p className="text-[13.5px] font-semibold leading-5 text-[#141E26]">
                            {humanIncidentTitle(i)}
                            {isT01 && (
                              <span className="ml-1.5 rounded bg-[#ECF6F6] px-1.5 py-px text-[11px] font-semibold text-[#0F6A6E]">
                                T01
                              </span>
                            )}
                            {isT02 && (
                              <span
                                className={cn(
                                  "ml-1.5 rounded px-1.5 py-px text-[11px] font-semibold",
                                  eff.tone === "ok"
                                    ? "bg-[#ECF6F6] text-[#0F6A6E]"
                                    : "bg-[#FFF4F5] text-[#9E1C36]",
                                )}
                              >
                                Latest T02
                              </span>
                            )}
                          </p>
                          <span className="shrink-0 pt-0.5 text-[12px] text-[#5A6A79] tabular-nums whitespace-nowrap">
                            {formatDateShort(i.opened_at).slice(0, 6)}
                          </span>
                        </div>

                        {/* Line 2: Component + actual provider when present */}
                        <p className="truncate text-[12.5px] text-[#5A6A79]">
                          {i.component_id}
                          {providerLabel ? ` · ${providerLabel}` : ""}
                        </p>

                        {/* Line 3: Verdict status + severity */}
                        <div className="flex items-center justify-between gap-2 pt-0.5">
                          <StatusMark tone={eff.tone} className="text-[12px]">
                            {eff.label}
                          </StatusMark>
                          <SeverityMark severity={i.severity} />
                        </div>
                      </div>
                    );

                    return (
                      <li
                        key={i.incident_id}
                        data-investigation={i.investigation_id ?? undefined}
                        className={cn(
                          "border-l-[3px] transition-colors",
                          isSelected
                            ? "border-l-[#0F6A6E] bg-[#F2F8F8]"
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
                            className="w-full px-4 py-3.5 text-left transition-colors hover:bg-[#F6F8F9]"
                          >
                            {content}
                          </button>
                        ) : (
                          <div className="px-4 py-3.5 opacity-75">{content}</div>
                        )}
                      </li>
                    );
                  })}
                </ul>
              )}
            </Panel>

            <div className="min-w-0">
              {selectedJobId ? (
                <IncidentDetail
                  key={selectedJobId}
                  jobId={selectedJobId}
                  initialTab={initialDetailTab}
                  providerMode={providerMode}
                  operatorAuthConfigured={operatorAuthConfigured}
                />
              ) : (
                <Panel className="p-8">
                  <EmptyState
                    title="Select an investigated incident"
                    description="Choose any row from the list to inspect its verified root-cause verdict, causal chain, evidence snapshots, and trace."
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
