import { useState } from "react";
import type { RemediationEvidenceItem } from "../../types/remediation";
import { copyToClipboard } from "../../lib/format";
import { Button, Icons, cn } from "../ui/primitives";
import { compactEvidenceRef } from "./epistemic";

export function EvidenceRefList({
  refs,
  evidenceMap,
  onInspect,
  maxVisible = 3,
}: {
  refs: string[];
  evidenceMap: Map<string, RemediationEvidenceItem>;
  onInspect: (ref: string) => void;
  maxVisible?: number;
}) {
  const [expanded, setExpanded] = useState(false);
  if (refs.length === 0) {
    return <span className="text-[12px] text-[#758494]">No evidence ref</span>;
  }
  const visible = expanded ? refs : refs.slice(0, maxVisible);
  const hiddenCount = refs.length - visible.length;

  return (
    <div className="flex flex-wrap items-center gap-1.5">
      {visible.map((ref) => {
        const hasItem = evidenceMap.has(ref);
        return (
          <button
            key={ref}
            type="button"
            onClick={() => onInspect(ref)}
            title={hasItem ? `Inspect evidence ${ref}` : ref}
            className={cn(
              "inline-flex items-center gap-1 rounded px-1.5 py-0.5 font-mono text-[11px] font-medium transition-colors",
              hasItem
                ? "bg-[#ECF6F6] text-[#0F6A6E] hover:bg-[#DCEEEF]"
                : "bg-[#F2F5F8] text-[#3F4E5E] hover:bg-[#E6EBF0]",
            )}
          >
            {compactEvidenceRef(ref)}
          </button>
        );
      })}
      {hiddenCount > 0 && (
        <button
          type="button"
          onClick={() => setExpanded(true)}
          className="text-[11.5px] font-medium text-[#0F6A6E] hover:underline"
        >
          +{hiddenCount} more
        </button>
      )}
      {expanded && refs.length > maxVisible && (
        <button
          type="button"
          onClick={() => setExpanded(false)}
          className="text-[11.5px] text-[#5A6A79] hover:underline"
        >
          Show less
        </button>
      )}
    </div>
  );
}

export function EvidenceInspectorModal({
  evidenceRef,
  item,
  onClose,
}: {
  evidenceRef: string;
  item: RemediationEvidenceItem | undefined;
  onClose: () => void;
}) {
  const [copied, setCopied] = useState(false);

  async function copy(val: string) {
    if (await copyToClipboard(val)) {
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    }
  }

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Evidence reference details"
      className="fixed inset-0 z-50 flex items-end justify-center bg-[#141E26]/35 p-0 sm:items-center sm:p-4"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="max-h-[85vh] w-full max-w-2xl overflow-hidden rounded-t-xl border border-[#D8DFE6] bg-white shadow-xl sm:rounded-xl">
        <div className="flex items-start justify-between gap-3 border-b border-[#EAEEF2] px-5 py-4">
          <div className="min-w-0">
            <p className="text-[11.5px] font-medium text-[#5A6A79]">
              Captured evidence reference
            </p>
            <p className="mt-0.5 break-all font-mono text-[12.5px] font-semibold text-[#141E26]">
              {evidenceRef}
            </p>
          </div>
          <div className="flex shrink-0 items-center gap-1.5">
            <Button size="sm" variant="ghost" onClick={() => void copy(evidenceRef)}>
              {copied ? Icons.check : Icons.copy}
              <span>{copied ? "Copied" : "Copy ref"}</span>
            </Button>
            <Button size="sm" onClick={onClose}>
              Close
            </Button>
          </div>
        </div>
        <div className="max-h-[65vh] overflow-y-auto p-5 space-y-4 text-[13px]">
          {!item ? (
            <p className="text-[#5A6A79]">
              This reference identifier is cited by the record, but no embedded payload was attached in this view.
            </p>
          ) : (
            <>
              <dl className="grid grid-cols-1 gap-3 rounded-lg bg-[#F8FAFB] p-3.5 sm:grid-cols-2">
                <div>
                  <dt className="text-[11.5px] text-[#5A6A79]">Origin</dt>
                  <dd className="mt-0.5 font-medium text-[#141E26] capitalize">
                    {item.origin}
                  </dd>
                </div>
                <div>
                  <dt className="text-[11.5px] text-[#5A6A79]">Source evidence IDs</dt>
                  <dd className="mt-0.5 break-all font-mono text-[11.5px] text-[#3F4E5E]">
                    {item.evidence_ids.length > 0 ? item.evidence_ids.join(", ") : "—"}
                  </dd>
                </div>
              </dl>
              <div>
                <p className="mb-1.5 text-[12px] font-semibold text-[#3F4E5E]">
                  Sanitized captured payload
                </p>
                <pre className="max-h-96 overflow-auto rounded-md border border-[#E0E6EC] bg-[#F4F6F8] p-3.5 text-[11.5px] leading-5 text-[#141E26]">
                  {JSON.stringify(item.value, null, 2)}
                </pre>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
