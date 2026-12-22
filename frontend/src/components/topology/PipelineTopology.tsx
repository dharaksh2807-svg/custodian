import { useState, type ReactNode } from "react";
import type { ComponentSummary, DependencyEdge } from "../../types/api";
import { humanizeCode } from "../../lib/format";
import { Button, Icons, StatusMark, cn, type Tone } from "../ui/primitives";

const CANONICAL_ORDER = [
  "source_api",
  "raw_ingest",
  "contract_validate",
  "normalize_transform",
  "tracking_mart",
];

const STAGE_ICONS: Record<string, ReactNode> = {
  source_api: Icons.code,
  raw_ingest: Icons.sources,
  contract_validate: Icons.shieldCheck,
  normalize_transform: Icons.shuffle,
  tracking_mart: Icons.table,
};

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

function barColorForStatus(status: ComponentSummary["status"]): string {
  if (status === "degraded") return "bg-[#C82845]";
  if (status === "stale") return "bg-[#C46E12]";
  if (status === "healthy") return "bg-[#168449]";
  return "bg-[#8A99A8]";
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
      <div className="rounded-md border border-dashed border-[#CFD7E0] bg-[#F8FAFB] px-5 py-6 text-center text-xs text-[#576675]">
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
                  "flex h-full w-full flex-col justify-between overflow-hidden rounded-lg border text-left transition-all duration-150 lg:min-w-0",
                  isSelected
                    ? "border-[#0F6A6E] bg-[#F3FAFA] ring-1 ring-[#0F6A6E]/25 shadow-[0_2px_6px_rgba(15,106,110,0.08)]"
                    : "border-[#DDE3EA] bg-white hover:border-[#B4C0CC] hover:bg-[#F8FAFB]",
                )}
              >
                <div className="p-3">
                  <div className="flex items-center justify-between gap-2">
                    <span className="inline-flex min-w-0 items-center gap-1.5 text-[10px] font-semibold uppercase tracking-[0.05em] text-[#576675]">
                      <span
                        className={
                          isSelected ? "text-[#0F6A6E]" : "text-[#758494]"
                        }
                      >
                        {STAGE_ICONS[comp.component_id] ?? Icons.overview}
                      </span>
                      <span className="truncate">{humanizeCode(comp.domain)}</span>
                    </span>
                    <StatusMark tone={tone} className="text-[10.5px]">
                      {comp.status === "healthy"
                        ? "OK"
                        : humanizeCode(comp.status)}
                    </StatusMark>
                  </div>
                  <p className="mt-1.5 truncate font-mono text-[12.5px] font-semibold text-[#17212B]">
                    {comp.component_id}
                  </p>

                  <dl className="mt-2.5 space-y-1 border-t border-[#E6EBF0] pt-2 text-[11px] tabular-nums">
                    {comp.metrics.slice(0, 3).map((m) => (
                      <div
                        key={m.label}
                        className="flex items-center justify-between gap-2"
                      >
                        <dt className="truncate text-[#576675]">{m.label}</dt>
                        <dd className="font-medium text-[#17212B] whitespace-nowrap">
                          {m.value}
                        </dd>
                      </div>
                    ))}
                  </dl>
                </div>

                {/* Crisp semantic health bar anchored to bottom edge */}
                <div
                  className={cn(
                    "h-[3px] w-full",
                    barColorForStatus(comp.status),
                  )}
                  aria-hidden="true"
                />
              </button>

              {idx < ordered.length - 1 && (
                <>
                  {/* Horizontal connector on desktop */}
                  <div
                    className="hidden w-6 shrink-0 items-center justify-center lg:flex"
                    aria-hidden="true"
                  >
                    <svg viewBox="0 0 24 16" className="h-3.5 w-6 text-[#8A99A8]">
                      <path
                        d="M2 8h18M15 3.5 20.5 8 15 12.5"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="1.5"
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
                    <svg viewBox="0 0 16 16" className="h-3.5 w-4 text-[#8A99A8]">
                      <path
                        d="M8 1v13M4 10l4 4 4-4"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="1.5"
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
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-md border border-[#E6EBF0] bg-[#F8FAFB] px-3.5 py-2.5 text-xs">
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-x-2.5 gap-y-1">
              <span className="font-mono font-semibold text-[#17212B]">
                {selected.component_id}
              </span>
              <span className="text-[#576675]">
                {humanizeCode(selected.domain)} · {selected.kind}
              </span>
              <StatusMark tone={toneForStatus(selected.status)} variant="inline">
                {humanizeCode(selected.status)}
              </StatusMark>
            </div>
            <p className="mt-0.5 text-[#455464] leading-5">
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
