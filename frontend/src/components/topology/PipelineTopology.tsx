import { useState } from "react";
import type { ComponentSummary, DependencyEdge } from "../../types/api";
import { humanizeCode } from "../../lib/format";
import { Badge, Button, StatusDot, cn, type BadgeTone } from "../ui/primitives";

const CANONICAL_ORDER = [
  "source_api",
  "raw_ingest",
  "contract_validate",
  "normalize_transform",
  "tracking_mart",
];

const STAGE_DESCRIPTIONS: Record<string, string> = {
  source_api:
    "Generates synthetic carrier tracking scans and records HTTP request attempts, 429 throttling, latency, and queue snapshots.",
  raw_ingest:
    "Persists raw tracking events into LogiFlow with ingestion timestamps and preserves repeated event IDs for dedup analysis.",
  contract_validate:
    "Validates strict JSON payload types, status enums, and contract version rules; logs incompatible payloads as rejections.",
  normalize_transform:
    "Executes the active allowlisted SQL predicate/mapping revision and reconciles eligible accepted rows into normalized events.",
  tracking_mart:
    "Maintains latest per-shipment status ordered by event time then ingestion sequence, window stats, freshness, and sequence checks.",
};

function toneForStatus(status: ComponentSummary["status"]): BadgeTone {
  switch (status) {
    case "healthy":
      return "ok";
    case "degraded":
      return "error";
    case "stale":
      return "warn";
    default:
      return "neutral";
  }
}

function orderComponents(
  components: ComponentSummary[],
  edges: DependencyEdge[],
): ComponentSummary[] {
  const byId = new Map(components.map((c) => [c.component_id, c]));
  const inDegree = new Map<string, number>();
  const adj = new Map<string, string[]>();
  for (const c of components) {
    inDegree.set(c.component_id, 0);
    adj.set(c.component_id, []);
  }
  for (const edge of edges) {
    if (byId.has(edge.upstream_id) && byId.has(edge.downstream_id)) {
      adj.get(edge.upstream_id)?.push(edge.downstream_id);
      inDegree.set(
        edge.downstream_id,
        (inDegree.get(edge.downstream_id) ?? 0) + 1,
      );
    }
  }
  const queue = components
    .filter((c) => (inDegree.get(c.component_id) ?? 0) === 0)
    .map((c) => c.component_id)
    .sort((a, b) => CANONICAL_ORDER.indexOf(a) - CANONICAL_ORDER.indexOf(b));
  const ordered: ComponentSummary[] = [];
  while (queue.length > 0) {
    const id = queue.shift();
    if (!id) break;
    const item = byId.get(id);
    if (item) ordered.push(item);
    for (const next of adj.get(id) ?? []) {
      const deg = (inDegree.get(next) ?? 0) - 1;
      inDegree.set(next, deg);
      if (deg === 0) queue.push(next);
    }
  }
  for (const c of components) {
    if (!ordered.some((o) => o.component_id === c.component_id)) {
      ordered.push(c);
    }
  }
  return ordered;
}

export function PipelineTopology({
  components,
  edges,
  onInspectMonitoring,
}: {
  components: ComponentSummary[];
  edges: DependencyEdge[];
  onInspectMonitoring?: () => void;
}) {
  const ordered = orderComponents(components, edges);
  const [selectedId, setSelectedId] = useState<string | null>(
    ordered[0]?.component_id ?? null,
  );
  const selected = ordered.find((c) => c.component_id === selectedId) ?? ordered[0] ?? null;

  if (ordered.length === 0) {
    return (
      <div className="rounded-xl border border-dashed border-slate-800 bg-slate-950/40 px-5 py-8 text-center text-sm text-slate-400">
        Pipeline topology unavailable — no active component observations returned.
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div
        className="flex flex-col items-stretch gap-2 lg:flex-row lg:items-center lg:gap-0"
        role="group"
        aria-label="LogiFlow pipeline topology"
      >
        {ordered.map((comp, idx) => {
          const tone = toneForStatus(comp.status);
          const isSelected = selected?.component_id === comp.component_id;
          const borderAccent =
            comp.status === "degraded"
              ? "border-rose-600/60"
              : comp.status === "stale"
                ? "border-amber-600/50"
                : isSelected
                  ? "border-sky-500/70 bg-[#141d2e]"
                  : "border-slate-800 hover:border-slate-700";

          return (
            <div
              key={comp.component_id}
              className="flex flex-1 flex-col items-center lg:flex-row lg:min-w-0"
            >
              <button
                type="button"
                aria-pressed={isSelected}
                onClick={() => setSelectedId(comp.component_id)}
                className={cn(
                  "w-full rounded-xl border bg-[#0d1320] p-3 text-left transition focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-sky-400 lg:min-w-0",
                  borderAccent,
                )}
              >
                <div className="flex items-center gap-1.5 min-w-0">
                  <StatusDot tone={tone} pulse={comp.status === "healthy"} />
                  <span className="truncate text-[10px] font-medium uppercase tracking-wider text-slate-400">
                    {humanizeCode(comp.domain)}
                  </span>
                </div>
                <p className="mt-1.5 truncate text-xs font-semibold text-slate-100">
                  {comp.component_id}
                </p>
                <dl className="mt-2.5 space-y-1 border-t border-slate-800/80 pt-2 text-[11px] tabular-nums">
                  {comp.metrics.slice(0, 3).map((m) => (
                    <div
                      key={m.label}
                      className="flex items-center justify-between gap-2"
                    >
                      <dt className="truncate text-slate-400">{m.label}</dt>
                      <dd className="font-medium text-slate-200 whitespace-nowrap">
                        {m.value}
                      </dd>
                    </div>
                  ))}
                </dl>
              </button>

              {idx < ordered.length - 1 && (
                <>
                  {/* Horizontal connector on desktop */}
                  <div
                    className="hidden h-6 w-7 shrink-0 items-center justify-center lg:flex"
                    aria-hidden="true"
                  >
                    <svg viewBox="0 0 28 24" className="h-5 w-7">
                      <line
                        x1="0"
                        y1="12"
                        x2="20"
                        y2="12"
                        stroke={comp.status === "healthy" ? "#38bdf8" : "#f59e0b"}
                        strokeWidth="1.75"
                        className={
                          comp.status === "healthy" ? "animate-flow-dash" : undefined
                        }
                      />
                      <polygon
                        points="19,7.5 27,12 19,16.5"
                        fill={comp.status === "healthy" ? "#38bdf8" : "#f59e0b"}
                      />
                    </svg>
                  </div>
                  {/* Vertical connector on mobile */}
                  <div
                    className="flex h-5 w-6 items-center justify-center lg:hidden"
                    aria-hidden="true"
                  >
                    <svg viewBox="0 0 24 20" className="h-5 w-5">
                      <line
                        x1="12"
                        y1="0"
                        x2="12"
                        y2="13"
                        stroke={comp.status === "healthy" ? "#38bdf8" : "#f59e0b"}
                        strokeWidth="1.75"
                      />
                      <polygon
                        points="7.5,12 12,19 16.5,12"
                        fill={comp.status === "healthy" ? "#38bdf8" : "#f59e0b"}
                      />
                    </svg>
                  </div>
                </>
              )}
            </div>
          );
        })}
      </div>

      {selected && (
        <div className="flex flex-wrap items-center justify-between gap-4 rounded-lg border border-slate-800/80 bg-slate-950/60 px-4 py-3 text-xs">
          <div className="min-w-0 flex-1 space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono font-semibold text-slate-100">
                {selected.component_id}
              </span>
              <Badge tone={toneForStatus(selected.status)}>
                {selected.status}
              </Badge>
              <span className="text-slate-500">
                Domain: {humanizeCode(selected.domain)} · Kind: {selected.kind}
              </span>
            </div>
            <p className="leading-5 text-slate-400">
              {STAGE_DESCRIPTIONS[selected.component_id] ??
                "Active monitored component inside the LogiFlow pipeline."}
            </p>
          </div>
          {onInspectMonitoring && (
            <Button size="sm" variant="primary" onClick={onInspectMonitoring}>
              Inspect time series →
            </Button>
          )}
        </div>
      )}
    </div>
  );
}
