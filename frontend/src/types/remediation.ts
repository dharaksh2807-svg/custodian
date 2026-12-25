/**
 * Strict TypeScript mirrors of Level 2 backend contracts:
 * remediation-recommendation-1, remediation-assessment-1,
 * approval-package-1, approval-decision-1, approval-export-1.
 */

export type RemediationScope = "native" | "imported";

export type RecommendationDisposition =
  | "recommend"
  | "advisory"
  | "needs_investigation"
  | "no_change"
  | "abstain";

export type EpistemicAuthority =
  | "observed"
  | "host_calculation"
  | "evidence_supported"
  | "model_proposed"
  | "unverified_assumption"
  | "missing_evidence"
  | "conditional_advice";

export type EngineeringReadiness =
  | "supported_for_human_review"
  | "conditional"
  | "further_investigation"
  | "unsupported_or_unsafe"
  | "no_remediation_required";

export interface RemediationEvidenceItem {
  ref: string;
  origin: RemediationScope;
  evidence_ids: string[];
  value: Record<string, unknown>;
}

export interface RemediationTarget {
  id: string;
  kind: "component" | "artifact" | "snapshot";
  identity: string;
  source_version: string;
  evidence_refs: string[];
  captured_content: string | null;
}

export interface ProposedPatch {
  target_id: string;
  before: string;
  after: string;
}

export interface RecommendationDraft {
  disposition: RecommendationDisposition;
  category: string;
  target_ids: string[];
  evidence_refs: string[];
  causal_explanation: string;
  intervention: string;
  rationale: string;
  expected_effects: string[];
  assumptions: string[];
  alternatives: string[];
  missing_information: string[];
  risks: string[];
  validation: string[];
  rollback: string[];
  patch: ProposedPatch | null;
}

export interface ProviderAttributionEntry {
  stage?: string | null;
  attribution?: string | null;
  request_id?: string | null;
  provider_id?: string | null;
  model_id?: string | null;
  provider_mode?: string | null;
  purpose?: string | null;
  operation?: string | null;
  status?: string | null;
  error_code?: string | null;
  input_tokens?: number | null;
  output_tokens?: number | null;
  thinking_tokens?: number | null;
  total_tokens?: number | null;
  input_reserved?: number | null;
  output_reserved?: number | null;
  usage_kind?: string | null;
  estimated_cost_usd?: string | number | null;
  cost_source?: string | null;
}

export interface RecommendationRecord {
  schema_version: "remediation-recommendation-1";
  recommendation_id: string;
  attempt_id: string;
  investigation_id: string;
  created_at: string;
  status: "not_applied";
  provenance: Record<string, unknown>;
  verified_observations: RemediationEvidenceItem[];
  targets: RemediationTarget[];
  model_proposal: RecommendationDraft | null;
  disposition: RecommendationDisposition;
  reason: string;
  impact: Record<string, unknown>;
  usage: ProviderAttributionEntry[];
  host_validation: "grounding_checked" | "not_generated" | "rejected";
  limitations: string[];
}

export interface AssessmentFinding {
  code: string;
  authority: EpistemicAuthority;
  description: string;
  evidence_refs: string[];
}

export interface AssessmentProvenance {
  origin: RemediationScope;
  investigation_id: string;
  verification_id: string;
  verification_sha256: string;
  source_sha256: string;
  source_version: string;
  context_sha256: string;
  source_policy: Record<string, unknown>;
  policy_version: string;
}

export interface AssessedPopulation {
  population_id: string;
  component: string | null;
  window_start: string | null;
  window_end: string | null;
  operand_authority: "observed";
  calculation_authority: "host_calculation";
  input_basis: "accepted" | "input";
  input_count: number;
  output_count: number;
  output_basis: "distinct_emitted" | "output";
  shortfall: number;
  excess: number;
  output_input_ratio: number | null;
  filtered_or_unemitted: number | null;
  classification: "shortfall" | "balanced" | "excess";
  evidence_refs: string[];
}

export interface AssessedMetricObservation {
  authority: "observed";
  component: string;
  name: string;
  population_id: string | null;
  window_start: string | null;
  window_end: string | null;
  value: number;
  unit: string | null;
  evidence_refs: string[];
}

export interface AssessedMetricDeviation {
  component: string;
  name: string;
  baseline_population: string;
  current_population: string;
  baseline: number;
  current: number;
  delta: number;
  percentage_points: number | null;
  evidence_refs: string[];
  authority: "host_calculation";
}

export interface ChangeReach {
  authority: "host_calculation";
  target: string;
  downstream: string;
  at: string;
  path: string[];
  evidence_refs: string[];
  meaning: "potential_change_reach_only";
}

export interface ConditionalPrediction {
  population_id: string;
  quantity: "additional_outputs_if_eligible_gap_closed";
  basis: "captured_filtered_or_unemitted" | "input_output_gap";
  value: number;
  authority: "conditional_advice";
  assumptions: string[];
  evidence_refs: string[];
}

export interface AssessedImpact {
  operational_context: Record<string, unknown>;
  populations: AssessedPopulation[];
  metrics: AssessedMetricObservation[];
  metric_deviations: AssessedMetricDeviation[];
  potential_change_reach: ChangeReach[];
  conditional_predictions: ConditionalPrediction[];
  findings: AssessmentFinding[];
  aggregation: "per_population_only_no_sum";
  business_impact: null;
  sla_breach: null;
  recovery_duration: null;
  infrastructure_cost: null;
}

export interface RiskFinding {
  dimension: string;
  description: string;
  consequence: string;
  component: string | null;
  authority: "evidence_supported" | "conditional_advice";
  evidence_refs: string[];
  uncertainty: string;
  prerequisite: string;
  verification_status: "requires_verification";
  severity: "unknown";
  likelihood: "unknown";
}

export interface ValidationStep {
  step_id: string;
  phase: "pre_change" | "post_change" | "regression";
  observable: string;
  component: string | null;
  population: string;
  baseline: unknown;
  current: unknown;
  acceptance_condition: string;
  threshold_basis:
    | "captured_requirement"
    | "observed_comparison"
    | "engineering_suggestion";
  evidence_refs: string[];
  failure_condition: string;
  executability:
    | "retained_evidence_review"
    | "requires_new_observation"
    | "requires_information";
  prerequisites: string[];
  result: "not_executed";
}

export interface RollbackArtifact {
  component: string;
  identity: string;
  sha256: string | null;
  evidence_refs: string[];
  status: "captured_identified" | "referenced_recoverability_unverified";
}

export interface RollbackAssessment {
  disposition:
    | "captured_identified"
    | "referenced_recoverability_unverified"
    | "conceptual_requires_information"
    | "unavailable_or_potentially_irreversible"
    | "not_applicable";
  artifacts: RollbackArtifact[];
  prerequisites: string[];
  procedure: string[];
  trigger: string;
  post_rollback_verification: string[];
  residual_risks: string[];
  model_proposed_procedure: string[];
}

export interface AlternativeAssessment {
  proposal: string;
  authority: "model_proposed" | "conditional_advice";
  disposition: "requires_verification" | "conditional_option";
  potential_benefit: string;
  tradeoffs: string[];
  prerequisites: string[];
  evidence_refs: string[];
}

export interface AssessmentRecord {
  schema_version: "remediation-assessment-1";
  assessment_id: string;
  recommendation_id: string;
  recommendation_sha256: string;
  created_at: string;
  status: "not_applied";
  provenance: AssessmentProvenance;
  evidence: RemediationEvidenceItem[];
  impact: AssessedImpact;
  findings: AssessmentFinding[];
  risks: RiskFinding[];
  preconditions_and_unknowns: AssessmentFinding[];
  validation_plan: ValidationStep[];
  rollback: RollbackAssessment;
  alternatives: AlternativeAssessment[];
  disposition: EngineeringReadiness;
  disposition_reason: string;
  limitations: string[];
}

export interface ReviewActor {
  kind: "shared_operator" | "judge_session";
  subject: string;
  authentication: "operator_token" | "judge_session_cookie";
  qualification: "runtime" | "authenticated_test";
  individually_authenticated_engineer: false;
}

export interface PackageSource extends AssessmentProvenance {
  recommendation_id: string;
  recommendation_sha256: string;
  assessment_id: string;
  assessment_sha256: string;
  assessment_policy_version: string;
  capture_sha256: string;
  attribution_sha256: string;
}

export interface ReviewCondition {
  condition_id: string;
  description: string;
  evidence_refs: string[];
  acknowledgment_meaning: "understood_not_resolved";
}

export interface FollowUpQuestion {
  question_id: string;
  question: string;
  required_evidence: string;
  evidence_refs: string[];
}

export interface PackageIncidentContext {
  incident_id: string | null;
  signal_id: string | null;
  title: string;
  signal: Record<string, unknown>;
  components: string[];
  original_investigation_state: string;
  selected_outcome: "diagnosed" | "dismissed" | "inconclusive";
}

export interface PackageRCASummary {
  authority: "selected_host_verification";
  root_cause: Record<string, unknown> | null;
  confidence: Record<string, unknown>;
  causal_chain: Record<string, unknown>[];
  competing_hypotheses: Record<string, unknown>[];
  competing_hypotheses_authority: "historical_or_model_proposed";
  evidence_refs: string[];
  limitations: string[];
}

export interface InterventionForReview {
  authority: "model_proposed";
  proposal: RecommendationDraft;
  targets: RemediationTarget[];
}

export interface ApprovalPackageRecord {
  schema_version: "approval-package-1";
  package_id: string;
  revision: number;
  supersedes_package_id: string | null;
  created_at: string;
  status: "not_applied";
  source: PackageSource;
  incident: PackageIncidentContext;
  rca: PackageRCASummary;
  engineering_readiness: EngineeringReadiness;
  decision_summary: string;
  reasoning_summary: AssessmentFinding[];
  intervention: InterventionForReview | null;
  impact: AssessedImpact;
  risks: RiskFinding[];
  prerequisites: AssessmentFinding[];
  validation_plan: ValidationStep[];
  rollback: RollbackAssessment;
  alternatives: AlternativeAssessment[];
  conditions: ReviewCondition[];
  follow_up_questions: FollowUpQuestion[];
  evidence: RemediationEvidenceItem[];
  provider_attribution: ProviderAttributionEntry[];
  limitations: string[];
}

export interface PackageVersionSummary {
  package_id: string;
  package_sha256: string;
  revision: number;
  assessment_id: string;
  recommendation_id: string;
  supersedes_package_id: string | null;
}

export type DecisionAction = "approve" | "reject" | "request_investigation";

export interface FollowUpHandoff {
  package_id: string;
  recommendation_id: string;
  assessment_id: string;
  investigation_id: string;
  verification_id: string;
  questions: FollowUpQuestion[];
  requested_by: ReviewActor;
  rationale: string;
  dispatch: "manual_handoff_only";
  provider_operations: 0;
}

export interface HumanDecisionRecord {
  schema_version: "approval-decision-1";
  decision_id: string;
  package_id: string;
  package_sha256: string;
  sequence: number;
  previous_decision_id: string | null;
  previous_decision_sha256: string | null;
  idempotency_key: string;
  submitted_sha256: string;
  actor: ReviewActor;
  decided_at: string;
  decision: DecisionAction;
  rationale: string;
  reconsideration_reason: string | null;
  acknowledged_condition_ids: string[];
  acknowledged_conditions: ReviewCondition[];
  engineering_readiness: EngineeringReadiness;
  endorsement: "conditional" | "for_human_review" | "not_endorsed";
  follow_up: FollowUpHandoff | null;
  status: "not_applied";
}

export type EffectiveReviewStatus =
  | "pending"
  | "endorsed_conditional"
  | "endorsed_for_review"
  | "rejected"
  | "further_investigation_requested"
  | "superseded"
  | "stale"
  | "test_decision_only";

export interface ReviewStateRecord {
  package_id: string;
  package_sha256: string;
  current_package_id: string;
  revision: number;
  is_current: boolean;
  stale_reasons: string[];
  engineering_readiness: EngineeringReadiness;
  latest_decision: HumanDecisionRecord | null;
  effective_review_status: EffectiveReviewStatus;
  status: "not_applied";
}

export interface ApprovalExportRecord {
  schema_version: "approval-export-1";
  package_sha256: string;
  package: ApprovalPackageRecord;
  review: ReviewStateRecord;
  decisions: HumanDecisionRecord[];
}

export interface CreatePackagePayload {
  recommendation_id: string;
  assessment_id: string;
  expected_previous_package_id: string | null;
}

export interface SubmitDecisionPayload {
  idempotency_key: string;
  package_sha256: string;
  decision: DecisionAction;
  rationale: string;
  acknowledged_condition_ids: string[];
  question_ids: string[];
  additional_questions: string[];
  previous_decision_id: string | null;
  reconsideration_reason: string | null;
}
