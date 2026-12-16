// The key-holding proxy, written with Web standard Request/Response only.
// The Cloudflare Worker (worker.ts) uses it in production. The Vite dev servers
// of ../map-grid and ../facades-3d use the same file, so dev = prod.
//
// The SDK asks for a Link header, then downloads the file. Give it a local
// route. Only the server reads the actual download URL from the API.

export interface ProxyEnv {
  /** The Infrared API key. A secret: `wrangler secret put INFRARED_API_KEY`. */
  INFRARED_API_KEY: string;
  /** Complete API base URL supplied by the server operator. */
  INFRARED_BASE_URL?: string;
  /** Comma-separated extra origins that may call the proxy (the page's own origin always may). */
  ALLOWED_ORIGINS?: string;
}

const DEFAULT_BASE_URL = "https://api.infrared.city/v2";
const PRICING = "/billing/pricing";
const API_PREFIX = "/api/ir/";
const RELAY_PREFIX = "/api/results/";
/**
 * The only API routes the proxy forwards: the calls the TypeScript SDK makes for
 * area runs, surface (facade) runs and preview. Every other path (account, keys,
 * billing history, ...) gets 403, so a visitor cannot use your key for them.
 * Paths are relative to the API base URL. Ids and analysis names are plain [A-Za-z0-9_-] only.
 */
const ID = "[A-Za-z0-9_-]+";
const RESULT_PATH = new RegExp(`^/async/jobs/(${ID})/results$`);
const API_ROUTES: ReadonlyArray<[method: string, path: RegExp]> = [
  ["POST", /^\/uploads\/presign$/],                         // upload URL for the geometry
  ["GET", /^\/binary\/v1\/capabilities$/],                  // which binary schemas the API reads
  ["POST", new RegExp(`^/binary/v1/async/${ID}$`)],          // submit one job (binary geometry)
  ["POST", /^\/binary\/v1\/async-batch$/],                  // submit many jobs in one call
  ["POST", new RegExp(`^/async/(?!jobs$)${ID}$`)],           // submit one job (JSON)
  ["GET", /^\/async\/jobs$/],                                // batch status (?ids=...)
  ["GET", new RegExp(`^/async/jobs/${ID}$`)],                // status of one job
  ["GET", RESULT_PATH],                                      // result link
  ["GET", /^\/billing\/pricing$/],                           // public price list (preview with pricing)
];

/** True when the SDK makes this call. HEAD counts as GET. */
export function isAllowedRoute(method: string, path: string): boolean {
  const m = method === "HEAD" ? "GET" : method;
  return API_ROUTES.some(([rm, re]) => rm === m && re.test(path));
}

// Use an HTTPS link even on localhost. The browser maps it to its own origin.
const RELAY_ORIGIN = "https://results.invalid";

export function relayUrl(url: string): string {
  const u = new URL(url, RELAY_ORIGIN);
  return u.origin === RELAY_ORIGIN && u.pathname.startsWith(RELAY_PREFIX) ? u.pathname : url;
}

const json = (status: number, message: string) =>
  new Response(JSON.stringify({ error: message }), { status, headers: { "content-type": "application/json" } });

/** Handle one request. Returns `undefined` when the path is not a proxy path. */
export async function handleProxy(request: Request, env: ProxyEnv): Promise<Response | undefined> {
  const url = new URL(request.url);
  const isApi = url.pathname.startsWith(API_PREFIX);
  const isRelay = url.pathname.startsWith(RELAY_PREFIX);
  if (!isApi && !isRelay) return undefined;

  // 1. Origin check. A browser sends `Origin` on every POST and on cross-origin GETs.
  //    It stops other web pages from using your key. It does NOT stop scripts:
  //    add your own sign-in check and a rate limit for that (see README).
  const origin = request.headers.get("Origin");
  const allowed = new Set([url.origin, ...(env.ALLOWED_ORIGINS ?? "").split(",").map((s) => s.trim()).filter(Boolean)]);
  if (origin && !allowed.has(origin)) return json(403, "origin not allowed");
  if (request.method !== "GET" && request.method !== "HEAD" && !origin) return json(403, "missing Origin");

  const baseUrl = (env.INFRARED_BASE_URL?.trim() || DEFAULT_BASE_URL).replace(/\/+$/, "");
  if (isApi) {
    // 2. Route allowlist: forward only the calls the SDK makes. Without it, any
    //    visitor could call every API route as you (the key owner).
    const path = `/${url.pathname.slice(API_PREFIX.length)}`;
    if (!isAllowedRoute(request.method, path)) return json(403, "route not allowed");
    // Pricing is public. It uses the API root and needs no credentials.
    if (path === PRICING) {
      const root = baseUrl.replace(/\/v\d+$/, "");
      return fetch(root + PRICING, { method: request.method });
    }
    if (!env.INFRARED_API_KEY) return json(500, "INFRARED_API_KEY is not set on the proxy");
    const result = RESULT_PATH.exec(path);
    if (result) {
      return new Response(null, {
        headers: { Link: `<${RELAY_ORIGIN}${RELAY_PREFIX}${result[1]}>; rel="results"`, "Cache-Control": "no-store" },
      });
    }
    const target = `${baseUrl}${path}${url.search}`;
    const headers = new Headers(request.headers);
    for (const h of ["host", "cookie", "authorization", "origin", "referer"]) headers.delete(h);
    headers.set("X-Api-Key", env.INFRARED_API_KEY);
    const hasBody = request.method !== "GET" && request.method !== "HEAD";
    return fetch(target, {
      method: request.method,
      headers,
      body: hasBody ? request.body : undefined,
      // Node's fetch needs this for a streamed body; Workers ignore it.
      ...(hasBody ? { duplex: "half" } : {}),
    } as RequestInit);
  }

  // The caller can give a result ID only. Never accept a URL from a browser.
  if (request.method !== "GET" && request.method !== "HEAD") return json(405, "relay is read-only");
  const id = url.pathname.slice(RELAY_PREFIX.length);
  if (!new RegExp(`^${ID}$`).test(id)) return json(403, "invalid result ID");
  if (!env.INFRARED_API_KEY) return json(500, "INFRARED_API_KEY is not set on the proxy");
  const reply = await fetch(`${baseUrl}/async/jobs/${id}/results`, {
    headers: { "X-Api-Key": env.INFRARED_API_KEY }, redirect: "error",
  });
  if (!reply.ok) return reply;
  await reply.body?.cancel();
  const link = reply.headers.get("Link")?.trim() ?? "";
  const href = /^<([^<>\s]+)>(?:\s*;\s*rel=(?:"results"|results))?$/i.exec(link)?.[1] ?? link;
  if (!/^https:\/\/[a-z0-9.-]+\.s3\.[a-z0-9-]+\.amazonaws\.com\//i.test(href)) {
    return json(502, "invalid result link");
  }
  return fetch(href, { method: request.method, redirect: "error" });
}
