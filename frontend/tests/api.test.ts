// node --test tests/ (from frontend/). The shared request() refuses addresses that would leave the path it was given.
import assert from "node:assert/strict";
import { afterEach, test } from "node:test";

import { ApiError, request, unsafePath } from "../src/lib/api.ts";

const realFetch = globalThis.fetch;
afterEach(() => {
  globalThis.fetch = realFetch;
});

test("ordinary addresses are fine", () => {
  for (const p of [
    "/api/p/srp/requests/12/decide",
    "/api/p/wiki/pages/getting-started",
    "/api/p/blacklist/entries?search=..&kind=character",
    "/api/p/x/a.b/c",
    "/api/p/x/...",
    "/api/p/x/%2e%2e%2e",
    "me/characters",
  ]) assert.equal(unsafePath(p), false, p);
});

test("dot segments, encoded slashes and backslashes are refused", () => {
  for (const p of [
    "/api/p/recruitment/applications/../../mentors/m/12/claim",
    "/api/p/recruitment/applications/..%2F..%2Fmentors%2Fm%2F12/claim",
    "/api/p/srp/requests/%2e%2e/%2E%2E/admin/x/decide",
    "/api/p/srp/requests/./12",
    "/api/p/fleets/fat/..",
    "/api/p/fleets/fat/..%5Cadmin",
    "/api/p/fleets/fat\\..\\admin",
    "//elsewhere.example/api",
    "/api/p/x/%E0%A4%A",
  ]) assert.equal(unsafePath(p), true, p);
});

test("request() throws an ApiError and never fetches a refused address", async () => {
  let called = false;
  globalThis.fetch = (async () => {
    called = true;
    return new Response("{}");
  }) as typeof fetch;
  await assert.rejects(request("POST", "/api/p/srp/requests/..%2F..%2Frecruitment%2Fapplications%2F42/decide", {}), (e: unknown) => {
    assert.ok(e instanceof ApiError);
    assert.equal(e.status, 400);
    return true;
  });
  assert.equal(called, false);
});

test("request() still sends ordinary requests", async () => {
  let sent = "";
  globalThis.fetch = (async (url: string) => {
    sent = url;
    return new Response(JSON.stringify({ ok: true }), { status: 200 });
  }) as typeof fetch;
  assert.deepEqual(await request("GET", "/api/p/srp/requests/12"), { ok: true });
  assert.equal(sent, "/api/p/srp/requests/12");
});
