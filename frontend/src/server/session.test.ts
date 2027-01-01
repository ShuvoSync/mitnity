import { afterEach, expect, it, vi } from "vitest";
import { expiry, refresh } from "./session";

const answer = (status: number, body: object = {}) => new Response(JSON.stringify(body), { status });
afterEach(() => vi.unstubAllGlobals());

it("reads when a token ends, and does not trip over nonsense", () => {
  const token = `x.${Buffer.from(JSON.stringify({ exp: 1234 })).toString("base64url")}.y`;
  expect([expiry(token), expiry("nonsense"), expiry("")]).toEqual([1234, 0, 0]);
});

it("uses a refresh token once, also when many requests come together", async () => {
  const fetch = vi.fn(async () => answer(200, { access: "a2", refresh: "r2" }));
  vi.stubGlobal("fetch", fetch);
  const results = await Promise.all([refresh("r1"), refresh("r1"), refresh("r1")]);
  results.push(await refresh("r1")); // a little later, with the old cookie
  expect(results).toEqual(Array(4).fill({ access: "a2", refresh: "r2" }));
  expect(fetch).toHaveBeenCalledTimes(1);
});

it("keeps the login when the API is away, and ends it when the API says so", async () => {
  const fetch = vi.fn().mockRejectedValueOnce(new Error("down")).mockResolvedValueOnce(answer(503)).mockResolvedValueOnce(answer(401));
  vi.stubGlobal("fetch", fetch);
  expect(await refresh("r9")).toBe("unavailable");
  expect(await refresh("r9")).toBe("unavailable");
  expect(await refresh("r9")).toBe("ended");
});
