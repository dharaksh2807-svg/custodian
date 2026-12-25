import { expect, test } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

test.beforeEach(async ({ context, baseURL }) => {
  const origin = new URL(baseURL!).origin;
  await context.route("**/*", (route) =>
    new URL(route.request().url()).origin === origin
      ? route.continue()
      : route.abort("blockedbyclient"),
  );
});

test("genuine retained Level 2 workflow renders completely and exports cleanly", async ({
  page,
}) => {
  const jobId = process.env.E2E_LEVEL2_JOB_ID;
  test.skip(
    !jobId,
    "Set E2E_LEVEL2_JOB_ID to verify a retained Level 2 package read-only without mutations.",
  );

  const shotDir = process.env.E2E_SCREENSHOT_DIR;
  if (shotDir) fs.mkdirSync(shotDir, { recursive: true });

  const errors: string[] = [];
  page.on("pageerror", (err) => errors.push(`pageerror: ${err.message}`));
  page.on("console", (msg) => {
    if (msg.type() === "error") errors.push(`console.error: ${msg.text()}`);
  });

  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/");

  // Overview entry point discovers the Level 2 workflow cleanly.
  await expect(
    page.getByText(/Level 2 end-to-end engineering review workflow/i),
  ).toBeVisible({ timeout: 10_000 });
  await expect(page.getByRole("button", { name: /Open approval package/i })).toBeVisible({
    timeout: 10_000,
  });
  await expect(page.getByText(/Pipeline data flow/i)).toBeVisible({ timeout: 10_000 });
  await expect(page.getByText(/source_api/i).first()).toBeVisible({ timeout: 10_000 });
  if (shotDir) {
    await page.screenshot({ path: path.join(shotDir, "01-overview-desktop.png"), fullPage: false });
  }

  // Open retained genuine case straight to Remediation & Approval.
  await page.goto(`/?investigation=${jobId}&tab=remediation`);
  await expect(
    page.getByText(/Level 2 remediation & human approval workflow/i),
  ).toBeVisible({ timeout: 10_000 });
  await expect(
    page.getByText(/Observed populations \(3 separate · 2 with shortfall\)/i),
  ).toBeVisible({ timeout: 10_000 });

  // Core genuine-case assertions (derived from actual persisted package).
  await expect(page.getByText("tracking_mart completeness_ratio degradation").nth(1)).toBeVisible();
  await expect(page.getByText(/Original:.*Inconclusive/i)).toBeVisible();
  await expect(page.getByText(/Selected:.*Diagnosed/i)).toBeVisible();
  await expect(page.getByText(/100\/100 · uncalibrated heuristic/i)).toBeVisible();
  expect((await page.getByText("66.67%").count()) >= 2).toBeTruthy();
  expect((await page.getByText("100.00%").count()) >= 1).toBeTruthy();
  await expect(page.getByText("−33.33 pp").first()).toBeVisible();
  await expect(page.getByText(/Referenced — recoverability unverified/i)).toBeVisible();
  await expect(page.getByText(/Test-only decision history/i).first()).toBeVisible();
  await expect(page.getByText(/Authenticated test · Simulated/i).first()).toBeVisible();
  await expect(page.getByText(/Per-population only — never summed/i)).toBeVisible();
  expect((await page.getByText("not_applied").count()) >= 3).toBeTruthy();

  if (shotDir) {
    await page.screenshot({ path: path.join(shotDir, "02-l2-workflow-top.png"), fullPage: false });
    await page.locator("#l2-assessment").scrollIntoViewIfNeeded();
    await page.screenshot({ path: path.join(shotDir, "03-l2-assessment.png"), fullPage: false });
    await page.locator("#l2-validation").scrollIntoViewIfNeeded();
    await page.screenshot({ path: path.join(shotDir, "04-l2-validation-rollback.png"), fullPage: false });
    await page.locator("#l2-approval").scrollIntoViewIfNeeded();
    await page.screenshot({ path: path.join(shotDir, "05-l2-approval-history.png"), fullPage: false });
  }

  // Evidence reference inspector opens cleanly on click.
  await page.getByRole("button", { name: /change · 3f95e7/i }).first().click();
  const dialog = page.getByRole("dialog", { name: /Evidence reference details/i });
  await expect(dialog).toBeVisible();
  await expect(dialog.getByText(/native:change:3f95e7/i)).toBeVisible();
  await dialog.getByRole("button", { name: "Close" }).click();
  await expect(dialog).toBeHidden();

  // Verify JSON & Markdown exports download via the real backend.
  const [jsonDl] = await Promise.all([
    page.waitForEvent("download"),
    page.getByRole("button", { name: "JSON export" }).click(),
  ]);
  const jsonPath = await jsonDl.path();
  const jsonText = fs.readFileSync(jsonPath!, "utf-8");
  expect(jsonText).toContain("3d35bc62-ac12-432e-b410-ab2f785dc04b");
  expect(jsonText).toContain('"not_applied"');

  const [mdDl] = await Promise.all([
    page.waitForEvent("download"),
    page.getByRole("button", { name: "Markdown export" }).click(),
  ]);
  const mdPath = await mdDl.path();
  const mdText = fs.readFileSync(mdPath!, "utf-8");
  expect(mdText).toContain("CUSTODIAN engineering approval package");
  expect(mdText).toContain("66.67%");
  expect(mdText).toContain("not_applied");

  // Full technical provenance drawer exposes exact IDs & provider attribution.
  const techSummary = page.getByText(/Full technical provenance, digests & provider attribution/i);
  await techSummary.scrollIntoViewIfNeeded();
  await techSummary.click();
  await expect(page.getByText("93bbdba3-8778-437e-aba4-07f0634d6892")).toBeVisible();
  await expect(page.getByText("6e7f862e-36ae-4399-927d-772d9ff324b1")).toBeVisible();
  await expect(page.getByText(/openai\/gpt-oss-120b/i).first()).toBeVisible();
  await expect(page.getByText(/unknown \/ gemini-helium/i).first()).toBeVisible();

  // Scroll to Human Review form for screenshot & verify honest auth state.
  await page.getByRole("heading", { name: /Record human review decision/i }).scrollIntoViewIfNeeded();
  if (shotDir) {
    await page.screenshot({ path: path.join(shotDir, "06-l2-human-review-form.png"), fullPage: false });
  }

  // Navigate to Import Incident & Demo Lab to inspect judge experience.
  await page.goto("/?view=import");
  await expect(page.getByRole("heading", { name: "Investigate an incident" })).toBeVisible();
  await expect(page.getByRole("button", { name: /Open retained Level 2 case/i })).toBeVisible();
  await expect(
    page.getByText(/Live provider execution is currently unavailable/i),
  ).toBeVisible({ timeout: 10_000 });
  if (shotDir) {
    await page.screenshot({ path: path.join(shotDir, "07-judge-import-desktop.png"), fullPage: false });
  }

  await page.goto("/?view=demo");
  await expect(page.getByText(/Recommendation, assessment & approval package/i)).toBeVisible();

  // Mobile overflow checks across key screens.
  await page.setViewportSize({ width: 390, height: 844 });
  for (const url of [
    "/",
    `/?investigation=${jobId}&tab=remediation`,
    "/?view=import",
  ]) {
    await page.goto(url);
    await page.waitForTimeout(800);
    const fits = await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth + 1,
    );
    expect(fits, `Horizontal overflow on mobile for ${url}`).toBeTruthy();
  }
  if (shotDir) {
    await page.goto(`/?investigation=${jobId}&tab=remediation`);
    await expect(
      page.getByText(/Observed populations \(3 separate/i),
    ).toBeVisible({ timeout: 10_000 });
    await page.locator("#l2-assessment").scrollIntoViewIfNeeded();
    await page.screenshot({ path: path.join(shotDir, "08-l2-mobile.png"), fullPage: false });
  }

  // No credentials stored in Web Storage.
  const storageCounts = await page.evaluate(() => ({
    local: window.localStorage.length,
    session: window.sessionStorage.length,
  }));
  expect(storageCounts).toEqual({ local: 0, session: 0 });
  expect(errors).toEqual([]);
});

test("interactive review workflow handles grouped acknowledgments, conflict reload, and judge isolation", async ({
  page,
}) => {
  const jobId = "11111111-1111-1111-1111-111111111111";
  const recId = "22222222-2222-2222-2222-222222222222";
  const assessId = "33333333-3333-3333-3333-333333333333";
  const pkgId = "44444444-4444-4444-4444-444444444444";
  const sha = "a".repeat(64);
  const posted: Record<string, unknown>[] = [];
  let decisions: Record<string, unknown>[] = [];
  let forceConflictOnce = true;

  const pkg = {
    schema_version: "approval-package-1",
    package_id: pkgId,
    revision: 1,
    supersedes_package_id: null,
    created_at: "2026-12-25T14:00:00Z",
    status: "not_applied",
    source: {
      origin: "native",
      investigation_id: jobId,
      verification_id: "55555555-5555-5555-5555-555555555555",
      verification_sha256: "1".repeat(64),
      source_sha256: "2".repeat(64),
      source_version: "v2",
      context_sha256: "3".repeat(64),
      source_policy: {},
      policy_version: "engineering-approval-package-1",
      recommendation_id: recId,
      recommendation_sha256: "4".repeat(64),
      assessment_id: assessId,
      assessment_sha256: "5".repeat(64),
      assessment_policy_version: "engineering-assessment-1",
      capture_sha256: "6".repeat(64),
      attribution_sha256: "7".repeat(64),
    },
    incident: {
      incident_id: "66666666-6666-6666-6666-666666666666",
      signal_id: "77777777-7777-7777-7777-777777777777",
      title: "Fixture completeness drop",
      signal: { component_id: "tracking_mart", metric_name: "completeness_ratio", observed: 0.6667, baseline: 1 },
      components: ["normalize_transform", "tracking_mart"],
      original_investigation_state: "diagnosed",
      selected_outcome: "diagnosed",
    },
    rca: {
      authority: "selected_host_verification",
      root_cause: { component_id: "normalize_transform", statement: "Deterministic fixture filter drop." },
      confidence: { score: 95, band: "high", explanation: "Heuristic score." },
      causal_chain: [],
      competing_hypotheses: [],
      competing_hypotheses_authority: "historical_or_model_proposed",
      evidence_refs: [],
      limitations: [],
    },
    engineering_readiness: "conditional",
    decision_summary: "Deterministic fixture conditional readiness.",
    reasoning_summary: [],
    intervention: {
      authority: "model_proposed",
      proposal: {
        disposition: "recommend",
        category: "sql",
        target_ids: [],
        evidence_refs: [],
        causal_explanation: "Fixture explanation.",
        intervention: "Fixture intervention advice.",
        rationale: "Fixture rationale.",
        expected_effects: ["Conditional restoration."],
        assumptions: ["Policy permits change."],
        alternatives: [],
        missing_information: ["Written policy."],
        risks: ["Duplicates."],
        validation: [],
        rollback: [],
        patch: null,
      },
      targets: [],
    },
    impact: {
      operational_context: {},
      populations: [
        {
          population_id: "pop-1",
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
          output_input_ratio: 2 / 3,
          filtered_or_unemitted: 30,
          classification: "shortfall",
          evidence_refs: [],
        },
      ],
      metrics: [],
      metric_deviations: [],
      potential_change_reach: [],
      conditional_predictions: [],
      findings: [],
      aggregation: "per_population_only_no_sum",
      business_impact: null,
      sla_breach: null,
      recovery_duration: null,
      infrastructure_cost: null,
    },
    risks: [],
    prerequisites: [],
    validation_plan: [],
    rollback: {
      disposition: "referenced_recoverability_unverified",
      artifacts: [],
      prerequisites: ["Confirm artifact."],
      procedure: [],
      trigger: "Regression.",
      post_rollback_verification: [],
      residual_risks: ["Emitted rows remain."],
      model_proposed_procedure: [],
    },
    alternatives: [],
    conditions: [
      { condition_id: "boundary:not_applied", description: "Stays not_applied.", evidence_refs: [], acknowledgment_meaning: "understood_not_resolved" },
      { condition_id: "prerequisite:policy", description: "Confirm policy.", evidence_refs: [], acknowledgment_meaning: "understood_not_resolved" },
    ],
    follow_up_questions: [
      { question_id: "unknown:policy", question: "Confirm delivered policy?", required_evidence: "Policy doc.", evidence_refs: [] },
    ],
    evidence: [],
    provider_attribution: [],
    limitations: [],
  };

  await page.route("**/api/v1/**", async (route) => {
    const req = route.request();
    const url = new URL(req.url()).pathname;
    if (url.endsWith("/health")) {
      return route.fulfill({ json: { status: "ok", version: "0.1.0", commit: null, phase: "phase-01" } });
    }
    if (url.endsWith("/ready")) {
      return route.fulfill({
        json: {
          status: "ready",
          checks: { metadata_db: "ok", source_db: "ok", source_freshness: "ok", provider_config: "ok", simulator: "ok" },
          provider_mode: "mock",
          provider_model: "gemini-helium",
          daily_request_cap: 12,
          implemented_features: [],
          pending_features: [],
          as_of: "2026-12-25T14:00:00Z",
        },
      });
    }
    if (url.endsWith("/data-sources")) {
      return route.fulfill({ json: { runtime_policy: { operator_decision_auth_configured: true } } });
    }
    if (url.endsWith("/platform")) {
      return route.fulfill({ json: { synthetic: true, status: "healthy", metrics: [] } });
    }
    if (url.endsWith("/platform/history")) {
      return route.fulfill({ json: { synthetic: true, run_id: null, windows: [], as_of: "2026-12-25T14:00:00Z" } });
    }
    if (url.endsWith("/incidents")) {
      return route.fulfill({
        json: {
          items: [
            {
              incident_id: "inc-1",
              title: "Fixture completeness drop",
              severity: "medium",
              state: "diagnosed",
              component_id: "tracking_mart",
              metric_name: "completeness_ratio",
              observed: 0.6667,
              baseline: 1,
              investigation_id: jobId,
              investigation_state: "diagnosed",
              latest_verification_outcome: "diagnosed",
              latest_confidence_score: 95,
              opened_at: "2026-12-25T14:00:00Z",
            },
          ],
          total_matching: 1,
        },
      });
    }
    if (url.endsWith(`/investigations/${jobId}/export`)) {
      return route.fulfill({
        json: {
          investigation: { investigation_id: jobId, state: "diagnosed", termination_code: null },
          verification: [
            {
              verification_id: "55555555-5555-5555-5555-555555555555",
              result: {
                retrospective: false,
                report: {
                  outcome: "diagnosed",
                  severity: "medium",
                  root_cause: { component_id: "normalize_transform", statement: "Fixture." },
                  confidence: { score: 95, explanation: "Heuristic.", breakdown: {} },
                  missing_evidence: [],
                  limitations: [],
                  causal_chain: [],
                  alternatives: [],
                  usage: { requests: 0, tool_calls: 0, input_tokens: null, output_tokens: null, time_ms: 0, provider_mode: "mock", prompt_version: "fixture" },
                },
                claims: [],
              },
            },
          ],
          evidence: [],
          trace: [],
          provider: [],
        },
      });
    }
    if (url.endsWith(`/investigations/${jobId}/impact`)) {
      return route.fulfill({ json: { severity: "medium", severity_basis: "fixture", observed_populations: [], potential_downstream: [], dependencies: [] } });
    }
    if (url.endsWith(`/investigations/${jobId}/recommendations`)) {
      return route.fulfill({ json: [] });
    }
    if (url.endsWith(`/investigations/${jobId}/approval-packages`)) {
      return route.fulfill({
        json: [{ package_id: pkgId, package_sha256: sha, revision: 1, assessment_id: assessId, recommendation_id: recId, supersedes_package_id: null }],
      });
    }
    if (url.endsWith(`/approval-packages/${pkgId}/export.json`)) {
      return route.fulfill({
        json: {
          schema_version: "approval-export-1",
          package_sha256: sha,
          package: pkg,
          review: {
            package_id: pkgId,
            package_sha256: sha,
            current_package_id: pkgId,
            revision: 1,
            is_current: true,
            stale_reasons: [],
            engineering_readiness: "conditional",
            latest_decision: decisions.at(-1) ?? null,
            effective_review_status: decisions.length ? "test_decision_only" : "pending",
            status: "not_applied",
          },
          decisions,
        },
      });
    }
    if (req.method() === "POST" && url.endsWith(`/approval-packages/${pkgId}/decisions`)) {
      const body = JSON.parse(req.postData() ?? "{}") as Record<string, unknown>;
      posted.push(body);
      if (req.headers()["x-operator-token"] !== "ephemeral-fixture-token") {
        return route.fulfill({ status: 403, json: { error: { message: "Operator authorization required." } } });
      }
      if (forceConflictOnce) {
        forceConflictOnce = false;
        return route.fulfill({
          status: 409,
          json: { error: { message: "Another decision was already recorded against the previous head." } },
        });
      }
      const created = {
        schema_version: "approval-decision-1",
        decision_id: `dec-${decisions.length + 1}`,
        package_id: pkgId,
        package_sha256: sha,
        sequence: decisions.length + 1,
        previous_decision_id: decisions.at(-1)?.decision_id ?? null,
        previous_decision_sha256: null,
        idempotency_key: body.idempotency_key,
        submitted_sha256: "d".repeat(64),
        actor: { kind: "shared_operator", subject: "operator", authentication: "operator_token", qualification: "authenticated_test", individually_authenticated_engineer: false },
        decided_at: "2026-12-25T14:05:00Z",
        decision: body.decision,
        rationale: body.rationale,
        reconsideration_reason: body.reconsideration_reason,
        acknowledged_condition_ids: body.acknowledged_condition_ids,
        acknowledged_conditions: [],
        engineering_readiness: "conditional",
        endorsement: body.decision === "approve" ? "conditional" : "not_endorsed",
        follow_up: null,
        status: "not_applied",
      };
      decisions = [...decisions, created];
      return route.fulfill({ json: created });
    }
    return route.fulfill({ json: { items: [] } });
  });

  await page.goto(`/?investigation=${jobId}&tab=remediation`);
  await expect(page.getByRole("heading", { name: /Record human review decision/i })).toBeVisible();

  // Acknowledge both condition sections.
  const ackButtons = page.getByRole("button", { name: "Acknowledge section" });
  const count = await ackButtons.count();
  for (let i = 0; i < count; i++) {
    await page.getByRole("button", { name: "Acknowledge section" }).first().click();
  }
  await expect(page.getByText("Required acknowledgments (2/2)")).toBeVisible();

  // Wrong token returns 403 and preserves rationale.
  await page.getByLabel(/Operator token/i).fill("wrong-token");
  await page.getByPlaceholder(/Record the specific evidence/i).fill("SIMULATED conditional endorsement.");
  await page.getByRole("button", { name: /Record conditional approval/i }).click();
  await expect(page.getByText(/Operator authorization required/i)).toBeVisible();
  await expect(page.getByPlaceholder(/Record the specific evidence/i)).toHaveValue("SIMULATED conditional endorsement.");

  // Valid token triggers simulated 409 conflict then succeeds on retry.
  await page.getByLabel(/Operator token/i).fill("ephemeral-fixture-token");
  await page.getByRole("button", { name: /Record conditional approval/i }).click();
  await expect(page.getByText(/Another decision was already recorded/i)).toBeVisible();
  await expect(page.getByRole("button", { name: /Reload latest package & history/i })).toBeVisible();
  await page.getByRole("button", { name: /Record conditional approval/i }).click();
  await expect(page.getByText(/Decision #1 .* recorded with status not_applied/i).first()).toBeVisible();

  // Verify token never leaked into storage or URL.
  expect(page.url()).not.toContain("ephemeral-fixture-token");
  expect(await page.evaluate(() => localStorage.length + sessionStorage.length)).toBe(0);
  expect(posted.length).toBe(3);
});
