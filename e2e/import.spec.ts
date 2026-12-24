import { test, expect } from "@playwright/test";

test("judge workspace offers persistent sample and custom modes", async ({ page }) => {
  // Intercept every judge API call: this test cannot consume provider operations.
  const calls: { method: string; path: string }[] = [];
  await page.route("**/api/v1/judge/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    calls.push({ method: request.method(), path });
    if (path.endsWith("/workspace")) {
      await route.fulfill({ json: { samples: [{ id: "sample-1", description: "Start sample" }], provider_mode: "live" } });
    } else if (path.endsWith("/investigations")) {
      await route.fulfill({ json: { items: [] } });
    } else {
      await route.fulfill({ status: 503, json: { detail: "Test intercepted request" } });
    }
  });
  await page.goto("/?view=import");
  await expect(page.getByRole("heading", { name: "Investigate an incident", exact: true })).toBeVisible();
  const sample = page.getByRole("radio", { name: /Try Sample Incident/ });
  const custom = page.getByRole("radio", { name: /Use Custom Incident Data/ });
  await expect(sample).toBeChecked();
  await expect(custom).toBeVisible();
  await expect(page.getByRole("button", { name: "Start sample" })).toBeVisible();
  await expect(page.getByLabel("Import access token", { exact: true })).toHaveCount(0);
  await expect(page.getByLabel("Paste JSON", { exact: true })).toHaveCount(0);
  await custom.check();
  await expect(sample).toBeVisible();
  await expect(custom).toBeChecked();
  await expect(page.getByLabel("Import access token", { exact: true })).toHaveAttribute("type", "password");
  await expect(page.getByLabel("Paste JSON", { exact: true })).toBeVisible();
  await expect(page.getByText("Browse files", { exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: "Validate evidence", exact: true })).toBeDisabled();
  await expect(page.getByRole("button", { name: "Start AI investigation", exact: true })).toBeDisabled();
  await sample.check();
  await expect(custom).toBeVisible();
  await expect(page.getByRole("button", { name: "Start sample" })).toBeVisible();
  await page.getByRole("button", { name: "Start sample" }).click();
  await expect(page.getByRole("alert")).toContainText("Test intercepted request");
  expect(calls).toContainEqual({ method: "POST", path: "/api/v1/judge/samples/sample-1" });
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
});
