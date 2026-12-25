import { useEffect, useMemo, useState } from "react";
import { ApiClientError } from "../../api/client";
import { submitHumanDecision } from "../../api/remediation";
import type {
  ApprovalPackageRecord,
  DecisionAction,
  HumanDecisionRecord,
  RemediationEvidenceItem,
  RemediationScope,
  ReviewStateRecord,
} from "../../types/remediation";
import { formatDateTimeUtc, humanizeCode, shortId } from "../../lib/format";
import { Button, Icons, Notice, Panel, StatusMark, Tag, cn } from "../ui/primitives";
import { NotAppliedBadge } from "./EpistemicBadge";
import { EvidenceRefList } from "./EvidenceRefChip";
import { groupReviewConditions, humanizeConditionLabel } from "./epistemic";

export function HumanReviewForm({
  scope,
  investigationId,
  pkg,
  review,
  operatorToken,
  onOperatorTokenChange,
  operatorAuthConfigured,
  evidenceMap,
  onInspectEvidence,
  onDecisionRecorded,
  onReloadRequested,
}: {
  scope: RemediationScope;
  investigationId: string;
  pkg: ApprovalPackageRecord;
  review: ReviewStateRecord;
  operatorToken: string;
  onOperatorTokenChange: (token: string) => void;
  operatorAuthConfigured: boolean | null;
  evidenceMap: Map<string, RemediationEvidenceItem>;
  onInspectEvidence: (ref: string) => void;
  onDecisionRecorded: (decision: HumanDecisionRecord) => void;
  onReloadRequested: () => void;
}) {
  const canEndorse =
    pkg.intervention !== null &&
    (pkg.engineering_readiness === "conditional" ||
      pkg.engineering_readiness === "supported_for_human_review");

  const groups = useMemo(() => groupReviewConditions(pkg.conditions), [pkg.conditions]);
  const [openGroups, setOpenGroups] = useState<Set<string>>(
    () => new Set(groups.length > 0 ? [groups[0]!.id] : []),
  );
  const [action, setAction] = useState<DecisionAction>(
    canEndorse ? "approve" : "request_investigation",
  );
  const [rationale, setRationale] = useState("");
  const [reconsiderationReason, setReconsiderationReason] = useState("");
  const [acknowledged, setAcknowledged] = useState<Set<string>>(() => new Set());
  const [selectedQuestions, setSelectedQuestions] = useState<Set<string>>(() => new Set());
  const [customQuestions, setCustomQuestions] = useState<string[]>([]);
  const [draftQuestion, setDraftQuestion] = useState("");

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<{
    message: string;
    status: number | null;
    isConflict: boolean;
    isAuth: boolean;
  } | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  // Keep one idempotency key per distinct draft payload so exact retries reuse it.
  const draftSignature = useMemo(
    () =>
      JSON.stringify({
        pkg: pkg.package_id,
        sha: review.package_sha256,
        prev: review.latest_decision?.decision_id ?? null,
        action,
        rationale: rationale.trim(),
        reconsideration: reconsiderationReason.trim(),
        ack: Array.from(acknowledged).sort(),
        q: Array.from(selectedQuestions).sort(),
        aq: customQuestions.map((s) => s.trim()).filter(Boolean),
      }),
    [
      pkg.package_id,
      review.package_sha256,
      review.latest_decision?.decision_id,
      action,
      rationale,
      reconsiderationReason,
      acknowledged,
      selectedQuestions,
      customQuestions,
    ],
  );
  const [idempotencyState, setIdempotencyState] = useState<{
    sig: string;
    key: string;
  }>(() => ({ sig: draftSignature, key: crypto.randomUUID() }));

  useEffect(() => {
    setIdempotencyState((prev) =>
      prev.sig === draftSignature ? prev : { sig: draftSignature, key: crypto.randomUUID() },
    );
  }, [draftSignature]);

  // Reset form acknowledgments when switching package revisions.
  useEffect(() => {
    setAcknowledged(new Set());
    setSelectedQuestions(new Set());
    setCustomQuestions([]);
    setDraftQuestion("");
    setRationale("");
    setReconsiderationReason("");
    setError(null);
    setSuccessMsg(null);
    setAction(canEndorse ? "approve" : "request_investigation");
    setOpenGroups(new Set(groups.length > 0 ? [groups[0]!.id] : []));
  }, [pkg.package_id, canEndorse]);

  const latest = review.latest_decision;
  const requiresReconsideration = Boolean(latest);
  const totalConditions = pkg.conditions.length;
  const ackCount = acknowledged.size;
  const allAcknowledged = totalConditions > 0 && ackCount === totalConditions;
  const totalSelectedQuestions =
    selectedQuestions.size + customQuestions.filter((q) => q.trim()).length;

  function toggleGroupOpen(id: string) {
    setOpenGroups((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  function toggleCondition(id: string) {
    setAcknowledged((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  function setGroupAck(ids: string[], checked: boolean) {
    setAcknowledged((prev) => {
      const next = new Set(prev);
      for (const id of ids) {
        if (checked) next.add(id);
        else next.delete(id);
      }
      return next;
    });
  }

  function toggleQuestion(id: string) {
    setSelectedQuestions((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  function addCustomQuestion() {
    const trimmed = draftQuestion.trim();
    if (!trimmed) return;
    if (customQuestions.length >= 16) return;
    setCustomQuestions((prev) => [...prev, trimmed]);
    setDraftQuestion("");
  }

  const missingCredential =
    scope === "native" && !operatorToken.trim();

  const submitBlockedReason: string | null = (() => {
    if (!review.is_current) return "Only the current, non-stale package revision can accept new decisions.";
    if (scope === "native" && operatorAuthConfigured === false) {
      return "OPERATOR_TOKEN is not configured on this server. Configure it in the runtime environment to record authenticated native decisions.";
    }
    if (missingCredential) {
      return "Enter the shared operator credential (X-Operator-Token) above to authenticate this native decision.";
    }
    if (!rationale.trim()) return "Provide a clear engineering rationale.";
    if (requiresReconsideration && !reconsiderationReason.trim()) {
      return "Provide a reconsideration reason because a prior decision already exists on this revision.";
    }
    if (action === "approve") {
      if (!canEndorse) return "This package is not eligible for remediation endorsement.";
      if (!allAcknowledged) {
        return `Acknowledge all ${totalConditions} review conditions (${ackCount}/${totalConditions} acknowledged).`;
      }
    }
    if (action === "request_investigation" && totalSelectedQuestions === 0) {
      return "Select at least one unresolved question or add a reviewer question.";
    }
    return null;
  })();

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (submitBlockedReason || submitting) return;
    setSubmitting(true);
    setError(null);
    setSuccessMsg(null);
    try {
      const payload = {
        idempotency_key: idempotencyState.key,
        package_sha256: review.package_sha256,
        decision: action,
        rationale: rationale.trim(),
        acknowledged_condition_ids: Array.from(acknowledged).sort(),
        question_ids:
          action === "request_investigation" ? Array.from(selectedQuestions).sort() : [],
        additional_questions:
          action === "request_investigation"
            ? customQuestions.map((q) => q.trim()).filter(Boolean)
            : [],
        previous_decision_id: latest?.decision_id ?? null,
        reconsideration_reason: requiresReconsideration
          ? reconsiderationReason.trim()
          : null,
      };
      const recorded = await submitHumanDecision(
        scope,
        investigationId,
        pkg.package_id,
        payload,
        { operatorToken },
      );
      setSuccessMsg(
        `Decision #${recorded.sequence} (${humanizeCode(recorded.decision)}) recorded with status not_applied. Actor: ${recorded.actor.kind} (${recorded.actor.qualification}).`,
      );
      setRationale("");
      setReconsiderationReason("");
      setCustomQuestions([]);
      setSelectedQuestions(new Set());
      setAcknowledged(new Set());
      setDraftQuestion("");
      onDecisionRecorded(recorded);
    } catch (err) {
      if (err instanceof ApiClientError) {
        setError({
          message: err.message,
          status: err.status,
          isConflict: err.status === 409,
          isAuth: err.status === 403 || err.status === 401,
        });
      } else {
        setError({
          message: err instanceof Error ? err.message : "Failed to submit decision.",
          status: null,
          isConflict: false,
          isAuth: false,
        });
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Panel className="overflow-hidden border-[#D0DBE4]">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#EAEEF2] bg-[#F8FAFB] px-5 py-4">
        <div>
          <h4 className="text-[15px] font-semibold text-[#141E26]">
            Record human review decision
          </h4>
          <p className="mt-0.5 text-[12.5px] text-[#5A6A79]">
            Append-only decision bound to package revision {pkg.revision} ({shortId(review.package_sha256)}).
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <NotAppliedBadge />
          {pkg.engineering_readiness === "conditional" && (
            <StatusMark variant="tag" tone="warn">
              Conditional persists
            </StatusMark>
          )}
        </div>
      </div>

      <form onSubmit={(e) => void handleSubmit(e)} className="space-y-6 p-5 sm:p-6">
        {/* Identity Assurance Boundary */}
        <div className="rounded-lg border border-[#D8DFE6] bg-[#F8FAFB] p-4 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-2 text-[13px]">
              <span className="font-semibold text-[#141E26]">
                {scope === "native" ? "Shared operator identity" : "Judge session identity"}
              </span>
              <Tag>
                {scope === "native" ? "operator_token" : "judge_session_cookie"}
              </Tag>
              <Tag>Individual engineer NOT authenticated</Tag>
            </div>
            {scope === "native" && operatorAuthConfigured === false && (
              <StatusMark variant="tag" tone="warn">
                Token unconfigured on server
              </StatusMark>
            )}
          </div>
          <p className="text-[12px] leading-5 text-[#5A6A79]">
            {scope === "native"
              ? "Native decisions require the shared operator credential even in local/test mode. It is held strictly in page memory and never stored in localStorage, cookies, or URLs."
              : "Decisions in this workspace bind to your HttpOnly judge session cookie (expires after 24 hours). They remain isolated from operator-native records."}
          </p>
          {scope === "native" && (
            <div className="flex flex-wrap items-end gap-2.5 pt-1">
              <label className="min-w-[240px] flex-1 block text-[12.5px] font-medium text-[#141E26]">
                Operator token (<code className="font-mono text-[11.5px]">X-Operator-Token</code>)
                <input
                  type="password"
                  autoComplete="off"
                  disabled={operatorAuthConfigured === false}
                  value={operatorToken}
                  onChange={(e) => onOperatorTokenChange(e.target.value)}
                  placeholder={
                    operatorAuthConfigured === false
                      ? "Configure OPERATOR_TOKEN on server first"
                      : "Enter shared operator token (memory only)"
                  }
                  className="mt-1.5 h-9 w-full rounded-md border border-[#CFD7E0] bg-white px-3 font-mono text-[12.5px] text-[#141E26] placeholder:font-sans placeholder:text-[#758494] focus:border-[#0F6A6E] focus:outline-none disabled:cursor-not-allowed disabled:bg-[#F2F5F8] disabled:text-[#758494]"
                />
              </label>
              {operatorToken && (
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() => onOperatorTokenChange("")}
                >
                  Clear credential
                </Button>
              )}
            </div>
          )}
        </div>

        {/* Non-current / Stale Guard */}
        {!review.is_current && (
          <Notice tone="warn" role="alert" title="Read-only revision.">
            This package is{" "}
            <span className="font-semibold">
              {review.effective_review_status === "superseded" ? "superseded" : "stale"}
            </span>
            {review.stale_reasons.length > 0
              ? ` (${review.stale_reasons.map((r) => humanizeCode(r)).join(", ")})`
              : ""}
            . Reload the current revision or create a new package revision before submitting a decision.
          </Notice>
        )}

        {/* Reconsideration Banner */}
        {requiresReconsideration && latest && (
          <div className="rounded-lg border-l-[3px] border-l-[#0F6A6E] bg-[#F2F8F8] px-4 py-3 text-[12.5px] space-y-1">
            <p className="font-semibold text-[#141E26]">
              Reconsidering decision #{latest.sequence} · {humanizeCode(latest.decision)}
            </p>
            <p className="text-[#3F4E5E]">
              Recorded {formatDateTimeUtc(latest.decided_at)} by{" "}
              <code className="font-mono text-[11.5px]">{latest.actor.kind}</code> (
              {latest.actor.qualification === "authenticated_test"
                ? "authenticated test"
                : "runtime"}
              ). Previous decision remains immutable in history; enter an explicit reconsideration reason below.
            </p>
          </div>
        )}

        {/* 3-Action Selector */}
        <fieldset disabled={submitting || !review.is_current} className="space-y-2.5">
          <legend className="text-[13.5px] font-semibold text-[#141E26]">
            Human decision
          </legend>
          <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
            {(
              [
                {
                  id: "approve" as DecisionAction,
                  title:
                    pkg.engineering_readiness === "conditional"
                      ? "Approve (conditional)"
                      : "Approve for review",
                  desc: canEndorse
                    ? pkg.engineering_readiness === "conditional"
                      ? "Endorses advisory review while keeping conditional readiness and unresolved prerequisites active. Status stays not_applied."
                      : "Records human endorsement for review. Status stays not_applied."
                    : "Unavailable: package readiness or missing intervention prevents endorsement.",
                  disabled: !canEndorse,
                  tone: "ok" as const,
                },
                {
                  id: "reject" as DecisionAction,
                  title: "Reject proposal",
                  desc: "Declines this intervention proposal and records why. Previous package and history stay immutable.",
                  disabled: false,
                  tone: "error" as const,
                },
                {
                  id: "request_investigation" as DecisionAction,
                  title: "Request further investigation",
                  desc: "Creates a manual follow-up handoff with unresolved or custom questions. Uses 0 external AI calls.",
                  disabled: false,
                  tone: "warn" as const,
                },
              ] as const
            ).map((opt) => {
              const selected = action === opt.id;
              const activeBorder =
                opt.tone === "ok"
                  ? "border-[#168449] bg-[#F3FAF6]"
                  : opt.tone === "error"
                    ? "border-[#C82845] bg-[#FFF4F5]"
                    : "border-[#C46E12] bg-[#FFFBF2]";
              return (
                <label
                  key={opt.id}
                  className={cn(
                    "flex items-start gap-3 rounded-lg border p-4 text-left transition-colors",
                    opt.disabled
                      ? "cursor-not-allowed border-[#EAEEF2] bg-[#F8FAFB] opacity-60"
                      : "cursor-pointer hover:border-[#0F6A6E]",
                    selected && !opt.disabled ? activeBorder : "border-[#D8DFE6] bg-white",
                  )}
                >
                  <input
                    type="radio"
                    name="human-decision-action"
                    value={opt.id}
                    checked={selected}
                    disabled={opt.disabled}
                    onChange={() => setAction(opt.id)}
                    className="mt-1 accent-[#0F6A6E]"
                  />
                  <span className="min-w-0">
                    <span className="block text-[13.5px] font-semibold text-[#141E26]">
                      {opt.title}
                    </span>
                    <span className="mt-1 block text-[12px] leading-4.5 text-[#5A6A79]">
                      {opt.desc}
                    </span>
                  </span>
                </label>
              );
            })}
          </div>
        </fieldset>

        {/* Grouped Review Conditions */}
        {action === "approve" && totalConditions > 0 && (
          <div className="space-y-3 rounded-lg border border-[#E0E6EC] bg-[#FAFBFB] p-4">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h5 className="text-[13.5px] font-semibold text-[#141E26]">
                  Required acknowledgments ({ackCount}/{totalConditions})
                </h5>
                <p className="mt-0.5 text-[12px] text-[#5A6A79]">
                  Acknowledgment means <span className="font-semibold text-[#141E26]">understood — NOT resolved</span>.
                  Review each section before acknowledging its items.
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() =>
                    setOpenGroups(
                      openGroups.size === groups.length
                        ? new Set()
                        : new Set(groups.map((g) => g.id)),
                    )
                  }
                >
                  {openGroups.size === groups.length ? "Collapse all" : "Expand all"}
                </Button>
              </div>
            </div>

            <div className="space-y-2">
              {groups.map((group) => {
                const isOpen = openGroups.has(group.id);
                const groupIds = group.conditions.map((c) => c.condition_id);
                const groupDone = groupIds.filter((id) => acknowledged.has(id)).length;
                const allGroupDone = groupDone === groupIds.length;

                return (
                  <div
                    key={group.id}
                    className="overflow-hidden rounded-md border border-[#D8DFE6] bg-white"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2 px-3.5 py-2.5">
                      <button
                        type="button"
                        aria-expanded={isOpen}
                        onClick={() => toggleGroupOpen(group.id)}
                        className="flex min-w-0 flex-1 items-center gap-2 text-left"
                      >
                        <span
                          className={cn(
                            "shrink-0 text-[#758494] transition-transform duration-150",
                            isOpen && "rotate-90",
                          )}
                          aria-hidden="true"
                        >
                          {Icons.chevronRight}
                        </span>
                        <span className="min-w-0">
                          <span className="block text-[13px] font-semibold text-[#141E26]">
                            {group.title}
                          </span>
                          <span className="block text-[11.5px] text-[#5A6A79]">
                            {group.description}
                          </span>
                        </span>
                      </button>

                      <div className="flex shrink-0 items-center gap-2.5">
                        <StatusMark tone={allGroupDone ? "ok" : "warn"}>
                          {groupDone}/{groupIds.length}
                        </StatusMark>
                        <Button
                          size="sm"
                          variant={allGroupDone ? "ghost" : "default"}
                          disabled={submitting || !review.is_current}
                          onClick={() => {
                            if (!isOpen && !allGroupDone) toggleGroupOpen(group.id);
                            setGroupAck(groupIds, !allGroupDone);
                          }}
                        >
                          {allGroupDone ? "Clear section" : "Acknowledge section"}
                        </Button>
                      </div>
                    </div>

                    {isOpen && (
                      <ul className="divide-y divide-[#EAEEF2] border-t border-[#EAEEF2] bg-[#FCFDFE]">
                        {group.conditions.map((cond) => {
                          const checked = acknowledged.has(cond.condition_id);
                          return (
                            <li key={cond.condition_id} className="px-4 py-3">
                              <label className="flex cursor-pointer items-start gap-3">
                                <input
                                  type="checkbox"
                                  checked={checked}
                                  disabled={submitting || !review.is_current}
                                  onChange={() => toggleCondition(cond.condition_id)}
                                  className="mt-1 h-4 w-4 shrink-0 accent-[#0F6A6E]"
                                />
                                <div className="min-w-0 flex-1 space-y-1.5">
                                  <div className="flex flex-wrap items-center gap-2">
                                    <span className="text-[12.5px] font-semibold text-[#141E26]">
                                      {humanizeConditionLabel(cond.condition_id)}
                                    </span>
                                    <span className="text-[11px] font-mono text-[#758494]">
                                      {cond.condition_id}
                                    </span>
                                  </div>
                                  <p className="text-[12.5px] leading-5 text-[#3F4E5E]">
                                    {cond.description}
                                  </p>
                                  {cond.evidence_refs.length > 0 && (
                                    <EvidenceRefList
                                      refs={cond.evidence_refs}
                                      evidenceMap={evidenceMap}
                                      onInspect={onInspectEvidence}
                                      maxVisible={2}
                                    />
                                  )}
                                </div>
                              </label>
                            </li>
                          );
                        })}
                      </ul>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Follow-up Questions Selector */}
        {action === "request_investigation" && (
          <div className="space-y-4 rounded-lg border border-[#F2D5A3] bg-[#FFFDF8] p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h5 className="text-[13.5px] font-semibold text-[#141E26]">
                  Select unresolved questions ({totalSelectedQuestions} selected)
                </h5>
                <p className="mt-0.5 text-[12px] text-[#5A6A79]">
                  Recorded as a source-bound manual handoff. Dispatches zero external AI calls.
                </p>
              </div>
              <Tag>manual_handoff_only · 0 AI calls</Tag>
            </div>

            {pkg.follow_up_questions.length > 0 && (
              <ul className="divide-y divide-[#F2E3C6] rounded-md border border-[#F2D5A3] bg-white">
                {pkg.follow_up_questions.map((q) => {
                  const checked = selectedQuestions.has(q.question_id);
                  return (
                    <li key={q.question_id} className="px-4 py-3">
                      <label className="flex cursor-pointer items-start gap-3">
                        <input
                          type="checkbox"
                          checked={checked}
                          disabled={submitting || !review.is_current}
                          onChange={() => toggleQuestion(q.question_id)}
                          className="mt-1 h-4 w-4 shrink-0 accent-[#0F6A6E]"
                        />
                        <div className="min-w-0 flex-1 space-y-1">
                          <p className="text-[12.5px] font-semibold text-[#141E26]">
                            {q.question}
                          </p>
                          <p className="text-[12px] text-[#5A6A79]">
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
                        </div>
                      </label>
                    </li>
                  );
                })}
              </ul>
            )}

            <div className="space-y-2">
              <p className="text-[12.5px] font-medium text-[#141E26]">
                Add custom reviewer question (optional, max 16)
              </p>
              <div className="flex flex-wrap gap-2">
                <input
                  type="text"
                  value={draftQuestion}
                  maxLength={1000}
                  disabled={submitting || !review.is_current || customQuestions.length >= 16}
                  onChange={(e) => setDraftQuestion(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") {
                      e.preventDefault();
                      addCustomQuestion();
                    }
                  }}
                  placeholder="e.g., Which event keys prove replay excludes already emitted records?"
                  className="h-9 min-w-[220px] flex-1 rounded-md border border-[#CFD7E0] bg-white px-3 text-[13px] text-[#141E26] placeholder:text-[#758494] focus:border-[#0F6A6E] focus:outline-none"
                />
                <Button
                  size="md"
                  disabled={!draftQuestion.trim() || customQuestions.length >= 16}
                  onClick={addCustomQuestion}
                >
                  Add question
                </Button>
              </div>
              {customQuestions.length > 0 && (
                <ul className="space-y-1.5 pt-1">
                  {customQuestions.map((q, idx) => (
                    <li
                      key={`${q}-${idx}`}
                      className="flex items-start justify-between gap-2 rounded bg-white px-3 py-2 text-[12.5px] border border-[#E0E6EC]"
                    >
                      <span className="text-[#141E26]">{q}</span>
                      <button
                        type="button"
                        onClick={() =>
                          setCustomQuestions((prev) => prev.filter((_, i) => i !== idx))
                        }
                        className="shrink-0 text-[11.5px] font-medium text-[#9E1C36] hover:underline"
                      >
                        Remove
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        )}

        {/* Reconsideration Reason */}
        {requiresReconsideration && (
          <label className="block text-[13px] font-semibold text-[#141E26]">
            Reconsideration reason (required)
            <textarea
              required
              rows={2}
              maxLength={2000}
              disabled={submitting || !review.is_current}
              value={reconsiderationReason}
              onChange={(e) => setReconsiderationReason(e.target.value)}
              placeholder="Explain why you are recording a new decision superseding the prior head decision."
              className="mt-1.5 w-full rounded-md border border-[#CFD7E0] bg-white p-3 text-[13px] font-normal text-[#141E26] placeholder:text-[#758494] focus:border-[#0F6A6E] focus:outline-none"
            />
          </label>
        )}

        {/* Rationale */}
        <label className="block text-[13px] font-semibold text-[#141E26]">
          Engineering rationale (required)
          <textarea
            required
            rows={3}
            maxLength={4000}
            disabled={submitting || !review.is_current}
            value={rationale}
            onChange={(e) => setRationale(e.target.value)}
            placeholder="Record the specific evidence, risks, or policy gaps driving this decision."
            className="mt-1.5 w-full rounded-md border border-[#CFD7E0] bg-white p-3 text-[13px] font-normal text-[#141E26] placeholder:text-[#758494] focus:border-[#0F6A6E] focus:outline-none"
          />
        </label>

        {error && (
          <Notice tone="error" role="alert" title={error.isConflict ? "Review conflict." : error.isAuth ? "Authorization required." : "Submission failed."}>
            <p className="mt-0.5">{error.message}</p>
            {(error.isConflict || error.isAuth) && (
              <div className="mt-2.5 flex flex-wrap gap-2">
                {error.isConflict && (
                  <Button size="sm" onClick={onReloadRequested}>
                    {Icons.refresh}
                    Reload latest package &amp; history
                  </Button>
                )}
              </div>
            )}
          </Notice>
        )}

        {successMsg && (
          <Notice tone="ok" role="status" title="Decision recorded.">
            {successMsg}
          </Notice>
        )}

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#EAEEF2] pt-4">
          <p className="min-w-0 flex-1 text-[12px] text-[#5A6A79]">
            {submitBlockedReason ??
              "Ready to record immutable decision. Approval never executes remediation or changes source data."}
          </p>
          <Button
            type="submit"
            variant="primary"
            disabled={Boolean(submitBlockedReason) || submitting}
          >
            {submitting
              ? "Recording decision…"
              : action === "approve"
                ? pkg.engineering_readiness === "conditional"
                  ? "Record conditional approval"
                  : "Record approval"
                : action === "reject"
                  ? "Record rejection"
                  : "Record investigation request"}
          </Button>
        </div>
      </form>
    </Panel>
  );
}
