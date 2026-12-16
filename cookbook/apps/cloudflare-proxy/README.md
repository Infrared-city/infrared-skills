# Cloudflare proxy: keep the API key off the browser

A Cloudflare Worker that serves your built app and proxies the Infrared API.
The API key is a Worker secret. See [where to run the SDK](../../../plugins/infrared/skills/use-infrared/references/architecture-patterns.md#choose-where-to-run-the-sdk).

![The map-grid app, served and proxied by the Worker (wrangler dev)](screenshot.png)

## Contents

- [Run it](#run-it) · [What the Worker does](#what-the-worker-does) · [Browser client](#browser-client)
- [Protection](#protection) · [Files](#files) · [Server example](#server-example)
- [Local and hosted apps](#local-and-hosted-apps)


## Run it

1. Follow the [browser setup](../README.md#run-a-browser-app) for package access. Build the map and install the Worker dependencies. `(cd ../map-grid && npm install && npm run build) && npm install`
2. Put the key in `.dev.vars` (git-ignored): `INFRARED_API_KEY=...`
3. Run `npm run build` for a local check. Run `npx wrangler dev` and open <http://localhost:8787>.

Run `npm test` with Node.js 22.6 or later to check the relay with local test responses.
Before a public deployment, add the [access checks](#protection) and store
the key with `npx wrangler secret put INFRARED_API_KEY`.

## What the Worker does

The default base URL is `https://api.infrared.city/v2`. To use another
endpoint, set `INFRARED_BASE_URL` in the Worker variables or in local
`.dev.vars`. For Vite, set it in the server environment. Use the complete
URL that Infrared gives you. Leave off `/v2` if the URL has no version.
Only the public pricing route removes a final version segment.
Keep `fetch_redirect_error` in the Worker flags so the relay can reject
redirects when it reads a result.

| Path | Goes to | Notes |
|---|---|---|
| `/api/ir/billing/pricing` | `https://api.infrared.city/billing/pricing` | Public price list. No key. |
| `/api/ir/*` | `https://api.infrared.city/v2/*` | Only the routes the SDK calls (`API_ROUTES` in `src/proxy.ts`); all others get 403. Adds `X-Api-Key`. Drops `Authorization`, cookies, `Origin`. |
| `/api/results/<id>` | Result file | The proxy gets the download link from the API. It sends no API key or cookies to storage. |
| Other paths | Static app | The Worker handles `/api/*` first. |

The browser can send a result ID only. The proxy reads the file because
the storage service can block a direct browser download. Uploads go
directly to storage.

## Browser client

```ts
import { InfraredClient } from "@infrared-city/infrared-sdk";
import { relayUrl } from "./proxy";  // Copy src/proxy.ts into the browser app.
const client = new InfraredClient({
  baseUrl: `${location.origin}/api/ir`,
  auth: async () => ({}),            // no credential in the browser; the proxy signs
  fetch: (input, init) => fetch(input instanceof Request ? input : relayUrl(String(input)), init),
});
```

`InfraredClient` needs a credential option: without `apiKey`, `token`, `getToken`
or `auth` the constructor throws. An `auth` that returns no header is accepted.

## Protection

The proxy spends **your** key for every visitor that it lets through. These
layers decide who gets through:

- **Route allowlist** (`API_ROUTES` in `src/proxy.ts`): only the calls the SDK makes
  for the analysis and its results. Other routes return 403.
- **Origin check** (`src/proxy.ts`): a POST must come from the Worker's own origin or
  from `ALLOWED_ORIGINS`. This stops other web pages. It does not stop scripts: a
  script can send any `Origin`.
- **Rate limit** (`RUN_LIMITER` in `wrangler.jsonc`): 60 write calls per minute per
  client IP. Check the limit with a typical site.
- **Your sign-in check**: for a public app, check the user's session in
  `src/worker.ts` before `handleProxy`, and key the rate limit on the user, not the IP.
  This is the real protection of your token budget.

## Files

| File | What it does |
|---|---|
| `src/proxy.ts` | The proxy (Web `Request`/`Response` only). The Vite dev servers of the apps use it too. |
| `src/worker.ts` | Rate limit, your sign-in check, then `handleProxy`, else the static app. |
| `wrangler.jsonc` | Assets folder, `ALLOWED_ORIGINS`, rate limit binding. |

## Server example

The [Worker proxy](src/proxy.ts) uses the production API by default.
The following example runs the SDK on a Node server.

Give the handler a verified session or `null`.
The server supplies the site and an optional token limit.

```ts
import { InfraredClient, initializeCore, areaGridValuesF32, type Polygon,
         type AreaBuildings } from "@infrared-city/infrared-sdk";

await initializeCore();
const client = new InfraredClient({ apiKey: process.env.INFRARED_API_KEY });
const payload = { analysisType: "sky-view-factors" } as const;
type Site = { polygon: Polygon, buildings: AreaBuildings, maxTokens?: number };
async function grid(session: { site: Site } | null) {
  if (!session) throw new Error("Sign in");
  const { polygon, buildings, maxTokens } = session.site;
  const result = await client.runAreaAndWait(payload, polygon, { buildings, maxTokens, retries: 0 });
  if (!("gridShape" in result)) throw new Error("Expected a ground grid.");
  return { grid: areaGridValuesF32(result), bounds: result.bounds };
}
```

For a proxy, allow only the calls the app needs. Test that a signed-out
visitor cannot start a job.

## Local and hosted apps

Keep the development server on localhost. A server that listens on the
network can let other devices spend your tokens. Keep local secrets out
of version control. For a hosted Worker, use a Worker secret.

The same rules apply to other hosts. See
[Users and storage](../../../plugins/infrared/skills/use-infrared/references/architecture-patterns.md#users-and-storage).
