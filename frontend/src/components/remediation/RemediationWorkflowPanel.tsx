import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ApiClientError } from "../../api/client";
import {
  createApprovalPackage,
  downloadPackageExport,
  generateAssessment,
  generateRecommendation,
  getApprovalExport,
  listAssessments,
  listPackageVersions,
  listRecommendations,
} from "../../api/remediation";
import type {
  ApprovalExportRecord,
  AssessmentRecord,
  PackageVersionSummary,
  ProviderAttributionEntry,
  RecommendationRecord,
  RemediationEvidenceItem,
  RemediationScope,
} from "../../types/remediation";
import { copyToClipboard, formatDateTimeUtc, humanizeCode, shortId } from "../../lib/format";
import {
  Button,
  ConfidenceMeter,
  EmptyState,
  Icons,
  LoadingRow,
  Notice,
  Panel,
  StatusMark,
  Tag,
  type Tone,
} from "../ui/primitives";
import { ChangeReachDiagram } from "./ChangeReachDiagram";
import { DecisionHistory } from "./DecisionHistory";
import {
  DISPOSITION_META,
  READINESS_META,
  ROLLBACK_LABEL,
  describeRecommendationSource,
} from "./epistemic";
import {
  EpistemicBadge,
  NotAppliedBadge,
  ReadinessBadge,
  ReviewStatusBadge,
} from "./EpistemicBadge";
import { EvidenceInspectorModal, EvidenceRefList } from "./EvidenceRefChip";
import { HumanReviewForm } from "./HumanReviewForm";
import { PopulationComparisonChart } from "./PopulationComparisonChart";
import { WorkflowPipelineBar, type WorkflowStage } from "./WorkflowPipelineBar";

export interface RemediationWorkflowPanelProps {
  scope: RemediationScope;
  investigationId: string;
  /** Latest verification outcome from the investigation view (e.g. diagnosed/inconclusive/dismissed). */
  investigationOutcome?: string | null;
  investigationState?: string | null;
  verificationId?: string | null;
  /** Server provider mode reported by /ready or /judge/workspace. */
  providerMode?: "live" | "mock" | string | null;
  /** Non-secret server indicator from /data-sources. */
  operatorAuthConfigured?: boolean | null;
}

type WorkflowSectionId =
  | "l2-summary"
  | "l2-intervention"
  | "l2-assessment"
  | "l2-validation"
  | "l2-approval";

function formatCost(entry: ProviderAttributionEntry): string {
  if (entry.estimated_cost_usd !== null && entry.estimated_cost_usd !== undefined) {
    return `$${String(entry.estimated_cost_usd)}${entry.cost_source ? ` (${entry.cost_source})` : ""}`;
  }
  return entry.cost_source ?? "unknown";
}

export function RemediationWorkflowPanel({
  scope,
  investigationId,
  investigationOutcome,
  investigationState,
  verificationId = null,
  providerMode = null,
  operatorAuthConfigured = null,
}: RemediationWorkflowPanelProps) {
  // Held strictly in component memory — never written to localStorage/sessionStorage/cookies/URL.
  const [operatorToken, setOperatorToken] = useState("");
  const operatorTokenRef = useRef(operatorToken);
  operatorTokenRef.current = operatorToken;
  const [loading, setLoading] = useState(true);
  const [actionBusy, setActionBusy] = useState<string | null>(null);
  const [loadError, setLoadError] = useState<{ message: string; status: number | null } | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [actionStatus, setActionStatus] = useState<string | null>(null);

  const [recommendations, setRecommendations] = useState<RecommendationRecord[]>([]);
  const [selectedRecId, setSelectedRecId] = useState<string | null>(null);
  const [assessments, setAssessments] = useState<AssessmentRecord[]>([]);
  const [selectedAssessmentId, setSelectedAssessmentId] = useState<string | null>(null);
  const [versions, setVersions] = useState<PackageVersionSummary[]>([]);
  const [selectedPackageId, setSelectedPackageId] = useState<string | null>(null);
  const [packageExport, setPackageExport] = useState<ApprovalExportRecord | null>(null);

  const [inspectRef, setInspectRef] = useState<string | null>(null);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const recKeyRef = useRef<string>(crypto.randomUUID());
  const containerRef = useRef<HTMLDivElement>(null);

  const scrollTo = (id: WorkflowSectionId) => {
    const el = containerRef.current?.querySelector(`#${id}`);
    if (el && typeof el.scrollIntoView === "function") {
      el.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  };

  const loadWorkflow = useCallback(
    async (
      signal?: AbortSignal,
      preferPackageId?: string | null,
      preferRecId?: string | null,
      preferAssessId?: string | null,
      silent = false,
    ) => {
      if (!silent) setLoading(true);
      setLoadError(null);
      try {
        const opts = { operatorToken: operatorTokenRef.current, signal };
        const [recsRes, versRes] = await Promise.all([
          listRecommendations(scope, investigationId, opts),
          listPackageVersions(scope, investigationId, opts),
        ]);
        if (signal?.aborted) return;

        setRecommendations(recsRes);
        setVersions(versRes);

        const latestVersion = versRes.length > 0 ? versRes[versRes.length - 1]! : null;
        const targetPkgId =
          preferPackageId && versRes.some((v) => v.package_id === preferPackageId)
            ? preferPackageId
            : latestVersion?.package_id ?? null;

        setSelectedPackageId(targetPkgId);

        const targetRecId =
          preferRecId && recsRes.some((r) => r.recommendation_id === preferRecId)
            ? preferRecId
            : targetPkgId
              ? versRes.find((v) => v.package_id === targetPkgId)?.recommendation_id ??
                recsRes[0]?.recommendation_id ??
                null
              : recsRes[0]?.recommendation_id ?? null;
        setSelectedRecId(targetRecId);

        const [assessRes, expRes] = await Promise.all([
          targetRecId
            ? listAssessments(scope, investigationId, targetRecId, opts)
            : Promise.resolve([]),
          targetPkgId
            ? getApprovalExport(scope, investigationId, targetPkgId, opts)
            : Promise.resolve(null),
        ]);
        if (signal?.aborted) return;

        setAssessments(assessRes);
        const targetAssessId =
          preferAssessId && assessRes.some((a) => a.assessment_id === preferAssessId)
            ? preferAssessId
            : targetPkgId
              ? versRes.find((v) => v.package_id === targetPkgId)?.assessment_id ??
                assessRes[0]?.assessment_id ??
                null
              : assessRes[0]?.assessment_id ?? null;
        setSelectedAssessmentId(targetAssessId);
        setPackageExport(expRes ? expRes.exportData : null);
      } catch (err) {
        if (signal?.aborted) return;
        if (err instanceof ApiClientError) {
          setLoadError({ message: err.message, status: err.status });
        } else {
          setLoadError({
            message: "Unable to load remediation and approval workflow records.",
            status: null,
          });
        }
      } finally {
        if (!signal?.aborted) setLoading(false);
      }
    },
    [scope, investigationId],
  );

  useEffect(() => {
    const controller = new AbortController();
    recKeyRef.current = crypto.randomUUID();
    void loadWorkflow(controller.signal);
    return () => controller.abort();
  }, [loadWorkflow]);

  const activeRec = useMemo(
    () =>
      recommendations.find((r) => r.recommendation_id === selectedRecId) ??
      recommendations[0] ??
      null,
    [recommendations, selectedRecId],
  );

  const activeAssessment = useMemo(
    () =>
      assessments.find((a) => a.assessment_id === selectedAssessmentId) ??
      assessments[0] ??
      null,
    [assessments, selectedAssessmentId],
  );

  const pkg = packageExport?.package ?? null;
  const review = packageExport?.review ?? null;
  const decisions = packageExport?.decisions ?? [];

  const evidenceMap = useMemo(() => {
    const map = new Map<string, RemediationEvidenceItem>();
    for (const item of activeRec?.verified_observations ?? []) {
      map.set(item.ref, item);
    }
    for (const item of activeAssessment?.evidence ?? []) {
      map.set(item.ref, item);
    }
    for (const item of pkg?.evidence ?? []) {
      map.set(item.ref, item);
    }
    return map;
  }, [activeRec, activeAssessment, pkg]);

  async function handleSelectPackageVersion(packageId: string) {
    setActionError(null);
    setSelectedPackageId(packageId);
    setActionBusy("switch_version");
    try {
      const { exportData } = await getApprovalExport(scope, investigationId, packageId, {
        operatorToken,
      });
      setPackageExport(exportData);
    } catch (err) {
      setActionError(
        err instanceof Error ? err.message : "Unable to load package revision.",
      );
    } finally {
      setActionBusy(null);
    }
  }

  async function handleSelectRecommendation(recId: string) {
    setSelectedRecId(recId);
    setActionError(null);
    setActionBusy("load_assessments");
    try {
      const assessRes = await listAssessments(scope, investigationId, recId, {
        operatorToken,
      });
      setAssessments(assessRes);
      setSelectedAssessmentId(assessRes[0]?.assessment_id ?? null);
    } catch (err) {
      setActionError(
        err instanceof Error ? err.message : "Unable to load assessments.",
      );
    } finally {
      setActionBusy(null);
    }
  }

  async function handleRequestRecommendation() {
    setActionError(null);
    setActionStatus(null);
    setActionBusy("generate_rec");
    try {
      const created = await generateRecommendation(
        scope,
        investigationId,
        recKeyRef.current,
        verificationId,
        { operatorToken },
      );
      recKeyRef.current = crypto.randomUUID();
      setActionStatus(
        `Recommendation recorded (${DISPOSITION_META[created.disposition].label}). Status: not_applied.`,
      );
      await loadWorkflow(undefined, selectedPackageId, created.recommendation_id, null, true);
    } catch (err) {
      setActionError(
        err instanceof ApiClientError
          ? err.message
          : "Recommendation request failed or is unavailable.",
      );
    } finally {
      setActionBusy(null);
    }
  }

  async function handleGenerateAssessment() {
    if (!activeRec) return;
    setActionError(null);
    setActionStatus(null);
    setActionBusy("generate_assessment");
    try {
      const created = await generateAssessment(
        scope,
        investigationId,
        activeRec.recommendation_id,
        { operatorToken },
      );
      setActionStatus(
        `Engineering assessment computed (${READINESS_META[created.disposition].label}). 0 external AI calls.`,
      );
      await loadWorkflow(
        undefined,
        selectedPackageId,
        activeRec.recommendation_id,
        created.assessment_id,
        true,
      );
    } catch (err) {
      setActionError(
        err instanceof ApiClientError
          ? err.message
          : "Engineering assessment failed.",
      );
    } finally {
      setActionBusy(null);
    }
  }

  async function handleCreatePackage() {
    if (!activeRec || !activeAssessment) return;
    setActionError(null);
    setActionStatus(null);
    setActionBusy("create_package");
    try {
      const latestVer = versions.length > 0 ? versions[versions.length - 1]! : null;
      const { pkg: created } = await createApprovalPackage(
        scope,
        investigationId,
        {
          recommendation_id: activeRec.recommendation_id,
          assessment_id: activeAssessment.assessment_id,
          expected_previous_package_id: latestVer?.package_id ?? null,
        },
        { operatorToken },
      );
      setActionStatus(
        `Approval package revision ${created.revision} created (immutable, not_applied, 0 external AI calls).`,
      );
      await loadWorkflow(
        undefined,
        created.package_id,
        activeRec.recommendation_id,
        activeAssessment.assessment_id,
        true,
      );
    } catch (err) {
      setActionError(
        err instanceof ApiClientError
          ? err.message
          : "Approval package creation failed.",
      );
    } finally {
      setActionBusy(null);
    }
  }

  async function handleDownload(format: "json" | "md") {
    if (!pkg) return;
    setActionError(null);
    setActionBusy(`export_${format}`);
    try {
      const { filename } = await downloadPackageExport(
        scope,
        investigationId,
        pkg.package_id,
        format,
        { operatorToken },
      );
      setActionStatus(`Downloaded ${filename}.`);
    } catch (err) {
      setActionError(
        err instanceof ApiClientError
          ? err.message
          : `Failed to download ${format.toUpperCase()} export.`,
      );
    } finally {
      setActionBusy(null);
    }
  }

  async function copy(val: string, key: string) {
    if (await copyToClipboard(val)) {
      setCopiedKey(key);
      setTimeout(() => setCopiedKey(null), 1500);
    }
  }

  const effectiveOutcome =
    pkg?.incident.selected_outcome ?? investigationOutcome ?? null;
  const requiresLiveAiForRec = effectiveOutcome === "diagnosed";
  const liveAiUnavailable = requiresLiveAiForRec && providerMode !== "live";

  const latestVersion = versions.length > 0 ? versions[versions.length - 1]! : null;
  const assessedMatchesPackage =
    Boolean(activeAssessment && pkg && pkg.source.assessment_id === activeAssessment.assessment_id);
  const canCreateNewPackage = Boolean(activeRec && activeAssessment && (!pkg || !assessedMatchesPackage));

  const stages: WorkflowStage[] = [
    {
      id: "signal",
      label: "Abnormal signal",
      state: "done",
      detail: pkg?.incident.title ?? "Captured anomaly signal",
      onClick: pkg ? () => scrollTo("l2-summary") : undefined,
    },
    {
      id: "investigation",
      label: "Investigation",
      state: "done",
      detail:
        pkg?.incident.original_investigation_state ??
        investigationState ??
        "Completed",
      onClick: pkg ? () => scrollTo("l2-summary") : undefined,
    },
    {
      id: "rca",
      label: "Verified RCA",
      state:
        effectiveOutcome === "diagnosed"
          ? "done"
          : effectiveOutcome === "dismissed"
            ? "done"
            : "conditional",
      detail:
        effectiveOutcome === "diagnosed"
          ? "Selected host diagnosis"
          : effectiveOutcome === "dismissed"
            ? "Healthy dismissal"
            : "Inconclusive / unverified",
      onClick: pkg ? () => scrollTo("l2-summary") : undefined,
    },
    {
      id: "recommendation",
      label: "Recommendation",
      state: activeRec
        ? activeRec.disposition === "abstain"
          ? "blocked"
          : activeRec.model_proposal
            ? "done"
            : "conditional"
        : liveAiUnavailable
          ? "blocked"
          : "current",
      detail: activeRec
        ? DISPOSITION_META[activeRec.disposition].label
        : liveAiUnavailable
          ? "Live AI unavailable"
          : "Ready to request",
      onClick: () => scrollTo("l2-intervention"),
    },
    {
      id: "assessment",
      label: "Assessment",
      state: activeAssessment
        ? activeAssessment.disposition === "conditional" ||
          activeAssessment.disposition === "further_investigation"
          ? "conditional"
          : activeAssessment.disposition === "unsupported_or_unsafe"
            ? "blocked"
            : "done"
        : activeRec
          ? "current"
          : "pending",
      detail: activeAssessment
        ? READINESS_META[activeAssessment.disposition].shortLabel
        : activeRec
          ? "Compute deterministically"
          : "Needs recommendation",
      onClick: () => scrollTo("l2-assessment"),
    },
    {
      id: "package",
      label: "Approval package",
      state: pkg
        ? review && !review.is_current
          ? "blocked"
          : "done"
        : activeAssessment
          ? "current"
          : "pending",
      detail: pkg
        ? `Rev ${pkg.revision}${review && !review.is_current ? ` · ${review.effective_review_status}` : ""}`
        : activeAssessment
          ? "Create immutable package"
          : "Needs assessment",
      onClick: () => scrollTo("l2-approval"),
    },
    {
      id: "decision",
      label: "Human decision",
      state: review
        ? review.effective_review_status === "test_decision_only"
          ? "test_only"
          : review.effective_review_status === "endorsed_conditional" ||
              review.effective_review_status === "further_investigation_requested"
            ? "conditional"
            : review.effective_review_status === "rejected"
              ? "blocked"
              : review.effective_review_status === "endorsed_for_review"
                ? "done"
                : "current"
        : "pending",
      detail: review
        ? `${decisions.length} recorded · not_applied`
        : "Awaiting package",
      onClick: () => scrollTo("l2-approval"),
    },
  ];

  // Unified data bindings (prefer immutable package snapshot when available, else assessment/rec)
  const displayImpact = pkg?.impact ?? activeAssessment?.impact ?? null;
  const displayRisks = pkg?.risks ?? activeAssessment?.risks ?? [];
  const displayPrereqs =
    pkg?.prerequisites ?? activeAssessment?.preconditions_and_unknowns ?? [];
  const displayValidation =
    pkg?.validation_plan ?? activeAssessment?.validation_plan ?? [];
  const displayRollback = pkg?.rollback ?? activeAssessment?.rollback ?? null;
  const displayAlternatives =
    pkg?.alternatives ?? activeAssessment?.alternatives ?? [];
  const displayReadiness =
    pkg?.engineering_readiness ?? activeAssessment?.disposition ?? null;
  const displayDecisionSummary =
    pkg?.decision_summary ?? activeAssessment?.disposition_reason ?? null;
  const displayProposal =
    pkg?.intervention?.proposal ?? activeRec?.model_proposal ?? null;
  const displayTargets =
    pkg?.intervention?.targets ?? activeRec?.targets ?? [];
  const displayAttribution: ProviderAttributionEntry[] =
    pkg?.provider_attribution ?? activeRec?.usage ?? [];

  const recSourceMeta = activeRec
    ? describeRecommendationSource(activeRec.usage)
    : displayAttribution.length > 0
      ? describeRecommendationSource(
          displayAttribution.filter((u) => u.stage === "recommendation" || !u.stage),
        )
      : null;

  const groupedValidation = useMemo(() => {
    return {
      pre_change: displayValidation.filter((s) => s.phase === "pre_change"),
      post_change: displayValidation.filter((s) => s.phase === "post_change"),
      regression: displayValidation.filter((s) => s.phase === "regression"),
    };
  }, [displayValidation]);

  const signalObj = pkg?.incident.signal ?? null;
  const rcaRootCause = pkg?.rca.root_cause ?? null;
  const rcaConfidence = pkg?.rca.confidence ?? null;
  const rcaScore =
    rcaConfidence && typeof rcaConfidence.score === "number"
      ? rcaConfidence.score
      : null;

  return (
    <div ref={containerRef} className="space-y-6">
      {/* Workflow Progress Header */}
      <div className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="text-[16px] font-semibold text-[#141E26]">
              Level 2 remediation &amp; human approval workflow
            </h3>
            <NotAppliedBadge />
            <Tag>{scope === "imported" ? "Judge session scope" : "Operator-native scope"}</Tag>
            {recSourceMeta && (
              <StatusMark variant="tag" tone={recSourceMeta.tone}>
                {recSourceMeta.label}
              </StatusMark>
            )}
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Button
              size="sm"
              disabled={loading || Boolean(actionBusy)}
              onClick={() => void loadWorkflow(undefined, selectedPackageId, selectedRecId, selectedAssessmentId)}
            >
              {Icons.refresh}
              Refresh
            </Button>
            {pkg && (
              <>
                <Button
                  size="sm"
                  disabled={Boolean(actionBusy)}
                  onClick={() => void handleDownload("json")}
                >
                  {Icons.download}
                  {actionBusy === "export_json" ? "Downloading…" : "JSON export"}
                </Button>
                <Button
                  size="sm"
                  disabled={Boolean(actionBusy)}
                  onClick={() => void handleDownload("md")}
                >
                  {Icons.download}
                  {actionBusy === "export_md" ? "Downloading…" : "Markdown export"}
                </Button>
              </>
            )}
          </div>
        </div>

        <WorkflowPipelineBar stages={stages} />
      </div>

      {/* Inline Action Feedback */}
      {actionError && (
        <Notice tone="error" role="alert" title="Action unavailable.">
          {actionError}
        </Notice>
      )}
      {actionStatus && (
        <Notice tone="ok" role="status">
          {actionStatus}
        </Notice>
      )}

      {/* Loading / Auth-required / Error states */}
      {loading && (
        <Panel className="px-6">
          <LoadingRow label="Loading recommendations, engineering assessments, and approval packages…" />
        </Panel>
      )}

      {!loading && loadError && (
        <Panel className="p-6 space-y-4">
          <Notice
            tone={loadError.status === 403 ? "warn" : "error"}
            role="alert"
            title={
              loadError.status === 403
                ? "Authorization required."
                : "Workflow records unavailable."
            }
          >
            <p className="mt-1">{loadError.message}</p>
            {loadError.status === 403 && scope === "imported" && (
              <p className="mt-1 text-[12px]">
                Your judge session may have expired. Reopen the Import Incident workspace to establish a new session.
              </p>
            )}
          </Notice>

          {loadError.status === 403 && scope === "native" && (
            <div className="flex flex-wrap items-end gap-3">
              <label className="min-w-[240px] flex-1 block text-[12.5px] font-medium text-[#141E26]">
                Shared operator token (memory only)
                <input
                  type="password"
                  autoComplete="off"
                  value={operatorToken}
                  onChange={(e) => setOperatorToken(e.target.value)}
                  className="mt-1 h-9 w-full rounded-md border border-[#CFD7E0] bg-white px-3 font-mono text-[12.5px]"
                />
              </label>
              <Button variant="primary" size="md" onClick={() => void loadWorkflow()}>
                Retry with token
              </Button>
            </div>
          )}

          {loadError.status !== 403 && (
            <Button size="sm" onClick={() => void loadWorkflow()}>
              {Icons.refresh}
              Retry
            </Button>
          )}
        </Panel>
      )}

      {!loading && !loadError && (
        <>
          {/* Next-step Controls Bar (Deterministic transitions & guarded recommendation request) */}
          <Panel className="p-4 sm:p-5">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div className="min-w-0 space-y-1">
                <p className="text-[13.5px] font-semibold text-[#141E26]">
                  Workflow actions &amp; saved revisions
                </p>
                <p className="text-[12px] text-[#5A6A79]">
                  {recommendations.length} recommendation{recommendations.length === 1 ? "" : "s"}
                  {" · "}
                  {assessments.length} assessment{assessments.length === 1 ? "" : "s"}
                  {" · "}
                  {versions.length} package revision{versions.length === 1 ? "" : "s"}
                  {latestVersion ? ` (latest Rev ${latestVersion.revision})` : ""}
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                {recommendations.length > 1 && (
                  <select
                    aria-label="Select recommendation"
                    value={activeRec?.recommendation_id ?? ""}
                    onChange={(e) => void handleSelectRecommendation(e.target.value)}
                    className="h-8 rounded-md border border-[#CFD7E0] bg-white px-2.5 text-[12.5px] text-[#141E26]"
                  >
                    {recommendations.map((r, i) => (
                      <option key={r.recommendation_id} value={r.recommendation_id}>
                        Rec {recommendations.length - i}: {r.disposition} ({shortId(r.recommendation_id)})
                      </option>
                    ))}
                  </select>
                )}

                {activeRec && !activeAssessment && (
                  <Button
                    size="sm"
                    variant="primary"
                    disabled={Boolean(actionBusy)}
                    onClick={() => void handleGenerateAssessment()}
                  >
                    {actionBusy === "generate_assessment"
                      ? "Assessing…"
                      : "Generate engineering assessment (0 AI calls)"}
                  </Button>
                )}

                {canCreateNewPackage && (
                  <Button
                    size="sm"
                    variant="primary"
                    disabled={Boolean(actionBusy)}
                    onClick={() => void handleCreatePackage()}
                  >
                    {actionBusy === "create_package"
                      ? "Creating…"
                      : pkg
                        ? "Create new package revision (0 AI calls)"
                        : "Create approval package (0 AI calls)"}
                  </Button>
                )}

                {!activeRec && (
                  <Button
                    size="sm"
                    variant={liveAiUnavailable ? "default" : "primary"}
                    disabled={Boolean(actionBusy) || liveAiUnavailable}
                    onClick={() => void handleRequestRecommendation()}
                    title={
                      liveAiUnavailable
                        ? "Live external AI provider mode is not enabled on this server."
                        : undefined
                    }
                  >
                    {actionBusy === "generate_rec"
                      ? "Requesting…"
                      : requiresLiveAiForRec
                        ? "Request recommendation (authorized live AI)"
                        : "Record deterministic recommendation (0 AI calls)"}
                  </Button>
                )}
              </div>
            </div>

            {liveAiUnavailable && !activeRec && (
              <div className="mt-3">
                <Notice tone="warn">
                  External AI recommendation generation is currently unavailable on this server
                  (<code className="font-mono">provider_mode={providerMode ?? "unknown"}</code>).
                  Live provider calls are never silently replaced with simulated output. Inspect retained genuine cases (such as the T01 reference) to review the complete workflow.
                </Notice>
              </div>
            )}
          </Panel>

          {/* Empty state when no Level 2 records exist yet */}
          {!activeRec && !activeAssessment && !pkg && (
            <EmptyState
              title="No remediation recommendation recorded yet"
              description={
                requiresLiveAiForRec
                  ? liveAiUnavailable
                    ? "This diagnosed investigation does not have a persisted recommendation yet, and external live AI generation is disabled on this server. No simulated result has been substituted."
                    : "Request a bounded, grounding-checked remediation recommendation through the authorized backend pathway to begin assessment and human review."
                  : "Record a deterministic recommendation (0 external AI calls) to generate the corresponding engineering assessment and reviewable approval package."
              }
            />
          )}

          {/* SECTION 1: INCIDENT SUMMARY & VERIFIED RCA */}
          {pkg && (
            <Panel className="overflow-hidden">
              <div id="l2-summary" className="scroll-mt-20 border-b border-[#EAEEF2] px-5 py-4 sm:px-6">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="inline-flex h-5 w-5 items-center justify-center rounded-full bg-[#0F6A6E] text-[11px] font-semibold text-white">
                      1
                    </span>
                    <h4 className="text-[15px] font-semibold text-[#141E26]">
                      Incident summary &amp; verified diagnosis
                    </h4>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <EpistemicBadge authority="observed" />
                    <EpistemicBadge authority="selected_host_verification" />
                  </div>
                </div>
              </div>

              <div className="space-y-6 p-5 sm:p-6">
                <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
                  {/* What happened & Where */}
                  <div className="space-y-3">
                    <p className="text-[16px] font-semibold text-[#141E26]">
                      {pkg.incident.title}
                    </p>
                    <dl className="grid grid-cols-2 gap-3 rounded-lg bg-[#F8FAFB] p-4 text-[12.5px]">
                      <div>
                        <dt className="text-[#5A6A79]">Affected components</dt>
                        <dd className="mt-0.5 flex flex-wrap gap-1.5">
                          {pkg.incident.components.map((c) => (
                            <code
                              key={c}
                              className="rounded bg-white px-1.5 py-0.5 font-mono text-[11.5px] font-semibold text-[#141E26] ring-1 ring-[#E0E6EC]"
                            >
                              {c}
                            </code>
                          ))}
                        </dd>
                      </div>
                      <div>
                        <dt className="text-[#5A6A79]">Original vs selected state</dt>
                        <dd className="mt-0.5 space-y-0.5">
                          <span className="block text-[#5A6A79]">
                            Original: <strong className="text-[#141E26]">{humanizeCode(pkg.incident.original_investigation_state)}</strong>
                          </span>
                          <span className="block text-[#15633A]">
                            Selected: <strong>{humanizeCode(pkg.incident.selected_outcome)}</strong>
                          </span>
                        </dd>
                      </div>
                      {signalObj && typeof signalObj.observed === "number" && (
                        <>
                          <div>
                            <dt className="text-[#5A6A79]">
                              Signal ({String(signalObj.metric_name ?? "metric")})
                            </dt>
                            <dd className="mt-0.5 font-semibold text-[#8A4B08] tabular-nums">
                              {signalObj.metric_name === "completeness_ratio"
                                ? `${(signalObj.observed * 100).toFixed(2)}%`
                                : String(signalObj.observed)}
                              {typeof signalObj.baseline === "number" && (
                                <span className="ml-1.5 font-normal text-[#5A6A79]">
                                  vs {signalObj.metric_name === "completeness_ratio"
                                    ? `${(signalObj.baseline * 100).toFixed(2)}%`
                                    : String(signalObj.baseline)} baseline
                                </span>
                              )}
                            </dd>
                          </div>
                          <div>
                            <dt className="text-[#5A6A79]">Detection window</dt>
                            <dd className="mt-0.5 text-[11.5px] text-[#141E26] tabular-nums">
                              {typeof signalObj.window_start === "string"
                                ? `${formatDateTimeUtc(signalObj.window_start).slice(0, 19)} → ${typeof signalObj.window_end === "string" ? formatDateTimeUtc(signalObj.window_end).slice(11, 19) : ""} UTC`
                                : "—"}
                            </dd>
                          </div>
                        </>
                      )}
                      {signalObj && typeof signalObj.description === "string" && (
                        <div className="col-span-2">
                          <dt className="text-[#5A6A79]">Imported signal</dt>
                          <dd className="mt-0.5 text-[#141E26]">
                            {signalObj.description}
                          </dd>
                        </div>
                      )}
                    </dl>
                  </div>

                  {/* Verified RCA & Heuristic Score */}
                  <div className="space-y-3 rounded-lg border border-[#D5EADB] bg-[#F7FCF9] p-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="text-[12px] font-semibold text-[#15633A]">
                        Selected host-verified root cause
                      </span>
                      {rcaScore !== null && (
                        <span className="text-[12.5px] font-semibold text-[#141E26] tabular-nums">
                          {rcaScore}/100 · uncalibrated heuristic
                        </span>
                      )}
                    </div>
                    <p className="text-[13.5px] font-medium leading-5 text-[#141E26]">
                      {rcaRootCause && typeof rcaRootCause.statement === "string"
                        ? rcaRootCause.statement
                        : rcaRootCause
                          ? JSON.stringify(rcaRootCause)
                          : "No verified root cause selected."}
                    </p>
                    {rcaRootCause && typeof rcaRootCause.component_id === "string" && (
                      <div className="flex flex-wrap items-center gap-2 text-[12px]">
                        <Tag>Component: {rcaRootCause.component_id}</Tag>
                        {typeof rcaRootCause.mechanism_code === "string" && (
                          <Tag>{humanizeCode(rcaRootCause.mechanism_code)}</Tag>
                        )}
                      </div>
                    )}
                    {rcaScore !== null && (
                      <div className="space-y-1 pt-1">
                        <ConfidenceMeter
                          score={rcaScore}
                          label="Uncalibrated heuristic evidence-strength score"
                        />
                        <p className="text-[11.5px] text-[#5A6A79]">
                          {typeof rcaConfidence?.explanation === "string"
                            ? rcaConfidence.explanation
                            : "Heuristic evidence-strength score — NOT calibrated diagnostic accuracy or probability."}
                        </p>
                      </div>
                    )}
                  </div>
                </div>

                {/* Concise evidence-grounded reasoning summary */}
                {pkg.reasoning_summary.length > 0 && (
                  <div className="space-y-2.5">
                    <h5 className="text-[13.5px] font-semibold text-[#141E26]">
                      Key findings &amp; causal basis
                    </h5>
                    <ul className="divide-y divide-[#EAEEF2] rounded-lg border border-[#E0E6EC] bg-white">
                      {pkg.reasoning_summary.map((f, idx) => (
                        <li
                          key={`${f.code}-${idx}`}
                          className="flex flex-wrap items-start justify-between gap-3 px-4 py-3 text-[12.5px]"
                        >
                          <div className="min-w-0 flex-1 space-y-1">
                            <div className="flex flex-wrap items-center gap-2">
                              <EpistemicBadge authority={f.authority} />
                              <span className="font-medium text-[#141E26]">
                                {f.description}
                              </span>
                            </div>
                          </div>
                          {f.evidence_refs.length > 0 && (
                            <EvidenceRefList
                              refs={f.evidence_refs}
                              evidenceMap={evidenceMap}
                              onInspect={setInspectRef}
                              maxVisible={2}
                            />
                          )}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {pkg.rca.competing_hypotheses.length > 0 && (
                  <details className="rounded-lg bg-[#F8FAFB] px-4 py-3 text-[12.5px]">
                    <summary className="cursor-pointer font-medium text-[#3F4E5E] hover:text-[#141E26]">
                      Competing / historical hypotheses ({pkg.rca.competing_hypotheses.length})
                    </summary>
                    <ul className="mt-2.5 space-y-2 border-t border-[#EAEEF2] pt-2.5">
                      {pkg.rca.competing_hypotheses.map((h, i) => (
                        <li key={i} className="flex flex-wrap items-center justify-between gap-2">
                          <span className="text-[#3F4E5E]">
                            {typeof h.statement === "string"
                              ? h.statement
                              : typeof h.reference === "string"
                                ? h.reference
                                : JSON.stringify(h)}
                          </span>
                          {typeof h.status === "string" && (
                            <Tag>{humanizeCode(h.status)}</Tag>
                          )}
                        </li>
                      ))}
                    </ul>
                  </details>
                )}
              </div>
            </Panel>
          )}

          {/* SECTION 2: RECOMMENDED INTERVENTION */}
          {(activeRec || pkg) && (
            <Panel className="overflow-hidden">
              <div id="l2-intervention" className="scroll-mt-20 border-b border-[#EAEEF2] px-5 py-4 sm:px-6">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="inline-flex h-5 w-5 items-center justify-center rounded-full bg-[#0F6A6E] text-[11px] font-semibold text-white">
                      2
                    </span>
                    <h4 className="text-[15px] font-semibold text-[#141E26]">
                      Recommended intervention
                    </h4>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <EpistemicBadge authority="model_proposed" />
                    {activeRec && (
                      <StatusMark variant="tag" tone={DISPOSITION_META[activeRec.disposition].tone}>
                        {DISPOSITION_META[activeRec.disposition].label}
                      </StatusMark>
                    )}
                    <NotAppliedBadge />
                  </div>
                </div>
              </div>

              <div className="space-y-5 p-5 sm:p-6">
                {!displayProposal ? (
                  <Notice tone="neutral" title="No remediation proposal generated.">
                    {activeRec
                      ? `Disposition: ${DISPOSITION_META[activeRec.disposition].label} (${humanizeCode(activeRec.reason)}). Host validation: ${humanizeCode(activeRec.host_validation)}.`
                      : "This package does not include an eligible remediation proposal."}
                  </Notice>
                ) : (
                  <>
                    <div className="rounded-lg border-l-[3px] border-l-[#C46E12] bg-[#FFFDF8] p-4 space-y-2">
                      <div className="flex flex-wrap items-center gap-2 text-[12px]">
                        <Tag>Category: {humanizeCode(displayProposal.category)}</Tag>
                        {activeRec && (
                          <Tag>Host validation: {humanizeCode(activeRec.host_validation)}</Tag>
                        )}
                      </div>
                      <p className="text-[14.5px] font-semibold leading-6 text-[#141E26]">
                        {displayProposal.intervention}
                      </p>
                      <p className="text-[13px] leading-5 text-[#3F4E5E]">
                        <span className="font-semibold text-[#141E26]">Model rationale:</span>{" "}
                        {displayProposal.rationale}
                      </p>
                    </div>

                    {displayTargets.length > 0 && (
                      <div className="space-y-2">
                        <h5 className="text-[13.5px] font-semibold text-[#141E26]">
                          Target components &amp; captured versions
                        </h5>
                        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                          {displayTargets.map((t) => (
                            <div
                              key={t.id}
                              className="rounded-lg border border-[#E0E6EC] bg-[#F8FAFB] p-3.5 space-y-2 text-[12.5px]"
                            >
                              <div className="flex flex-wrap items-center justify-between gap-2">
                                <code className="font-mono text-[12.5px] font-semibold text-[#141E26]">
                                  {t.identity}
                                </code>
                                <Tag>{t.kind}</Tag>
                              </div>
                              <p className="flex flex-wrap items-center gap-1.5 text-[12px] text-[#5A6A79]">
                                <span>Captured version:</span>
                                <code
                                  className="font-mono text-[#141E26]"
                                  title={t.source_version}
                                >
                                  {t.source_version.length > 20
                                    ? `${shortId(t.source_version, 16)}…`
                                    : t.source_version}
                                </code>
                                {t.source_version.length > 20 && (
                                  <button
                                    type="button"
                                    onClick={() => void copy(t.source_version, `ver-${t.id}`)}
                                    className="text-[11px] font-medium text-[#0F6A6E] hover:underline"
                                  >
                                    {copiedKey === `ver-${t.id}` ? "Copied" : "Copy"}
                                  </button>
                                )}
                              </p>
                              <EvidenceRefList
                                refs={t.evidence_refs}
                                evidenceMap={evidenceMap}
                                onInspect={setInspectRef}
                                maxVisible={2}
                              />
                              {t.captured_content && (
                                <details className="pt-1">
                                  <summary className="cursor-pointer text-[11.5px] font-medium text-[#0F6A6E] hover:underline">
                                    View sanitized captured diff / content
                                  </summary>
                                  <pre className="mt-2 max-h-48 overflow-auto rounded bg-white p-2.5 text-[11px] leading-4 text-[#141E26] border border-[#E0E6EC]">
                                    {t.captured_content}
                                  </pre>
                                </details>
                              )}
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
                      <div className="space-y-2">
                        <div className="flex items-center gap-2">
                          <h5 className="text-[13px] font-semibold text-[#141E26]">
                            Model-expected effects
                          </h5>
                          <EpistemicBadge authority="conditional_advice" />
                        </div>
                        <ul className="list-disc space-y-1 pl-5 text-[12.5px] text-[#3F4E5E]">
                          {displayProposal.expected_effects.map((e, i) => (
                            <li key={i}>{e}</li>
                          ))}
                        </ul>
                      </div>
                      <div className="space-y-2">
                        <div className="flex items-center gap-2">
                          <h5 className="text-[13px] font-semibold text-[#141E26]">
                            Model-noted missing information
                          </h5>
                          <EpistemicBadge authority="missing_evidence" />
                        </div>
                        <ul className="list-disc space-y-1 pl-5 text-[12.5px] text-[#8A4B08]">
                          {displayProposal.missing_information.map((m, i) => (
                            <li key={i}>{m}</li>
                          ))}
                        </ul>
                      </div>
                    </div>

                    {displayProposal.patch && (
                      <details className="rounded-lg border border-[#E0E6EC] bg-[#F8FAFB] px-4 py-3">
                        <summary className="cursor-pointer text-[13px] font-medium text-[#141E26]">
                          Proposed patch diff (inert advice — not applied)
                        </summary>
                        <div className="mt-3 grid grid-cols-1 gap-3 md:grid-cols-2">
                          <div>
                            <p className="mb-1 text-[11px] font-semibold text-[#9E1C36]">Before</p>
                            <pre className="max-h-56 overflow-auto rounded border border-[#F5C6CE] bg-[#FFF4F5] p-3 text-[11px] text-[#141E26]">
                              {displayProposal.patch.before}
                            </pre>
                          </div>
                          <div>
                            <p className="mb-1 text-[11px] font-semibold text-[#15633A]">After (proposed)</p>
                            <pre className="max-h-56 overflow-auto rounded border border-[#C2E5D0] bg-[#F1FAF5] p-3 text-[11px] text-[#141E26]">
                              {displayProposal.patch.after}
                            </pre>
                          </div>
                        </div>
                      </details>
                    )}

                    {displayProposal.evidence_refs.length > 0 && (
                      <div className="flex flex-wrap items-center gap-2 border-t border-[#EAEEF2] pt-3">
                        <span className="text-[12px] text-[#5A6A79]">Cited evidence:</span>
                        <EvidenceRefList
                          refs={displayProposal.evidence_refs}
                          evidenceMap={evidenceMap}
                          onInspect={setInspectRef}
                          maxVisible={5}
                        />
                      </div>
                    )}
                  </>
                )}
              </div>
            </Panel>
          )}

          {/* SECTION 3: ENGINEERING ASSESSMENT */}
          {displayImpact && displayReadiness && (
            <Panel className="overflow-hidden">
              <div id="l2-assessment" className="scroll-mt-20 border-b border-[#EAEEF2] px-5 py-4 sm:px-6">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="inline-flex h-5 w-5 items-center justify-center rounded-full bg-[#0F6A6E] text-[11px] font-semibold text-white">
                      3
                    </span>
                    <h4 className="text-[15px] font-semibold text-[#141E26]">
                      Engineering assessment — impact, risks &amp; prerequisites
                    </h4>
                  </div>
                  <ReadinessBadge readiness={displayReadiness} />
                </div>
              </div>

              <div className="space-y-8 p-5 sm:p-6">
                {displayDecisionSummary && (
                  <Notice
                    tone={READINESS_META[displayReadiness].tone === "ok" ? "ok" : READINESS_META[displayReadiness].tone === "error" ? "error" : "warn"}
                    title={`${READINESS_META[displayReadiness].label}.`}
                  >
                    {displayDecisionSummary}
                  </Notice>
                )}

                {/* Populations & Metric Deviation Chart */}
                <PopulationComparisonChart
                  populations={displayImpact.populations}
                  deviations={displayImpact.metric_deviations}
                  predictions={displayImpact.conditional_predictions}
                  evidenceMap={evidenceMap}
                  onInspectEvidence={setInspectRef}
                />

                {/* Unmeasured Business Impact Boundaries */}
                <dl className="grid grid-cols-2 gap-4 rounded-lg border border-[#E0E6EC] bg-[#F8FAFB] p-4 text-[12.5px] sm:grid-cols-4">
                  {[
                    { label: "Business impact", val: displayImpact.business_impact },
                    { label: "SLA breach", val: displayImpact.sla_breach },
                    { label: "Recovery duration", val: displayImpact.recovery_duration },
                    { label: "Infrastructure cost", val: displayImpact.infrastructure_cost },
                  ].map((item) => (
                    <div key={item.label}>
                      <dt className="text-[#5A6A79]">{item.label}</dt>
                      <dd className="mt-0.5 font-semibold text-[#3F4E5E]">
                        {item.val ?? "Unknown (not captured)"}
                      </dd>
                    </div>
                  ))}
                </dl>

                {/* Change Reach Diagram */}
                <ChangeReachDiagram
                  reach={displayImpact.potential_change_reach}
                  evidenceMap={evidenceMap}
                  onInspectEvidence={setInspectRef}
                />

                {/* Unresolved Prerequisites & Unknowns */}
                {displayPrereqs.length > 0 && (
                  <div className="space-y-3">
                    <div className="flex flex-wrap items-center gap-2">
                      <h5 className="text-[14px] font-semibold text-[#141E26]">
                        Unresolved prerequisites &amp; unknowns ({displayPrereqs.length})
                      </h5>
                      <EpistemicBadge authority="missing_evidence" />
                    </div>
                    <ul className="grid grid-cols-1 gap-2.5 md:grid-cols-2">
                      {displayPrereqs.map((p, idx) => (
                        <li
                          key={`${p.code}-${idx}`}
                          className="rounded-lg border border-[#E0E6EC] bg-white p-3.5 space-y-2 text-[12.5px]"
                        >
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <span className="font-semibold text-[#141E26]">
                              {humanizeCode(p.code)}
                            </span>
                            <EpistemicBadge authority={p.authority} />
                          </div>
                          <p className="text-[#3F4E5E] leading-5">{p.description}</p>
                          {p.evidence_refs.length > 0 && (
                            <EvidenceRefList
                              refs={p.evidence_refs}
                              evidenceMap={evidenceMap}
                              onInspect={setInspectRef}
                              maxVisible={2}
                            />
                          )}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {/* Risks Table */}
                {displayRisks.length > 0 && (
                  <div className="space-y-3">
                    <div className="flex flex-wrap items-baseline justify-between gap-2">
                      <h5 className="text-[14px] font-semibold text-[#141E26]">
                        Identified risk dimensions ({displayRisks.length})
                      </h5>
                      <span className="text-[12px] text-[#5A6A79]">
                        Severity &amp; likelihood stay unknown until independently verified
                      </span>
                    </div>
                    <div className="overflow-x-auto rounded-lg border border-[#E0E6EC]">
                      <table className="w-full min-w-[700px] text-left text-[12.5px]">
                        <thead className="border-b border-[#EAEEF2] bg-[#F8FAFB] text-[11.5px] font-medium text-[#5A6A79]">
                          <tr>
                            <th className="py-2.5 pl-4 pr-3 font-medium">Dimension</th>
                            <th className="px-3 py-2.5 font-medium">Risk &amp; consequence</th>
                            <th className="px-3 py-2.5 font-medium">Required prerequisite</th>
                            <th className="px-3 py-2.5 font-medium">Calibration</th>
                            <th className="py-2.5 pl-3 pr-4 font-medium">Evidence</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[#EAEEF2] bg-white">
                          {displayRisks.map((r, idx) => (
                            <tr key={`${r.dimension}-${idx}`} className="align-top">
                              <td className="py-3 pl-4 pr-3 whitespace-nowrap">
                                <span className="block font-semibold text-[#141E26]">
                                  {humanizeCode(r.dimension)}
                                </span>
                                <EpistemicBadge authority={r.authority} className="mt-1" />
                              </td>
                              <td className="max-w-[300px] px-3 py-3 space-y-1">
                                <p className="text-[#141E26]">{r.description}</p>
                                <p className="text-[11.5px] text-[#5A6A79]">
                                  Consequence: {r.consequence}
                                </p>
                              </td>
                              <td className="max-w-[240px] px-3 py-3 text-[#3F4E5E]">
                                {r.prerequisite}
                              </td>
                              <td className="px-3 py-3 whitespace-nowrap text-[11.5px] text-[#5A6A79]">
                                Severity: {r.severity}
                                <br />
                                Likelihood: {r.likelihood}
                              </td>
                              <td className="py-3 pl-3 pr-4">
                                <EvidenceRefList
                                  refs={r.evidence_refs}
                                  evidenceMap={evidenceMap}
                                  onInspect={setInspectRef}
                                  maxVisible={2}
                                />
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}

                {/* Alternatives */}
                {displayAlternatives.length > 0 && (
                  <div className="space-y-3">
                    <h5 className="text-[14px] font-semibold text-[#141E26]">
                      Alternatives considered ({displayAlternatives.length})
                    </h5>
                    <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
                      {displayAlternatives.map((alt, idx) => (
                        <div
                          key={idx}
                          className="rounded-lg border border-[#E0E6EC] bg-[#F8FAFB] p-4 space-y-2.5 text-[12.5px]"
                        >
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <EpistemicBadge authority={alt.authority} />
                            <Tag>{humanizeCode(alt.disposition)}</Tag>
                          </div>
                          <p className="font-semibold text-[#141E26]">{alt.proposal}</p>
                          <p className="text-[#3F4E5E]">
                            <span className="font-medium">Conditional benefit:</span>{" "}
                            {alt.potential_benefit}
                          </p>
                          {alt.tradeoffs.length > 0 && (
                            <p className="text-[12px] text-[#5A6A79]">
                              <span className="font-medium text-[#3F4E5E]">Trade-offs:</span>{" "}
                              {alt.tradeoffs.join(" · ")}
                            </p>
                          )}
                          {alt.prerequisites.length > 0 && (
                            <p className="text-[12px] text-[#8A4B08]">
                              <span className="font-medium">Prerequisites:</span>{" "}
                              {alt.prerequisites.join(" · ")}
                            </p>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </Panel>
          )}

          {/* SECTION 4: VALIDATION & ROLLBACK */}
          {(displayValidation.length > 0 || displayRollback) && (
            <Panel className="overflow-hidden">
              <div id="l2-validation" className="scroll-mt-20 border-b border-[#EAEEF2] px-5 py-4 sm:px-6">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="inline-flex h-5 w-5 items-center justify-center rounded-full bg-[#0F6A6E] text-[11px] font-semibold text-white">
                      4
                    </span>
                    <h4 className="text-[15px] font-semibold text-[#141E26]">
                      Validation plan &amp; rollback assessment
                    </h4>
                  </div>
                  <Tag>All steps not_executed</Tag>
                </div>
              </div>

              <div className="space-y-8 p-5 sm:p-6">
                {/* Rollback Assessment */}
                {displayRollback && (
                  <div className="space-y-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <h5 className="text-[14px] font-semibold text-[#141E26]">
                        Rollback recoverability
                      </h5>
                      <StatusMark
                        variant="tag"
                        tone={
                          (ROLLBACK_LABEL[displayRollback.disposition]?.tone ?? "warn") as Tone
                        }
                      >
                        {ROLLBACK_LABEL[displayRollback.disposition]?.label ??
                          humanizeCode(displayRollback.disposition)}
                      </StatusMark>
                    </div>

                    {displayRollback.artifacts.length > 0 && (
                      <div className="overflow-x-auto rounded-lg border border-[#E0E6EC]">
                        <table className="w-full min-w-[540px] text-left text-[12.5px]">
                          <thead className="border-b border-[#EAEEF2] bg-[#F8FAFB] text-[11.5px] font-medium text-[#5A6A79]">
                            <tr>
                              <th className="py-2 pl-4 pr-3 font-medium">Component</th>
                              <th className="px-3 py-2 font-medium">Artifact identity</th>
                              <th className="px-3 py-2 font-medium">SHA-256 digest</th>
                              <th className="px-3 py-2 font-medium">Recoverability</th>
                              <th className="py-2 pl-3 pr-4 font-medium">Evidence</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-[#EAEEF2] bg-white">
                            {displayRollback.artifacts.map((art, i) => (
                              <tr key={`${art.identity}-${i}`}>
                                <td className="py-2.5 pl-4 pr-3 font-mono text-[12px] font-semibold text-[#141E26]">
                                  {art.component}
                                </td>
                                <td className="px-3 py-2.5 font-mono text-[11.5px] text-[#3F4E5E]">
                                  {shortId(art.identity, 12)}
                                </td>
                                <td className="px-3 py-2.5 font-mono text-[11.5px] text-[#5A6A79]">
                                  {art.sha256 ? shortId(art.sha256, 12) : "Missing"}
                                </td>
                                <td className="px-3 py-2.5">
                                  <StatusMark
                                    tone={art.status === "captured_identified" ? "ok" : "warn"}
                                  >
                                    {art.status === "captured_identified"
                                      ? "Captured"
                                      : "Unverified"}
                                  </StatusMark>
                                </td>
                                <td className="py-2.5 pl-3 pr-4">
                                  <EvidenceRefList
                                    refs={art.evidence_refs}
                                    evidenceMap={evidenceMap}
                                    onInspect={setInspectRef}
                                    maxVisible={1}
                                  />
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}

                    <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                      <div className="rounded-lg bg-[#F8FAFB] p-4 space-y-2 text-[12.5px]">
                        <p className="font-semibold text-[#141E26]">Trigger &amp; prerequisites</p>
                        <p className="text-[#3F4E5E]">
                          <span className="font-medium">Trigger:</span> {displayRollback.trigger}
                        </p>
                        <ul className="list-disc space-y-1 pl-5 text-[#3F4E5E]">
                          {displayRollback.prerequisites.map((p, i) => (
                            <li key={i}>{p}</li>
                          ))}
                        </ul>
                      </div>
                      <div className="rounded-lg bg-[#FFFDF8] p-4 space-y-2 text-[12.5px] border border-[#F2D5A3]">
                        <p className="font-semibold text-[#7A4107]">Residual risks &amp; verification</p>
                        <ul className="list-disc space-y-1 pl-5 text-[#5A4B26]">
                          {displayRollback.residual_risks.map((r, i) => (
                            <li key={i}>{r}</li>
                          ))}
                        </ul>
                        {displayRollback.post_rollback_verification.length > 0 && (
                          <p className="pt-1 text-[12px] text-[#3F4E5E]">
                            <span className="font-medium">Post-rollback check:</span>{" "}
                            {displayRollback.post_rollback_verification.join(" · ")}
                          </p>
                        )}
                      </div>
                    </div>
                  </div>
                )}

                {/* Validation Plan by Phase */}
                {displayValidation.length > 0 && (
                  <div className="space-y-4">
                    <h5 className="text-[14px] font-semibold text-[#141E26]">
                      Actionable validation plan ({displayValidation.length} checks)
                    </h5>
                    {(
                      [
                        { id: "pre_change", title: "Pre-change checks", items: groupedValidation.pre_change },
                        { id: "post_change", title: "Post-change checks", items: groupedValidation.post_change },
                        { id: "regression", title: "Regression checks", items: groupedValidation.regression },
                      ] as const
                    )
                      .filter((g) => g.items.length > 0)
                      .map((phase) => (
                        <div key={phase.id} className="space-y-2">
                          <h6 className="text-[12.5px] font-semibold text-[#3F4E5E]">
                            {phase.title} ({phase.items.length})
                          </h6>
                          <div className="space-y-2">
                            {phase.items.map((step) => (
                              <details
                                key={step.step_id}
                                className="rounded-lg border border-[#E0E6EC] bg-white px-4 py-3 text-[12.5px]"
                              >
                                <summary className="flex cursor-pointer flex-wrap items-center justify-between gap-2">
                                  <div className="flex min-w-0 flex-wrap items-center gap-2">
                                    <span className="details-chevron text-[#758494] transition-transform duration-150">
                                      {Icons.chevronRight}
                                    </span>
                                    <span className="font-semibold text-[#141E26]">
                                      {step.observable}
                                    </span>
                                    <Tag>{humanizeCode(step.threshold_basis)}</Tag>
                                  </div>
                                  <div className="flex shrink-0 items-center gap-2">
                                    <Tag>{humanizeCode(step.executability)}</Tag>
                                    <span className="font-mono text-[11px] text-[#758494]">
                                      {step.result}
                                    </span>
                                  </div>
                                </summary>
                                <div className="mt-3 space-y-2 border-t border-[#EAEEF2] pt-3 pl-5 text-[#3F4E5E]">
                                  <p>
                                    <span className="font-semibold text-[#141E26]">Acceptance:</span>{" "}
                                    {step.acceptance_condition}
                                  </p>
                                  <p>
                                    <span className="font-semibold text-[#141E26]">Failure condition:</span>{" "}
                                    {step.failure_condition}
                                  </p>
                                  <p className="text-[12px] text-[#5A6A79]">
                                    Population: {step.population}
                                    {step.baseline !== null && step.baseline !== undefined
                                      ? ` · Baseline: ${String(step.baseline)}`
                                      : ""}
                                    {step.current !== null && step.current !== undefined
                                      ? ` · Current: ${String(step.current)}`
                                      : ""}
                                  </p>
                                  {step.prerequisites.length > 0 && (
                                    <p className="text-[12px] text-[#8A4B08]">
                                      Prerequisites: {step.prerequisites.join(" · ")}
                                    </p>
                                  )}
                                  {step.evidence_refs.length > 0 && (
                                    <EvidenceRefList
                                      refs={step.evidence_refs}
                                      evidenceMap={evidenceMap}
                                      onInspect={setInspectRef}
                                      maxVisible={3}
                                    />
                                  )}
                                </div>
                              </details>
                            ))}
                          </div>
                        </div>
                      ))}
                  </div>
                )}
              </div>
            </Panel>
          )}

          {/* SECTION 5: APPROVAL PACKAGE, HUMAN REVIEW & HISTORY */}
          {pkg && review && (
            <div id="l2-approval" className="scroll-mt-20 space-y-5">
              <Panel className="p-5 sm:p-6 space-y-5">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="inline-flex h-5 w-5 items-center justify-center rounded-full bg-[#0F6A6E] text-[11px] font-semibold text-white">
                        5
                      </span>
                      <h4 className="text-[15.5px] font-semibold text-[#141E26]">
                        Approval package · Revision {pkg.revision}
                      </h4>
                      <ReadinessBadge readiness={pkg.engineering_readiness} />
                      <ReviewStatusBadge status={review.effective_review_status} />
                      <NotAppliedBadge />
                    </div>
                    <p className="text-[12.5px] text-[#5A6A79]">
                      Created {formatDateTimeUtc(pkg.created_at)} · {pkg.conditions.length} review conditions ·{" "}
                      {pkg.follow_up_questions.length} unresolved questions · {decisions.length} recorded decision{decisions.length === 1 ? "" : "s"}
                    </p>
                  </div>

                  {versions.length > 0 && (
                    <div className="flex flex-wrap items-center gap-2">
                      <label className="text-[12px] font-medium text-[#5A6A79]" htmlFor="pkg-version-select">
                        Revision:
                      </label>
                      <select
                        id="pkg-version-select"
                        value={pkg.package_id}
                        disabled={Boolean(actionBusy)}
                        onChange={(e) => void handleSelectPackageVersion(e.target.value)}
                        className="h-8 rounded-md border border-[#CFD7E0] bg-white px-2.5 text-[12.5px] text-[#141E26]"
                      >
                        {versions.map((v) => (
                          <option key={v.package_id} value={v.package_id}>
                            Rev {v.revision} ({shortId(v.package_id)}){v.package_id === latestVersion?.package_id ? " — latest" : " — superseded"}
                          </option>
                        ))}
                      </select>
                    </div>
                  )}
                </div>

                {review.effective_review_status === "test_decision_only" && (
                  <Notice tone="neutral" title="Authenticated test decision history.">
                    Every decision recorded on this package was submitted by an authenticated test principal
                    (<code className="font-mono">authenticated_test</code>) to exercise the workflow.
                    This does not constitute runtime human approval to modify any system.
                  </Notice>
                )}

                <div className="space-y-3">
                  <h5 className="text-[14px] font-semibold text-[#141E26]">
                    Append-only decision history ({decisions.length})
                  </h5>
                  <DecisionHistory
                    decisions={decisions}
                    evidenceMap={evidenceMap}
                    onInspectEvidence={setInspectRef}
                  />
                </div>
              </Panel>

              <HumanReviewForm
                scope={scope}
                investigationId={investigationId}
                pkg={pkg}
                review={review}
                operatorToken={operatorToken}
                onOperatorTokenChange={setOperatorToken}
                operatorAuthConfigured={operatorAuthConfigured}
                evidenceMap={evidenceMap}
                onInspectEvidence={setInspectRef}
                onDecisionRecorded={() => {
                  void loadWorkflow(
                    undefined,
                    pkg.package_id,
                    pkg.source.recommendation_id,
                    pkg.source.assessment_id,
                    true,
                  );
                }}
                onReloadRequested={() => {
                  void loadWorkflow(
                    undefined,
                    null,
                    selectedRecId,
                    selectedAssessmentId,
                  );
                }}
              />
            </div>
          )}

          {/* COLLAPSIBLE TECHNICAL DETAILS & FULL PROVENANCE */}
          {(pkg || activeAssessment || activeRec) && (
            <details className="rounded-[10px] border border-[#E0E6EC] bg-white px-5 py-4 text-[13px]">
              <summary className="flex cursor-pointer items-center gap-2 font-semibold text-[#3F4E5E] hover:text-[#141E26]">
                <span
                  className="details-chevron text-[#758494] transition-transform duration-150"
                  aria-hidden="true"
                >
                  {Icons.chevronRight}
                </span>
                Full technical provenance, digests &amp; provider attribution
              </summary>
              <div className="mt-4 space-y-6 border-t border-[#EAEEF2] pt-4">
                <dl className="divide-y divide-[#EAEEF2] text-[12.5px]">
                  {[
                    { label: "Investigation ID", val: investigationId },
                    { label: "Recommendation ID", val: pkg?.source.recommendation_id ?? activeRec?.recommendation_id ?? "—" },
                    { label: "Assessment ID", val: pkg?.source.assessment_id ?? activeAssessment?.assessment_id ?? "—" },
                    { label: "Approval package ID", val: pkg?.package_id ?? "—" },
                    { label: "Package SHA-256", val: review?.package_sha256 ?? "—" },
                    { label: "Assessment SHA-256", val: pkg?.source.assessment_sha256 ?? "—" },
                    { label: "Recommendation SHA-256", val: pkg?.source.recommendation_sha256 ?? activeAssessment?.recommendation_sha256 ?? "—" },
                    { label: "Verification ID", val: pkg?.source.verification_id ?? activeAssessment?.provenance.verification_id ?? "—" },
                    { label: "Capture SHA-256", val: pkg?.source.capture_sha256 ?? "—" },
                    { label: "Policy version", val: pkg?.source.policy_version ?? activeAssessment?.provenance.policy_version ?? "—" },
                  ].map((row) => (
                    <div
                      key={row.label}
                      className="flex flex-wrap items-center justify-between gap-2 py-2.5"
                    >
                      <dt className="text-[#5A6A79]">{row.label}</dt>
                      <dd className="flex min-w-0 items-center gap-2">
                        <code className="break-all font-mono text-[11.5px] text-[#141E26]">
                          {row.val}
                        </code>
                        {row.val !== "—" && (
                          <Button
                            size="sm"
                            variant="ghost"
                            ariaLabel={`Copy ${row.label}`}
                            onClick={() => void copy(row.val, row.label)}
                          >
                            {copiedKey === row.label ? Icons.check : Icons.copy}
                          </Button>
                        )}
                      </dd>
                    </div>
                  ))}
                </dl>

                {displayAttribution.length > 0 && (
                  <div className="space-y-2">
                    <h5 className="text-[13px] font-semibold text-[#141E26]">
                      Historical provider attribution ({displayAttribution.length} recorded ops)
                    </h5>
                    <div className="overflow-x-auto rounded-lg border border-[#E0E6EC]">
                      <table className="w-full min-w-[640px] text-left text-[12px] tabular-nums">
                        <thead className="border-b border-[#EAEEF2] bg-[#F8FAFB] text-[11px] font-medium text-[#5A6A79]">
                          <tr>
                            <th className="py-2 pl-3 pr-2 font-medium">Stage</th>
                            <th className="px-2 py-2 font-medium">Provider / model</th>
                            <th className="px-2 py-2 font-medium">Mode</th>
                            <th className="px-2 py-2 font-medium">Operation</th>
                            <th className="px-2 py-2 font-medium">Status</th>
                            <th className="px-2 py-2 text-right font-medium">Tokens</th>
                            <th className="py-2 pl-2 pr-3 text-right font-medium">Cost</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[#EAEEF2] bg-white">
                          {displayAttribution.map((op, i) => (
                            <tr key={op.request_id ?? i}>
                              <td className="py-2 pl-3 pr-2 font-medium text-[#141E26]">
                                {op.stage ?? "recommendation"}
                              </td>
                              <td className="px-2 py-2 font-mono text-[11.5px] text-[#3F4E5E]">
                                {op.provider_id ?? "unknown"} / {op.model_id ?? "unknown"}
                              </td>
                              <td className="px-2 py-2 text-[#5A6A79]">
                                {op.provider_mode ?? "—"}
                              </td>
                              <td className="px-2 py-2 text-[#3F4E5E]">
                                {op.operation ?? "—"}
                              </td>
                              <td className="px-2 py-2">
                                <StatusMark tone={op.status === "ok" ? "ok" : "error"}>
                                  {op.status ?? "unknown"}
                                </StatusMark>
                              </td>
                              <td className="px-2 py-2 text-right font-mono text-[11.5px]">
                                {op.total_tokens ?? "unknown"}
                              </td>
                              <td className="py-2 pl-2 pr-3 text-right font-mono text-[11.5px]">
                                {formatCost(op)}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}

                {pkg && pkg.limitations.length > 0 && (
                  <div className="space-y-2">
                    <h5 className="text-[13px] font-semibold text-[#141E26]">
                      Recorded limitations
                    </h5>
                    <ul className="list-disc space-y-1 pl-5 text-[12px] text-[#5A6A79]">
                      {pkg.limitations.map((lim, i) => (
                        <li key={i}>{lim}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            </details>
          )}
        </>
      )}

      {inspectRef && (
        <EvidenceInspectorModal
          evidenceRef={inspectRef}
          item={evidenceMap.get(inspectRef)}
          onClose={() => setInspectRef(null)}
        />
      )}
    </div>
  );
}
