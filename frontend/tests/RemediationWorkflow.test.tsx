import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { RemediationWorkflowPanel } from "../src/components/remediation/RemediationWorkflowPanel";

const INV_ID = "8e91a12e-0989-4966-a939-47800d20dad2";
const REC_ID = "93bbdba3-8778-437e-aba4-07f0634d6892";
const ASSESS_ID = "6e7f862e-36ae-4399-927d-772d9ff324b1";
const PKG_ID = "3d35bc62-ac12-432e-b410-ab2f785dc04b";
const PKG_SHA = "b".repeat(64);
const EV_CHANGE = "native:change:3f95e7ff80624fac1bbf239f5fa31e1e682f9800c32c219716aff437a077eac3";

function makeFixtureExport(overrides?: {
  scope?: "native" | "imported";
  decisions?: unknown[];
  effective_review_status?: string;
  is_current?: boolean;
}) {
  const scope = overrides?.scope ?? "native";
  const decisions = overrides?.decisions ?? [
    {
      schema_version: "approval-decision-1",
      decision_id: "d1000000-0000-0000-0000-000000000001",
      package_id: PKG_ID,
      package_sha256: PKG_SHA,
      sequence: 1,
      previous_decision_id: null,
      previous_decision_sha256: null,
      idempotency_key: "k1000000-0000-0000-0000-000000000001",
      submitted_sha256: "c".repeat(64),
      actor: {
        kind: scope === "native" ? "shared_operator" : "judge_session",
        subject: scope === "native" ? "operator" : "session-1",
        authentication: scope === "native" ? "operator_token" : "judge_session_cookie",
        qualification: "authenticated_test",
        individually_authenticated_engineer: false,
      },
      decided_at: "2026-12-25T13:13:08Z",
      decision: "approve",
      rationale: "SIMULATED conditional endorsement fixture.",
      reconsideration_reason: null,
      acknowledged_condition_ids: [
        "boundary:not_applied",
        "prerequisite:business_policy",
        "rollback:recoverability",
        "readiness:conditional",
      ],
      acknowledged_conditions: [
        {
          condition_id: "boundary:not_applied",
          description: "Every package and decision stays not_applied.",
          evidence_refs: [],
          acknowledgment_meaning: "understood_not_resolved",
        },
      ],
      engineering_readiness: "conditional",
      endorsement: "conditional",
      follow_up: null,
      status: "not_applied",
    },
  ];
  return {
    schema_version: "approval-export-1",
    package_sha256: PKG_SHA,
    package: {
      schema_version: "approval-package-1",
      package_id: PKG_ID,
      revision: 1,
      supersedes_package_id: null,
      created_at: "2026-12-25T13:10:00Z",
      status: "not_applied",
      source: {
        origin: scope,
        investigation_id: INV_ID,
        verification_id: "d9ec3da9-3c30-415b-8fd9-82d35872a738",
        verification_sha256: "1".repeat(64),
        source_sha256: "2".repeat(64),
        source_version: "v2",
        context_sha256: "3".repeat(64),
        source_policy: {},
        policy_version: "engineering-approval-package-1",
        recommendation_id: REC_ID,
        recommendation_sha256: "4".repeat(64),
        assessment_id: ASSESS_ID,
        assessment_sha256: "5".repeat(64),
        assessment_policy_version: "engineering-assessment-1",
        capture_sha256: "6".repeat(64),
        attribution_sha256: "7".repeat(64),
      },
      incident: {
        incident_id: "d6a66c54-b5c5-462d-836a-c1af291f8c22",
        signal_id: "df6e29a5-d679-4282-b2d5-9d2164bcb856",
        title: "tracking_mart completeness_ratio degradation",
        signal: {
          component_id: "tracking_mart",
          metric_name: "completeness_ratio",
          observed: 0.666666666666667,
          baseline: 1,
          window_start: "2026-12-20T02:41:00+00:00",
          window_end: "2026-12-20T02:41:30+00:00",
        },
        components: ["normalize_transform", "tracking_mart"],
        original_investigation_state: "inconclusive",
        selected_outcome: "diagnosed",
      },
      rca: {
        authority: "selected_host_verification",
        root_cause: {
          component_id: "normalize_transform",
          mechanism_code: "filter_regression",
          statement: "Filter clause excluded delivered records.",
        },
        confidence: {
          score: 100,
          band: "high",
          kind: "heuristic_evidence_strength",
          explanation: "Uncalibrated heuristic evidence score.",
        },
        causal_chain: [],
        competing_hypotheses: [],
        competing_hypotheses_authority: "historical_or_model_proposed",
        evidence_refs: [EV_CHANGE],
        limitations: [],
      },
      engineering_readiness: "conditional",
      decision_summary: "Unresolved policy, source, current-state and recovery prerequisites remain.",
      reasoning_summary: [],
      intervention: {
        authority: "model_proposed",
        proposal: {
          disposition: "recommend",
          category: "sql",
          target_ids: ["t1"],
          evidence_refs: [EV_CHANGE],
          causal_explanation: "Filter dropped delivered rows.",
          intervention: "Review filter clause in normalize_transform.",
          rationale: "Only observed change between 90 and 60 row runs.",
          expected_effects: ["Completeness returns to 1.0 if eligible."],
          assumptions: ["Delivered records belong downstream."],
          alternatives: [],
          missing_information: ["Business policy for delivered records."],
          risks: ["Potential duplicates on replay."],
          validation: [],
          rollback: [],
          patch: null,
        },
        targets: [
          {
            id: "t1",
            kind: "component",
            identity: "normalize_transform",
            source_version: "v2",
            evidence_refs: [EV_CHANGE],
            captured_content: "WHERE status <> 'delivered'",
          },
        ],
      },
      impact: {
        operational_context: {},
        populations: [
          {
            population_id: "pop-11111111",
            component: "normalize_transform",
            window_start: "2026-12-20T02:41:00+00:00",
            window_end: "2026-12-20T02:41:30+00:00",
            operand_authority: "observed",
            calculation_authority: "host_calculation",
            input_basis: "accepted",
            input_count: 90,
            output_count: 60,
            output_basis: "distinct_emitted",
            shortfall: 30,
            excess: 0,
            output_input_ratio: 0.6666666666666666,
            filtered_or_unemitted: 30,
            classification: "shortfall",
            evidence_refs: [EV_CHANGE],
          },
          {
            population_id: "pop-22222222",
            component: null,
            window_start: null,
            window_end: null,
            operand_authority: "observed",
            calculation_authority: "host_calculation",
            input_basis: "accepted",
            input_count: 90,
            output_count: 60,
            output_basis: "distinct_emitted",
            shortfall: 30,
            excess: 0,
            output_input_ratio: 0.6666666666666666,
            filtered_or_unemitted: 30,
            classification: "shortfall",
            evidence_refs: [EV_CHANGE],
          },
          {
            population_id: "pop-33333333",
            component: null,
            window_start: null,
            window_end: null,
            operand_authority: "observed",
            calculation_authority: "host_calculation",
            input_basis: "accepted",
            input_count: 90,
            output_count: 90,
            output_basis: "distinct_emitted",
            shortfall: 0,
            excess: 0,
            output_input_ratio: 1.0,
            filtered_or_unemitted: 0,
            classification: "balanced",
            evidence_refs: [EV_CHANGE],
          },
        ],
        metrics: [],
        metric_deviations: [
          {
            component: "tracking_mart",
            name: "completeness_ratio",
            baseline_population: "pop-33333333",
            current_population: "pop-11111111",
            baseline: 1.0,
            current: 0.6666666666666666,
            delta: -0.33333333333333337,
            percentage_points: -33.333333333333336,
            evidence_refs: [EV_CHANGE],
            authority: "host_calculation",
          },
        ],
        potential_change_reach: [
          {
            authority: "host_calculation",
            target: "normalize_transform",
            downstream: "tracking_mart",
            at: "2026-12-20T02:41:30+00:00",
            path: ["normalize_transform", "tracking_mart"],
            evidence_refs: [EV_CHANGE],
            meaning: "potential_change_reach_only",
          },
        ],
        conditional_predictions: [
          {
            population_id: "pop-11111111",
            quantity: "additional_outputs_if_eligible_gap_closed",
            basis: "captured_filtered_or_unemitted",
            value: 30,
            authority: "conditional_advice",
            assumptions: ["Business policy confirms eligibility."],
            evidence_refs: [EV_CHANGE],
          },
        ],
        findings: [],
        aggregation: "per_population_only_no_sum",
        business_impact: null,
        sla_breach: null,
        recovery_duration: null,
        infrastructure_cost: null,
      },
      risks: [],
      prerequisites: [
        {
          code: "business_policy",
          authority: "missing_evidence",
          description: "Business policy for delivered records is unresolved.",
          evidence_refs: [],
        },
      ],
      validation_plan: [],
      rollback: {
        disposition: "referenced_recoverability_unverified",
        artifacts: [
          {
            component: "normalize_transform",
            identity: "4355f3f7-8f9c-5e87-8113-3b811e9738a7",
            sha256: null,
            evidence_refs: [EV_CHANGE],
            status: "referenced_recoverability_unverified",
          },
        ],
        prerequisites: ["Confirm pre-change artifact contents."],
        procedure: [],
        trigger: "Validation regression.",
        post_rollback_verification: [],
        residual_risks: ["Emitted records remain."],
        model_proposed_procedure: [],
      },
      alternatives: [],
      conditions: [
        {
          condition_id: "boundary:not_applied",
          description: "Every package and decision stays not_applied.",
          evidence_refs: [],
          acknowledgment_meaning: "understood_not_resolved",
        },
        {
          condition_id: "prerequisite:business_policy",
          description: "Resolve business policy.",
          evidence_refs: [],
          acknowledgment_meaning: "understood_not_resolved",
        },
        {
          condition_id: "rollback:recoverability",
          description: "Confirm rollback artifacts.",
          evidence_refs: [EV_CHANGE],
          acknowledgment_meaning: "understood_not_resolved",
        },
        {
          condition_id: "readiness:conditional",
          description: "Conditional readiness persists.",
          evidence_refs: [],
          acknowledgment_meaning: "understood_not_resolved",
        },
      ],
      follow_up_questions: [
        {
          question_id: "unknown:business_policy",
          question: "Should delivered records flow downstream?",
          required_evidence: "Written policy decision.",
          evidence_refs: [],
        },
      ],
      evidence: [
        {
          ref: EV_CHANGE,
          origin: scope,
          evidence_ids: ["ev-1"],
          value: { artifact_kind: "transform", version: "v2" },
        },
      ],
      provider_attribution: [
        {
          stage: "recommendation",
          provider_id: "groq",
          model_id: "openai/gpt-oss-120b",
          provider_mode: "live",
          operation: "generate",
          status: "ok",
          total_tokens: 4838,
          estimated_cost_usd: "0.000000",
          cost_source: "free_tier",
          request_id: "req-1",
        },
      ],
      limitations: ["Advisory only."],
    },
    review: {
      package_id: PKG_ID,
      package_sha256: PKG_SHA,
      current_package_id: PKG_ID,
      revision: 1,
      is_current: overrides?.is_current ?? true,
      stale_reasons: overrides?.is_current === false ? ["newer_assessment"] : [],
      engineering_readiness: "conditional",
      latest_decision: decisions.length > 0 ? decisions[decisions.length - 1] : null,
      effective_review_status:
        overrides?.effective_review_status ??
        (decisions.length > 0 ? "test_decision_only" : "pending"),
      status: "not_applied",
    },
    decisions,
  };
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.localStorage.clear();
  window.sessionStorage.clear();
});

describe("RemediationWorkflowPanel", () => {
  it("renders separate 90→60 populations, conditional readiness, unverified rollback, test-only history, and inspectable evidence", async () => {
    const exp = makeFixtureExport();
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => {
        if (url.endsWith(`/investigations/${INV_ID}/recommendations`)) {
          return Response.json([]);
        }
        if (url.endsWith(`/investigations/${INV_ID}/approval-packages`)) {
          return Response.json([
            {
              package_id: PKG_ID,
              package_sha256: PKG_SHA,
              revision: 1,
              assessment_id: ASSESS_ID,
              recommendation_id: REC_ID,
              supersedes_package_id: null,
            },
          ]);
        }
        if (url.endsWith(`/approval-packages/${PKG_ID}/export.json`)) {
          return Response.json(exp);
        }
        return Response.json([]);
      }),
    );

    render(
      <RemediationWorkflowPanel
        scope="native"
        investigationId={INV_ID}
        providerMode="mock"
        operatorAuthConfigured={true}
      />,
    );

    expect(await screen.findByText(/Observed populations \(3 separate · 2 with shortfall\)/i)).toBeInTheDocument();
    expect(screen.getAllByText("66.67%").length).toBeGreaterThanOrEqual(2);
    expect(screen.getAllByText("100.00%").length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText("−33.33 pp")).toBeInTheDocument();
    expect(screen.getByText(/Referenced — recoverability unverified/i)).toBeInTheDocument();
    expect(screen.getAllByText(/Test-only decision history/i).length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText(/Authenticated test · Simulated/i)).toBeInTheDocument();
    expect(screen.getByText(/Per-population only — never summed/i)).toBeInTheDocument();
    expect(screen.getAllByText(/not_applied/i).length).toBeGreaterThanOrEqual(1);

    // Click compact evidence ref chip to open inspector dialog.
    const chip = screen.getAllByRole("button", { name: /change · 3f95e7/i })[0]!;
    fireEvent.click(chip);
    const dialog = await screen.findByRole("dialog", { name: /Evidence reference details/i });
    expect(within(dialog).getByText(EV_CHANGE)).toBeInTheDocument();
    fireEvent.click(within(dialog).getByRole("button", { name: "Close" }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("handles judge-session request_investigation and 409 conflict without storing credentials", async () => {
    const exp = makeFixtureExport({ scope: "imported", decisions: [] });
    let failConflict = true;
    const postBodies: unknown[] = [];

    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string, init?: RequestInit) => {
        if (url.endsWith(`/judge/investigations/${INV_ID}/recommendations`)) {
          return Response.json([]);
        }
        if (url.endsWith(`/judge/investigations/${INV_ID}/approval-packages`)) {
          return Response.json([
            {
              package_id: PKG_ID,
              package_sha256: PKG_SHA,
              revision: 1,
              assessment_id: ASSESS_ID,
              recommendation_id: REC_ID,
              supersedes_package_id: null,
            },
          ]);
        }
        if (url.endsWith(`/approval-packages/${PKG_ID}/export.json`)) {
          return Response.json(exp);
        }
        if (init?.method === "POST" && url.endsWith(`/approval-packages/${PKG_ID}/decisions`)) {
          postBodies.push(JSON.parse(String(init.body)));
          if (failConflict) {
            failConflict = false;
            return Response.json(
              {
                error: {
                  code: "conflict",
                  message: "Another decision was already recorded against the previous head.",
                },
              },
              { status: 409 },
            );
          }
          return Response.json({
            ...(makeFixtureExport({ scope: "imported" }).decisions[0] as Record<string, unknown>),
            decision: "request_investigation",
            endorsement: "not_endorsed",
          });
        }
        return Response.json([]);
      }),
    );

    render(
      <RemediationWorkflowPanel
        scope="imported"
        investigationId={INV_ID}
        providerMode="mock"
      />,
    );

    // Wait for form, confirm NO operator token field in imported judge session mode.
    await screen.findByText(/Judge session identity/i);
    expect(screen.queryByLabelText(/Operator token/i)).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("radio", { name: /Request further investigation/i }));
    fireEvent.click(await screen.findByRole("checkbox", { name: /Should delivered records flow downstream/i }));
    fireEvent.change(screen.getByPlaceholderText(/Record the specific evidence/i), {
      target: { value: "Need explicit business policy before changing filter." },
    });
    fireEvent.click(screen.getByRole("button", { name: /Record investigation request/i }));

    expect(await screen.findByText(/Another decision was already recorded/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Reload latest package & history/i })).toBeInTheDocument();

    // Retry submits cleanly without mutating localStorage/sessionStorage.
    fireEvent.click(screen.getByRole("button", { name: /Record investigation request/i }));
    await waitFor(() => {
      expect(screen.getByText(/Decision #1 .* recorded with status not_applied/i)).toBeInTheDocument();
    });
    expect(postBodies).toHaveLength(2);
    expect(window.localStorage.length).toBe(0);
    expect(window.sessionStorage.length).toBe(0);
  });

  it("shows honest unavailable state when live AI is disabled and no recommendation exists", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => Response.json([])),
    );

    render(
      <RemediationWorkflowPanel
        scope="native"
        investigationId={INV_ID}
        investigationOutcome="diagnosed"
        providerMode="mock"
      />,
    );

    expect(
      await screen.findByText(/External AI recommendation generation is currently unavailable/i),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /Request recommendation/i }),
    ).toBeDisabled();
    expect(screen.getByText(/No simulated result has been substituted/i)).toBeInTheDocument();
  });
});
