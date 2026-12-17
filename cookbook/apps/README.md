# App recipes

Small, runnable apps. Three are web apps on the
[Infrared TypeScript SDK](https://infrared.city/docs/sdk/1.0/api/typescript/)
(`@infrared-city/infrared-sdk` 1.0.1 or later). The fourth, `revit-dynamo/`, is the Python SDK in
Revit 2026 and has its own README and install steps. Copy one and change it.

| App | What it shows |
|---|---|
| [`map-grid/`](map-grid/) | MapLibre + deck.gl. Draw an area, see the job preview, press Run, see the ground grid with a legend. |
| [`facades-3d/`](facades-3d/) | three.js. Solar radiation on facades and roofs, one colour per cell, value on hover. |
| [`cloudflare-proxy/`](cloudflare-proxy/) | Production setup. A Cloudflare Worker holds the API key and serves the app. |
| [`revit-dynamo/`](revit-dynamo/) | Python SDK in Revit 2026. One Dynamo script with one command line colours the ground and the facades of the selected buildings, or of the whole model. |

The three web apps use the same rule: **the browser never holds the API key.** The browser
calls `/api/ir/*` on its own origin. A proxy adds the key and forwards the call to
`https://api.infrared.city/v2/*`. It forwards only the routes the SDK calls; all
other routes get 403. In development the Vite dev server is the proxy.
In production the Worker is the proxy. Both run the same file:
[`cloudflare-proxy/src/proxy.ts`](cloudflare-proxy/src/proxy.ts). Keep the three
folders side by side.

Requirements for the web apps: Node 20 or later, an Infrared API key (<https://infrared.city>).
Each folder has a local `.npmrc` that gets the SDK from the public npm registry.
Keep it: a global `~/.npmrc` that maps `@infrared-city` to GitHub Packages makes
npm look there and not on npmjs.org.
