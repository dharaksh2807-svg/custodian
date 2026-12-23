import { test, expect } from "@playwright/test";

test("deterministic import presents complete sample and authorization feedback", async ({ page }) => {
  await page.goto("/?view=import");
  await expect(page.getByRole("heading", { name: "Import Incident", exact: true })).toBeVisible();
  await expect(page.getByText("Deterministic Evidence Verification", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Load sample incident", exact: true }).click();
  await expect(page.getByLabel("Paste JSON", { exact: true })).toHaveValue(/custodian-import-1/);
  await page.getByRole("button", { name: "Validate & Investigate", exact: true }).click();
  await expect(page.getByRole("alert").filter({ hasText: "dedicated import capability" })).toBeVisible();
});
