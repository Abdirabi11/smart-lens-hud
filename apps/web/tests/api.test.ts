import { afterEach, expect, test, vi } from "vitest";

import { fetchHealth } from "@/lib/api";

afterEach(() => vi.unstubAllGlobals());

test("returns the health body", async () => {
  const fetchMock = vi.fn(async () => Response.json({ status: "ok" }));
  vi.stubGlobal("fetch", fetchMock);
  await expect(fetchHealth()).resolves.toEqual({ status: "ok" });
  expect(fetchMock).toHaveBeenCalledWith("http://127.0.0.1:8000/health", expect.anything());
});

test("rejects on an HTTP error", async () => {
  vi.stubGlobal("fetch", async () => new Response(null, { status: 403 }));
  await expect(fetchHealth()).rejects.toThrow("HTTP 403");
});
