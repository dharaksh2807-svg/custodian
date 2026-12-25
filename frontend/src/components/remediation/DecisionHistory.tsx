import type { HumanDecisionRecord, RemediationEvidenceItem } from "../../types/remediation";
import { formatDateTimeUtc, humanizeCode, shortId } from "../../lib/format";
import { StatusMark, Tag, cn, type Tone } from "../ui/primitives";
import { NotAppliedBadge } from "./EpistemicBadge";
import { EvidenceRefList } from "./EvidenceRefChip";

export function DecisionHistory({
  decisions,
  evidenceMap,
  onInspectEvidence,
}: {
  decisions: HumanDecisionRecord[];
  evidenceMap: Map<string, RemediationEvidenceItem>;
  onInspectEvidence: (ref: string) => void;
}) {
  if (decisions.length === 0) {
    return (
      <p className="rounded-lg border border-dashed border-[#CFD7E0] bg-[#F8FAFB] px-4 py-6 text-center text-[13px] text-[#5A6A79]">
        No human decisions have been recorded on this package revision yet.
      </p>
    );
  }

  return (
    <ol className="relative space-y-4 border-l-2 border-[#D0DBE4] pl-5">
      {decisions.map((d) => {
        const isTest = d.actor.qualification === "authenticated_test";
        const tone: Tone =
          d.decision === "approve"
            ? d.endorsement === "conditional"
              ? "warn"
              : "ok"
            : d.decision === "reject"
              ? "error"
              : "accent";
        const dotBg =
          tone === "ok"
            ? "bg-[#168449]"
            : tone === "error"
              ? "bg-[#C82845]"
              : tone === "warn"
                ? "bg-[#C46E12]"
                : "bg-[#0F6A6E]";
        const actionLabel =
          d.decision === "approve"
            ? d.endorsement === "conditional"
              ? "Conditional approval"
              : "Approved for review"
            : d.decision === "reject"
              ? "Rejected"
              : "Further investigation requested";

        return (
          <li key={d.decision_id} className="relative">
            <span
              className={cn(
                "absolute -left-[27px] top-4 h-3 w-3 rounded-full border-2 border-white",
                dotBg,
              )}
              aria-hidden="true"
            />
            <div className="rounded-lg border border-[#E0E6EC] bg-white p-4 space-y-3">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-mono text-[12px] font-semibold text-[#5A6A79] tabular-nums">
                    #{d.sequence}
                  </span>
                  <StatusMark variant="tag" tone={tone}>
                    {actionLabel}
                  </StatusMark>
                  {isTest ? (
                    <StatusMark variant="tag" tone="accent">
                      Authenticated test · Simulated
                    </StatusMark>
                  ) : (
                    <Tag>Runtime decision</Tag>
                  )}
                  <NotAppliedBadge />
                </div>
                <span className="text-[12px] text-[#5A6A79] tabular-nums whitespace-nowrap">
                  {formatDateTimeUtc(d.decided_at)}
                </span>
              </div>

              <div className="space-y-1.5 text-[13px]">
                <p className="text-[#141E26] leading-5">{d.rationale}</p>
                {d.reconsideration_reason && (
                  <p className="rounded bg-[#F8FAFB] px-3 py-1.5 text-[12px] text-[#3F4E5E]">
                    <span className="font-semibold">Reconsideration reason:</span>{" "}
                    {d.reconsideration_reason}
                  </p>
                )}
              </div>

              <dl className="flex flex-wrap gap-x-5 gap-y-1.5 border-t border-[#EAEEF2] pt-2.5 text-[11.5px] text-[#5A6A79]">
                <div>
                  <dt className="inline">Actor: </dt>
                  <dd className="inline font-mono text-[#141E26]">
                    {d.actor.kind}
                  </dd>
                  <dd className="inline text-[#5A6A79]">
                    {" "}({d.actor.authentication})
                  </dd>
                </div>
                <div>
                  <dt className="inline">Individual engineer: </dt>
                  <dd className="inline font-semibold text-[#141E26]">
                    Not authenticated
                  </dd>
                </div>
                <div>
                  <dt className="inline">Endorsement: </dt>
                  <dd className="inline font-medium text-[#141E26]">
                    {humanizeCode(d.endorsement)}
                  </dd>
                </div>
                {d.previous_decision_id && (
                  <div>
                    <dt className="inline">Prior decision: </dt>
                    <dd className="inline font-mono text-[#3F4E5E]">
                      {shortId(d.previous_decision_id)}
                    </dd>
                  </div>
                )}
                <div>
                  <dt className="inline">ID: </dt>
                  <dd className="inline font-mono text-[#3F4E5E]">
                    {shortId(d.decision_id)}
                  </dd>
                </div>
              </dl>

              {d.acknowledged_conditions.length > 0 && (
                <details className="rounded-md bg-[#F8FAFB] px-3 py-2 text-[12px]">
                  <summary className="cursor-pointer font-medium text-[#3F4E5E] hover:text-[#141E26]">
                    Acknowledged conditions ({d.acknowledged_conditions.length}) — understood, not resolved
                  </summary>
                  <ul className="mt-2 space-y-1.5 border-t border-[#EAEEF2] pt-2">
                    {d.acknowledged_conditions.map((c) => (
                      <li key={c.condition_id} className="text-[#3F4E5E]">
                        <code className="font-mono text-[11px] font-semibold text-[#141E26]">
                          {c.condition_id}
                        </code>{" "}
                        — {c.description}
                      </li>
                    ))}
                  </ul>
                </details>
              )}

              {d.follow_up && (
                <details className="rounded-md border border-[#F2D5A3] bg-[#FFFDF8] px-3 py-2 text-[12px]">
                  <summary className="cursor-pointer font-semibold text-[#7A4107]">
                    Manual follow-up handoff ({d.follow_up.questions.length} questions · 0 AI calls)
                  </summary>
                  <ul className="mt-2 space-y-2 border-t border-[#F2E3C6] pt-2">
                    {d.follow_up.questions.map((q) => (
                      <li key={q.question_id} className="space-y-1">
                        <p className="font-medium text-[#141E26]">{q.question}</p>
                        <p className="text-[#5A6A79]">
                          Required evidence: {q.required_evidence}
                        </p>
                        {q.evidence_refs.length > 0 && (
                          <EvidenceRefList
                            refs={q.evidence_refs}
                            evidenceMap={evidenceMap}
                            onInspect={onInspectEvidence}
                            maxVisible={2}
                          />
                        )}
                      </li>
                    ))}
                  </ul>
                </details>
              )}
            </div>
          </li>
        );
      })}
    </ol>
  );
}
