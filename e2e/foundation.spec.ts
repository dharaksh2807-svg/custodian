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
  await expect(page.getByRole("heading", { name: "Backend Connectivity" })).toBeVisible();

  // Wait for either Ready or Degraded — both prove real backend connectivity.
  await expect(
    page.getByText(/^(Ready|Degraded)$/),
  ).toBeVisible({ timeout: 10_000 });
  await expect(page.getByText(/ok \(v0\.1\.0\)/)).toBeVisible();
  await expect(page.getByText("metadata_db", { exact: true })).toBeVisible();
  await expect(page.getByText("simulator", { exact: true })).toBeVisible();
});
