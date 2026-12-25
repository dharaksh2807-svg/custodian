import type { ChangeReach, RemediationEvidenceItem } from "../../types/remediation";
import { formatDateTimeUtc } from "../../lib/format";
import { EpistemicBadge } from "./EpistemicBadge";
import { EvidenceRefList } from "./EvidenceRefChip";

export function ChangeReachDiagram({
  reach,
  evidenceMap,
  onInspectEvidence,
}: {
  reach: ChangeReach[];
  evidenceMap: Map<string, RemediationEvidenceItem>;
  onInspectEvidence: (ref: string) => void;
}) {
  if (reach.length === 0) {
    return null;
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <h4 className="text-[14.5px] font-semibold text-[#141E26]">
            Potential change reach
          </h4>
          <EpistemicBadge authority="host_calculation" />
        </div>
        <span className="text-[12px] text-[#5A6A79]">
          Structural dependency path only — not confirmed live blast radius
        </span>
      </div>

      <div className="space-y-3">
        {reach.map((item, idx) => (
          <div
            key={`${item.target}-${item.downstream}-${idx}`}
            className="rounded-lg border border-[#E0E6EC] bg-[#F8FAFB] p-4 space-y-3"
          >
            <div className="flex flex-wrap items-center gap-2 overflow-x-auto pb-1">
              {item.path.map((node, nodeIdx) => (
                <div key={`${node}-${nodeIdx}`} className="flex items-center gap-2">
                  <div
                    className={
                      nodeIdx === 0
                        ? "rounded-md border border-[#0F6A6E] bg-[#ECF6F6] px-3 py-1.5 font-mono text-[12.5px] font-semibold text-[#0F6A6E]"
                        : nodeIdx === item.path.length - 1
                          ? "rounded-md border border-[#F2D5A3] bg-[#FFF9EE] px-3 py-1.5 font-mono text-[12.5px] font-semibold text-[#8A4B08]"
                          : "rounded-md border border-[#D8DFE6] bg-white px-3 py-1.5 font-mono text-[12.5px] text-[#141E26]"
                    }
                  >
                    {node}
                    {nodeIdx === 0 && (
                      <span className="ml-2 font-sans text-[10.5px] font-medium opacity-80">
                        target
                      </span>
                    )}
                    {nodeIdx === item.path.length - 1 && nodeIdx > 0 && (
                      <span className="ml-2 font-sans text-[10.5px] font-medium opacity-80">
                        downstream
                      </span>
                    )}
                  </div>
                  {nodeIdx < item.path.length - 1 && (
                    <svg
                      className="h-4 w-5 shrink-0 text-[#758494]"
                      viewBox="0 0 20 16"
                      fill="none"
                      aria-hidden="true"
                    >
                      <path
                        d="M1 8h16m-5-5 5 5-5 5"
                        stroke="currentColor"
                        strokeWidth="1.6"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      />
                    </svg>
                  )}
                </div>
              ))}
            </div>
            <div className="flex flex-wrap items-center justify-between gap-2 text-[11.5px] text-[#5A6A79]">
              <span>Observed edge time: {formatDateTimeUtc(item.at)}</span>
              <EvidenceRefList
                refs={item.evidence_refs}
                evidenceMap={evidenceMap}
                onInspect={onInspectEvidence}
                maxVisible={3}
              />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
