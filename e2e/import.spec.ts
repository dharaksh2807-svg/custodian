import { test, expect } from "@playwright/test";

test("judge workspace defaults to sample mode and scopes custom upload controls", async ({ page }) => {
  await page.goto("/?view=import");
  await expect(page.getByRole("heading", { name: "Investigate an incident", exact: true })).toBeVisible();
  const custom = page.getByRole("checkbox", { name: "Use custom incident data", exact: true });
  await expect(custom).not.toBeChecked();
  await expect(page.getByLabel("Import access token", { exact: true })).toHaveCount(0);
  await expect(page.getByLabel("Paste JSON", { exact: true })).toHaveCount(0);
  await custom.check();
  await expect(page.getByLabel("Import access token", { exact: true })).toHaveAttribute("type", "password");
  await expect(page.getByLabel("Paste JSON", { exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: "Start AI investigation", exact: true })).toBeDisabled();
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
});
