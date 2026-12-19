import { expect, test } from "@playwright/test";

test("foundation page loads and displays actual backend connectivity status", async ({
  page,
}) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "CUSTODIAN" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Backend Connectivity" })).toBeVisible();

  // Wait for either Ready or Degraded (Phase 01) — both prove real backend connectivity.
  await expect(
    page.getByText(/^(Ready|Degraded \(Phase 01\))$/),
  ).toBeVisible({ timeout: 10_000 });
  await expect(page.getByText(/ok \(v0\.1\.0\)/)).toBeVisible();
  await expect(page.getByText("metadata_db", { exact: true })).toBeVisible();
  await expect(page.getByText("simulator", { exact: true })).toBeVisible();
});
