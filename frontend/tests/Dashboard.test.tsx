import { fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { Dashboard } from "../src/app/Dashboard";

afterEach(() => vi.restoreAllMocks());

it("shows an honest empty state from actual API-shaped responses", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(
      async (url: string) =>
        new Response(
          JSON.stringify(
            url.includes("/incidents")
              ? { items: [], total_matching: 0 }
              : url.includes("/portable")
                ? { items: [] }
                : { status: "empty", synthetic: true, metrics: [] },
          ),
          { status: 200 },
        ),
    ),
  );
  render(<Dashboard />);
  expect(
    await screen.findByText("No detected incidents in this page."),
  ).toBeInTheDocument();
  expect(
    screen.getByText(/No portable snapshots have been imported/i),
  ).toBeInTheDocument();
});

it("keeps an unverified proposal outside the confirmed-diagnosis view", async () => {
  const incident = {
    incident_id: "fixture-incident",
    title: "Fixture detected loss",
    severity: "medium",
    state: "inconclusive",
    component_id: "tracking_mart",
    metric_name: "output_count",
    observed: 60,
    baseline: 90,
    investigation_id: "fixture-job",
    investigation_state: "inconclusive",
    opened_at: "2026-12-21T00:00:00Z",
  };
  vi.stubGlobal(
    "fetch",
    vi.fn(
      async (url: string) =>
        new Response(
          JSON.stringify(
            url.includes("/incidents")
              ? { items: [incident], total_matching: 1 }
              : url.includes("/portable")
                ? { items: [] }
                : url.endsWith("/export")
                  ? {
                      investigation: {
                        state: "inconclusive",
                        termination_code: null,
                      },
                      verification: [],
                      evidence: [],
                      trace: [],
                      draft: { summary: "UNVERIFIED PROPOSED CAUSE" },
                    }
                  : { status: "healthy", synthetic: true, metrics: [] },
          ),
          { status: 200 },
        ),
    ),
  );
  render(<Dashboard />);
  const listbox = await screen.findByRole("listbox", { name: "Incident list" });
  expect(
    within(listbox).getByRole("option", { selected: true }),
  ).toBeInTheDocument();
  expect(
    await screen.findByText("No selected verified root cause."),
  ).toBeInTheDocument();
  expect(
    screen.queryByText("UNVERIFIED PROPOSED CAUSE"),
  ).not.toBeInTheDocument();
});

it("displays provider-unavailable abstention cleanly and jumps to evidence links", async () => {
  const evidenceId = "11111111-1111-1111-1111-111111111111";
  const incident = {
    incident_id: "inc-503",
    title: "contract_validate rejection_rate degradation",
    severity: "medium",
    state: "inconclusive",
    component_id: "contract_validate",
    metric_name: "rejection_rate",
    observed: 1,
    baseline: 0,
    investigation_id: "job-503",
    investigation_state: "inconclusive",
    latest_verification_outcome: "inconclusive",
    latest_confidence_score: 0,
    opened_at: "2026-12-22T10:08:25Z",
  };
  const exp = {
    investigation: {
      investigation_id: "job-503",
      state: "inconclusive",
      termination_code: "verification_inconclusive",
      provider_mode: "live",
      model_id: "gemini-helium",
      prompt_version: "investigation-v14",
    },
    verification: [
      {
        verification_id: "ver-503",
        result: {
          retrospective: false,
          report: {
            outcome: "inconclusive",
            severity: "medium",
            root_cause: null,
            confidence: {
              score: 0,
              band: "low",
              explanation: "Host-qualified heuristic.",
              breakdown: { selection: "no_eligible_candidate", candidates: [] },
            },
            missing_evidence: ["no_eligible_candidate"],
            limitations: [],
            causal_chain: [],
            alternatives: [],
            usage: {
              requests: 2,
              tool_calls: 1,
              input_tokens: null,
              output_tokens: null,
              time_ms: 3463,
              provider_mode: "live",
              prompt_version: "investigation-v14",
            },
          },
          claims: [
            {
              claim_id: "c1",
              state: "unverified",
              reason: "provider_503",
              statement: "Synthesis unavailable.",
              evidence_ids: [evidenceId],
            },
          ],
        },
      },
    ],
    evidence: [
      {
        evidence_id: evidenceId,
        fact_kind: "get_contracts",
        source_group: "upstream",
        completeness: "complete",
        retrieved_at: "2026-12-22T10:08:28Z",
        facts: { row_count: 1, status: "ok", facts: [] },
      },
    ],
    trace: [
      {
        seq: 1,
        occurred_at: "2026-12-22T10:08:29Z",
        event_type: "budget_or_provider_stop",
        safe_payload: { error_code: "provider_503" },
      },
    ],
    provider: [
      {
        request_id: "req-1",
        requested_at: "2026-12-22T10:08:29Z",
        model_id: "gemini-helium",
        operation: "generate",
        status: "error",
        error_code: "provider_503",
        input_tokens: null,
        output_tokens: null,
        thinking_tokens: null,
        total_tokens: null,
      },
    ],
  };

  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string) => {
      if (url.includes("/incidents")) {
        return new Response(JSON.stringify({ items: [incident], total_matching: 1 }), {
          status: 200,
        });
      }
      if (url.endsWith("/export")) {
        return new Response(JSON.stringify(exp), { status: 200 });
      }
      if (url.endsWith("/impact")) {
        return new Response(
          JSON.stringify({
            severity: "medium",
            severity_basis: "persistent",
            observed_populations: [],
            potential_downstream: [],
            dependencies: [],
          }),
          { status: 200 },
        );
      }
      return new Response(JSON.stringify({ items: [] }), { status: 200 });
    }),
  );

  render(<Dashboard />);
  expect(await screen.findByText(/1\. Evidence collected/i)).toBeInTheDocument();
  expect(screen.getByText(/2\. AI synthesis unavailable/i)).toBeInTheDocument();
  expect(screen.getByText(/0\/100 · heuristic/i)).toBeInTheDocument();

  fireEvent.click(screen.getByRole("tab", { name: /Hypotheses/i }));
  fireEvent.click(await screen.findByRole("link", { name: /ev:11111111/i }));
  expect(await screen.findByText(/ID: 11111111/i)).toBeVisible();
});

it("displays provider transitions and per-provider usage accounting accurately", async () => {
  const incident = {
    incident_id: "inc-fb",
    title: "contract_validate rejection_rate degradation",
    severity: "medium",
    state: "inconclusive",
    component_id: "contract_validate",
    metric_name: "rejection_rate",
    observed: 1,
    baseline: 0,
    investigation_id: "job-fb",
    investigation_state: "inconclusive",
    latest_verification_outcome: "inconclusive",
    latest_confidence_score: 0,
    requested_provider: "gemini",
    actual_provider: "grok",
    actual_model_id: "grok-4.3",
    opened_at: "2026-12-22T12:00:00Z",
  };
  const exp = {
    investigation: {
      investigation_id: "job-fb",
      state: "inconclusive",
      termination_code: "verification_inconclusive",
      provider_mode: "live",
      model_id: "gemini-helium",
      requested_provider: "gemini",
      actual_provider: "grok",
      actual_model_id: "grok-4.3",
      fallback_enabled: true,
      fallback_provider: "grok",
      provider_policy_version: "dual-provider-v1",
      provider_transitions: [
        {
          from_provider: "gemini",
          from_model: "gemini-helium",
          to_provider: "grok",
          to_model: "grok-4.3",
          reason: "unavailable",
          error_code: "service_unavailable",
          status_code: 503,
          stage: "synthesis",
          occurred_at: "2026-12-22T12:00:05Z",
        },
      ],
      prompt_version: "investigation-v14",
    },
    provider_accounting: {
      requested_provider: "gemini",
      actual_provider: "grok",
      actual_model_id: "grok-4.3",
      fallback_enabled: true,
      fallback_provider: "grok",
      provider_policy_version: "dual-provider-v1",
      provider_transitions: [
        {
          from_provider: "gemini",
          from_model: "gemini-helium",
          to_provider: "grok",
          to_model: "grok-4.3",
          reason: "unavailable",
          error_code: "service_unavailable",
          status_code: 503,
          stage: "synthesis",
          occurred_at: "2026-12-22T12:00:05Z",
        },
      ],
      usage_by_provider: {
        gemini: {
          provider_id: "gemini",
          models: ["gemini-helium"],
          requests: 1,
          ok_requests: 0,
          error_requests: 1,
          measured_requests: 0,
          estimated_requests: 0,
          unknown_requests: 1,
          input_tokens: null,
          output_tokens: null,
          reasoning_tokens: null,
          cached_tokens: null,
          total_tokens: null,
          cost_in_usd_ticks: null,
          estimated_cost_usd: null,
          cost_sources: ["unknown"],
        },
        grok: {
          provider_id: "grok",
          models: ["grok-4.3"],
          requests: 1,
          ok_requests: 1,
          error_requests: 0,
          measured_requests: 1,
          estimated_requests: 0,
          unknown_requests: 0,
          input_tokens: 800,
          output_tokens: 200,
          reasoning_tokens: 50,
          cached_tokens: 100,
          total_tokens: 1000,
          cost_in_usd_ticks: 14800000,
          estimated_cost_usd: 0.00148,
          cost_sources: ["provider_reported"],
        },
      },
    },
    verification: [
      {
        verification_id: "ver-fb",
        result: {
          retrospective: false,
          report: {
            outcome: "inconclusive",
            severity: "medium",
            root_cause: null,
            confidence: {
              score: 0,
              band: "low",
              explanation: "Host-qualified heuristic.",
              breakdown: { selection: "no_eligible_candidate", candidates: [] },
            },
            missing_evidence: ["upstream_evidence_missing"],
            limitations: [],
            causal_chain: [],
            alternatives: [],
            usage: {
              requests: 2,
              tool_calls: 6,
              input_tokens: 800,
              output_tokens: 200,
              time_ms: 4200,
              provider_mode: "live",
              model_id: "gemini-helium",
              prompt_version: "investigation-v14",
            },
          },
          claims: [],
        },
      },
    ],
    evidence: [],
    trace: [],
    provider: [
      {
        request_id: "req-g1",
        requested_at: "2026-12-22T12:00:05Z",
        provider_id: "gemini",
        model_id: "gemini-helium",
        operation: "generate",
        status: "error",
        error_code: "service_unavailable",
        input_tokens: null,
        output_tokens: null,
        thinking_tokens: null,
        total_tokens: null,
        safe_response: { status_code: 503 },
      },
    ],
  };

  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string) => {
      if (url.includes("/incidents")) {
        return new Response(JSON.stringify({ items: [incident], total_matching: 1 }), {
          status: 200,
        });
      }
      if (url.endsWith("/export")) {
        return new Response(JSON.stringify(exp), { status: 200 });
      }
      if (url.endsWith("/impact")) {
        return new Response(
          JSON.stringify({
            severity: "medium",
            severity_basis: "persistent",
            observed_populations: [],
            potential_downstream: [],
            dependencies: [],
          }),
          { status: 200 },
        );
      }
      return new Response(JSON.stringify({ items: [] }), { status: 200 });
    }),
  );

  render(<Dashboard />);
  expect(await screen.findByText(/Provider transition history \(1\)/i)).toBeInTheDocument();
  expect(screen.getByText(/gemini \(gemini-helium\) → grok \(grok-4\.3\)/i)).toBeInTheDocument();
  expect(screen.getByText(/\$0\.001480/i)).toBeInTheDocument();
});

it("renders HTTP 400 Groq provider error accurately and shows optional model_diagnostics", async () => {
  const incident = {
    incident_id: "inc-t02-groq",
    title: "contract_validate rejection_rate degradation",
    severity: "medium",
    state: "inconclusive",
    component_id: "contract_validate",
    metric_name: "rejection_rate",
    observed: 1,
    baseline: 0,
    investigation_id: "job-t02-groq",
    investigation_state: "inconclusive",
    latest_verification_outcome: "inconclusive",
    latest_confidence_score: 0,
    requested_provider: "groq",
    actual_provider: "groq",
    actual_model_id: "openai/gpt-oss-120b",
    opened_at: "2026-12-22T20:59:35Z",
  };
  const exp = {
    investigation: {
      investigation_id: "job-t02-groq",
      state: "inconclusive",
      termination_code: "verification_inconclusive",
      provider_mode: "live",
      requested_provider: "groq",
      actual_provider: "groq",
      actual_model_id: "openai/gpt-oss-120b",
      prompt_version: "investigation-v21",
    },
    verification: [
      {
        verification_id: "ver-groq-1",
        result: {
          retrospective: false,
          report: {
            outcome: "inconclusive",
            severity: "medium",
            root_cause: null,
            confidence: {
              score: 0,
              band: "low",
              explanation: "Host-qualified heuristic.",
              breakdown: { selection: "no_eligible_candidate", candidates: [] },
            },
            missing_evidence: ["no_eligible_candidate"],
            limitations: [],
            causal_chain: [],
            alternatives: [],
            usage: {
              requests: 2,
              tool_calls: 8,
              input_tokens: 4875,
              output_tokens: 1193,
              time_ms: 62969,
              provider_mode: "live",
              model_id: "openai/gpt-oss-120b",
              prompt_version: "investigation-v21",
            },
          },
          claims: [],
        },
      },
    ],
    evidence: [],
    trace: [],
    provider: [
      {
        request_id: "req-groq-err",
        requested_at: "2026-12-22T20:59:45Z",
        provider_id: "groq",
        model_id: "openai/gpt-oss-120b",
        operation: "generate",
        status: "error",
        error_code: "provider_bad_request",
        input_tokens: null,
        output_tokens: null,
        thinking_tokens: null,
        total_tokens: null,
        safe_response: {
          status_code: 400,
          message: "Generated JSON does not match the expected schema.",
        },
      },
    ],
    model_diagnostics: [{ request_id: "req-groq-err", valid: false }],
  };

  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string) => {
      if (url.includes("/incidents")) {
        return new Response(JSON.stringify({ items: [incident], total_matching: 1 }), {
          status: 200,
        });
      }
      if (url.endsWith("/export")) {
        return new Response(JSON.stringify(exp), { status: 200 });
      }
      if (url.endsWith("/impact")) {
        return new Response(
          JSON.stringify({
            severity: "medium",
            severity_basis: "persistent",
            observed_populations: [],
            potential_downstream: [],
            dependencies: [],
          }),
          { status: 200 },
        );
      }
      return new Response(JSON.stringify({ items: [] }), { status: 200 });
    }),
  );

  render(<Dashboard />);
  expect(await screen.findByText(/2\. AI synthesis error/i)).toBeInTheDocument();
  expect(screen.queryByText(/Provider unavailable/i)).not.toBeInTheDocument();
  expect(screen.getByText(/groq \(openai\/gpt-oss-120b\) returned HTTP 400/i)).toBeInTheDocument();
  expect(screen.getByText(/Generated JSON does not match the expected schema/i)).toBeInTheDocument();
  expect(screen.getByRole("button", { name: /Latest T02 · Inconclusive · 0\/100 · groq/i })).toBeInTheDocument();

  fireEvent.click(screen.getByRole("tab", { name: /Technical/i }));
  expect(await screen.findByText(/1 diagnostic record/i)).toBeInTheDocument();
});

it("updates T02 shortcut dynamically when backend returns a diagnosed T02 investigation", async () => {
  const acceptedT02 = {
    incident_id: "inc-t02-ok",
    title: "contract_validate rejection_rate degradation",
    severity: "medium",
    state: "diagnosed",
    component_id: "contract_validate",
    metric_name: "rejection_rate",
    observed: 1,
    baseline: 0,
    investigation_id: "job-t02-ok",
    investigation_state: "diagnosed",
    latest_verification_outcome: "diagnosed",
    latest_confidence_score: 92,
    actual_provider: "groq",
    opened_at: "2026-12-22T22:00:00Z",
  };
  const exp = {
    investigation: {
      investigation_id: "job-t02-ok",
      state: "diagnosed",
      termination_code: null,
      provider_mode: "live",
      actual_provider: "groq",
      actual_model_id: "openai/gpt-oss-120b",
      prompt_version: "investigation-v22",
    },
    verification: [
      {
        verification_id: "ver-ok",
        result: {
          retrospective: false,
          report: {
            outcome: "diagnosed",
            severity: "medium",
            root_cause: {
              component_id: "source_api",
              mechanism_code: "contract_mismatch",
              statement: "source_api emitted incompatible contract v2 payloads.",
            },
            confidence: {
              score: 92,
              band: "high",
              explanation: "Host-qualified heuristic.",
              breakdown: { selection: "source_api", candidates: [] },
            },
            missing_evidence: [],
            limitations: [],
            causal_chain: [],
            alternatives: [],
            usage: {
              requests: 2,
              tool_calls: 6,
              input_tokens: 1200,
              output_tokens: 300,
              time_ms: 4100,
              provider_mode: "live",
              model_id: "openai/gpt-oss-120b",
              prompt_version: "investigation-v22",
            },
          },
          claims: [],
        },
      },
    ],
    evidence: [],
    trace: [],
    provider: [],
  };

  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string) => {
      if (url.includes("/incidents")) {
        return new Response(JSON.stringify({ items: [acceptedT02], total_matching: 1 }), {
          status: 200,
        });
      }
      if (url.endsWith("/export")) {
        return new Response(JSON.stringify(exp), { status: 200 });
      }
      if (url.endsWith("/impact")) {
        return new Response(
          JSON.stringify({
            severity: "medium",
            severity_basis: "persistent",
            observed_populations: [],
            potential_downstream: [],
            dependencies: [],
          }),
          { status: 200 },
        );
      }
      return new Response(JSON.stringify({ items: [] }), { status: 200 });
    }),
  );

  render(<Dashboard />);
  expect(
    await screen.findByRole("button", { name: /Latest T02 · Verified · 92\/100 · groq/i }),
  ).toBeInTheDocument();
  expect(
    await screen.findByText(/source_api emitted incompatible contract v2 payloads/i),
  ).toBeInTheDocument();
  expect(screen.queryByText(/503/)).not.toBeInTheDocument();
});
