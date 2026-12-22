import { act } from "react";
import { render, screen } from "@testing-library/react";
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
            url.endsWith("/incidents")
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
  expect(screen.getByText(/Synthetic LogiFlow/)).toBeInTheDocument();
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
            url.endsWith("/incidents")
              ? { items: [incident] }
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
  const review = await screen.findByRole("button", {
    name: "Review investigation",
  });
  await act(async () => {
    review.click();
  });
  expect(
    await screen.findByText("No selected verified root cause."),
  ).toBeInTheDocument();
  expect(
    screen.queryByText("UNVERIFIED PROPOSED CAUSE"),
  ).not.toBeInTheDocument();
});
