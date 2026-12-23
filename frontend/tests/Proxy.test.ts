// @vitest-environment node
import { expect, it } from "vitest";
import config from "../vite.config";

it("preserves the browser host for server-side same-origin authorization", () => {
  const proxy = config.server?.proxy?.["/api"];
  if (typeof proxy !== "object") throw Error("API proxy configuration missing");
  expect(proxy.changeOrigin).toBe(false);
});
