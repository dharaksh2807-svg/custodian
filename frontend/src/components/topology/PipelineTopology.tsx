import { useState } from "react";
import type { ComponentSummary, DependencyEdge } from "../../types/api";
import { humanizeCode } from "../../lib/format";
import { Button, StatusMark, cn, type Tone } from "../ui/primitives";

const CANONICAL_ORDER = [
  "source_api",
  "raw_ingest",
  "contract_validate",
  "normalize_transform",
  "tracking_mart",
];

const STAGE_DESCRIPTIONS: Record<string, string> = {
  source_api:
    "Generates synthetic carrier scans and records request attempts, HTTP 429 throttling, latency, and queue backlog.",
  raw_ingest:
    "Persists raw tracking events with ingestion timestamps and preserves repeated event IDs for dedup analysis.",
  contract_validate:
    "Enforces strict payload types, status enums, and contract version rules; records incompatible rows as rejections.",
  normalize_transform:
    "Runs the active allowlisted SQL predicate/mapping revision and reconciles eligible accepted rows into normalized events.",
  tracking_mart:
    "Maintains latest per-shipment status ordered by event time then ingestion sequence, freshness, and sequence invariants.",
};

function toneForStatus(status: ComponentSummary["status"]): Tone {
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

function topBorderForStatus(status: ComponentSummary["status"], selected: boolean): string {
  if (status === "degraded") return "border-t-[#BE123C]";
  if (status === "stale") return "border-t-[#B45309]";
  if (selected) return "border-t-[#0F6A6E]";
  return "border-t-[#15803D]";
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
  const selected =
    ordered.find((c) => c.component_id === selectedId) ?? ordered[0] ?? null;

  if (ordered.length === 0) {
    return (
      <div className="rounded-md border border-dashed border-[#D5DAE0] bg-[#FAFBFB] px-5 py-6 text-center text-xs text-[#5D6673]">
        No active component observations returned.
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <div
        className="flex flex-col items-stretch gap-1.5 lg:flex-row lg:items-stretch lg:gap-0"
        role="group"
        aria-label="LogiFlow pipeline flow"
      >
        {ordered.map((comp, idx) => {
          const isSelected = selected?.component_id === comp.component_id;
          const tone = toneForStatus(comp.status);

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
                  "flex h-full w-full flex-col justify-between rounded-md border border-t-2 px-3 py-2.5 text-left transition-colors duration-150 lg:min-w-0",
                  topBorderForStatus(comp.status, isSelected),
                  isSelected
                    ? "border-[#BDDADD] bg-[#F5FAFA]"
                    : "border-[#E3E6EA] bg-white hover:bg-[#FAFBFB]",
                )}
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="truncate text-[10px] font-medium uppercase tracking-[0.04em] text-[#5D6673]">
                      {humanizeCode(comp.domain)}
                    </span>
                    <StatusMark tone={tone} className="text-[10px]">
                      {comp.status === "healthy" ? "OK" : humanizeCode(comp.status)}
                    </StatusMark>
                  </div>
                  <p className="mt-1 truncate font-mono text-[12px] font-semibold text-[#111318]">
                    {comp.component_id}
                  </p>
                </div>

                <dl className="mt-2.5 space-y-1 border-t border-[#ECEFF2] pt-2 text-[11px] tabular-nums">
                  {comp.metrics.slice(0, 3).map((m) => (
                    <div
                      key={m.label}
                      className="flex items-center justify-between gap-2"
                    >
                      <dt className="truncate text-[#5D6673]">{m.label}</dt>
                      <dd className="font-medium text-[#111318] whitespace-nowrap">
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
                    className="hidden w-5 shrink-0 items-center justify-center lg:flex"
                    aria-hidden="true"
                  >
                    <svg viewBox="0 0 20 16" className="h-3.5 w-5 text-[#9AA4B2]">
                      <path
                        d="M1 8h15M12 3.5 17 8l-5 4.5"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="1.4"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      />
                    </svg>
                  </div>
                  {/* Vertical connector on mobile */}
                  <div
                    className="flex h-4 w-5 items-center justify-center lg:hidden"
                    aria-hidden="true"
                  >
                    <svg viewBox="0 0 16 16" className="h-3.5 w-4 text-[#9AA4B2]">
                      <path
                        d="M8 1v13M4 10l4 4 4-4"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="1.4"
                        strokeLinecap="round"
                        strokeLinejoin="round"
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
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-md border border-[#E3E6EA] bg-[#F7F8F9] px-3.5 py-2.5 text-xs">
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-x-2.5 gap-y-1">
              <span className="font-mono font-semibold text-[#111318]">
                {selected.component_id}
              </span>
              <span className="text-[#5D6673]">
                {humanizeCode(selected.domain)} · {selected.kind}
              </span>
              <StatusMark tone={toneForStatus(selected.status)} variant="inline">
                {humanizeCode(selected.status)}
              </StatusMark>
            </div>
            <p className="mt-1 text-[#434B56] leading-5">
              {STAGE_DESCRIPTIONS[selected.component_id] ??
                "Active component in the LogiFlow pipeline."}
            </p>
          </div>
          {onInspectMonitoring && (
            <Button size="sm" onClick={onInspectMonitoring}>
              Open metrics
            </Button>
          )}
        </div>
      )}
    </div>
  );
}
