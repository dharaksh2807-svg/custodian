import { expect, test } from "@playwright/test";

test.beforeEach(async ({ context, baseURL }) => {
  const origin = new URL(baseURL!).origin;
  await context.route("**/*", (route) =>
    new URL(route.request().url()).origin === origin
      ? route.continue()
      : route.abort("blockedbyclient"),
  );
});

test("foundation page loads and displays actual backend connectivity status", async ({
  page,
}) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "CUSTODIAN" })).toBeVisible();
  const connectivity = page.locator("section", {
    has: page.getByRole("heading", { name: "Backend Connectivity" }),
  });
  await expect(
    connectivity.getByRole("heading", { name: "Backend Connectivity" }),
  ).toBeVisible();

  // Wait for either Ready or Degraded — both prove real backend connectivity.
  await expect(connectivity.getByText(/^(Ready|Degraded)$/)).toBeVisible({
    timeout: 10_000,
  });
  await expect(connectivity.getByText(/ok \(v0\.1\.0\)/)).toBeVisible();
  await expect(connectivity.getByText("metadata_db", { exact: true })).toBeVisible();
  await expect(connectivity.getByText("simulator", { exact: true })).toBeVisible();
});

test("dashboard reads actual persisted evidence on desktop and mobile", async ({
  page,
  request,
}) => {
  const job = process.env.E2E_JOB_ID;
  test.skip(
    !job,
    "Requires an actual retained investigation, without generating a new one.",
  );
  const response = await request.get(`/api/v1/investigations/${job}/report`);
  expect(response.ok()).toBeTruthy();
  const report = await response.json();
  await page.goto(`/?investigation=${job}`);
  await expect(
    page.getByRole("heading", { name: "Detected incidents" }),
  ).toBeVisible();
  // Match the actual incident whose selected investigation has this immutable report.
  const incidents = await (await request.get("/api/v1/incidents")).json();
  const item = incidents.items.find(
    (incident: { investigation_id: string }) =>
      incident.investigation_id === job,
  );
  expect(item).toBeTruthy();

  await expect(
    page.getByRole("heading", { name: "Investigation summary" }),
  ).toBeVisible();
  await expect(
    page.getByText(`${report.confidence.score}/100 · heuristic`),
  ).toBeVisible();
  await expect(
    page.getByRole("link", { name: "Readable report" }),
  ).toHaveAttribute("href", `/api/v1/investigations/${job}/report.txt`);
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(
    page.getByRole("heading", { name: "Investigation summary" }),
  ).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBeTruthy();
});

test("portable snapshot report is served by the actual metadata API", async ({
  page,
  request,
}) => {
  const caseId = process.env.E2E_PORTABLE_CASE_ID;
  test.skip(
    !caseId,
    "Requires an explicitly imported synthetic or owner-supplied snapshot.",
  );
  const response = await request.get(`/api/v1/portable/${caseId}`);
  expect(response.ok()).toBeTruthy();
  const report = await response.json();
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "Portable snapshot investigations" }),
  ).toBeVisible();
  await page
    .getByRole("button", {
      name: `${report.playbook} · ${report.provenance} · ${report.outcome} · ${caseId!.slice(0, 8)}`,
      exact: true,
    })
    .click();
  await expect(
    page.getByText(
      new RegExp(
        `host confidence ${report.confidence.candidates[0]?.score ?? 0}/100`,
      ),
    ),
  ).toBeVisible();
  await expect(
    page.getByRole("link", { name: "Readable snapshot report" }),
  ).toHaveAttribute("href", `/api/v1/portable/${caseId}/report.txt`);
  await page.setViewportSize({ width: 390, height: 844 });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBeTruthy();
});
