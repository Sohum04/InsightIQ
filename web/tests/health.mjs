import test from "node:test";
import assert from "node:assert/strict";
import { checkHealth } from "../src/health.ts";

const healthy = { service: "insightiq", status: "ok" };
test("recognizes InsightIQ", async () => {
  assert.equal(await checkHealth(async () => Response.json(healthy)), true);
});
test("rejects wrong services, HTTP errors, invalid JSON and network failures", async () => {
  for (const request of [
    async () => Response.json({status: "ok"}),
    async () => Response.json(healthy, {status: 503}),
    async () => new Response("invalid"),
    async () => { throw new Error("offline"); },
  ]) assert.equal(await checkHealth(request), false);
});
