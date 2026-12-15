import assert from "node:assert/strict";
import test from "node:test";
import { handleProxy, relayUrl } from "./src/proxy.ts";

const env = { INFRARED_API_KEY: crypto.randomUUID() };
const call = (path) => handleProxy(new Request("https://app.example" + path), env);

test("the relay reads the API link and keeps credentials out of storage", async (t) => {
  const file = "https://sample.s3.eu-west-1.amazonaws.com/result?part=1";
  const send = t.mock.method(globalThis, "fetch", async (url, options) => {
    assert.equal(options.redirect, "error");
    if (url === file) {
      assert.equal(options.headers, undefined);
      return new Response("result");
    }
    assert.equal(url, "https://api.infrared.city/v2/async/jobs/example/results");
    assert.equal(options.headers["X-Api-Key"], env.INFRARED_API_KEY);
    return new Response(null, { headers: { Link: `<${file}>; rel="results"` } });
  });

  const reply = await call("/api/ir/async/jobs/example/results");
  const link = reply.headers.get("Link").match(/^<([^>]+)>/)[1];
  const result = await call(relayUrl(link));
  assert.equal(await result.text(), "result");
  assert.equal(send.mock.callCount(), 2);
});

test("reject a path in place of an ID and a link outside storage", async (t) => {
  const send = t.mock.method(globalThis, "fetch", async () =>
    new Response(null, { headers: { Link: "<https://other.example/result>" } }));
  assert.equal((await call("/api/results/example/other")).status, 403);
  assert.equal(send.mock.callCount(), 0);
  assert.equal((await call("/api/results/example")).status, 502);
  assert.equal(send.mock.callCount(), 1);
});
