import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { ImportIncident } from "../src/features/incidents/ImportIncident";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

it("defaults to genuine sample admission without upload or credentials", async () => {
  const fetcher = vi.fn(
    async (input: RequestInfo | URL, options?: RequestInit) => {
      const path = String(input);
      if (path.endsWith("/workspace"))
        return Response.json({
          provider_mode: "live",
          samples: [
            {
              id: "sample-01",
              description: "Recent windows produced no output",
            },
          ],
        });
      if (path.endsWith("/samples/sample-01")) {
        expect(options?.method).toBe("POST");
        expect(options?.headers).toEqual({
          "Content-Type": "application/json",
        });
        expect(Object.keys(JSON.parse(String(options?.body)))).toEqual([
          "idempotency_key",
        ]);
        return Response.json(
          {
            error: {
              message:
                "Fresh verified provider capacity is required outside protected reserves.",
            },
          },
          { status: 503 },
        );
      }
      return Response.json({ items: [] });
    },
  );
  vi.stubGlobal("fetch", fetcher);
  render(<ImportIncident />);
  expect(screen.getByRole("radio", { name: /Use Custom Incident Data/ })).not.toBeChecked();
  expect(
    screen.queryByLabelText("Import access token"),
  ).not.toBeInTheDocument();
  fireEvent.click(await screen.findByText("Recent windows produced no output"));
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Fresh verified provider capacity",
  );
  expect(
    fetcher.mock.calls.filter(([url]) => String(url).includes("/samples/"))
      .length,
  ).toBe(1);
});

it("reveals custom evidence and import-only token fields only when selected", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string) =>
      Response.json(
        url.endsWith("/workspace")
          ? { provider_mode: "live", samples: [] }
          : { items: [] },
      ),
    ),
  );
  render(<ImportIncident />);
  await waitFor(() =>
    expect(screen.getByRole("radio", { name: /Use Custom Incident Data/ })).not.toBeChecked(),
  );
  fireEvent.click(screen.getByRole("radio", { name: /Use Custom Incident Data/ }));
  expect(screen.getByRole("radio", { name: /Try Sample Incident/ })).toBeVisible();
  expect(screen.getByLabelText("Import access token")).toHaveAttribute(
    "type",
    "password",
  );
  expect(screen.getByLabelText("Paste JSON")).toBeInTheDocument();
  expect(screen.getByText("Validate evidence")).toBeDisabled();
});
