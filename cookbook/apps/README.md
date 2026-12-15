# App recipes

Small web apps that use the [Infrared SDK](https://infrared.city/docs/sdk/).

| App | What it shows |
|---|---|
| [`map-grid/`](map-grid/) | MapLibre + deck.gl. Draw an area, see the job preview, press Run, see the ground grid with a legend. |
| [`facades-3d/`](facades-3d/) | three.js. Solar radiation on facades and roofs, one colour per cell, value on hover. |
| [`cloudflare-proxy/`](cloudflare-proxy/) | Production setup. A Cloudflare Worker holds the API key and serves the app. |
| [`python-fastapi/`](python-fastapi/) | Python service for previews, runs and maps. |

Keep the API key on the server. Anyone who can read the key can spend tokens.
The browser calls `/api/ir/*` on its own origin. The proxy reads public prices without a key.
It adds the key to the API routes on its list. Other API routes get 403.
The Vite development server and the Worker both use
[`cloudflare-proxy/src/proxy.ts`](cloudflare-proxy/src/proxy.ts). Keep the three
folders side by side.

For the map and facade apps, set `GITHUB_TOKEN` with package read access
before you run `npm install`. The local `.npmrc` reads it from the environment.
See the [SDK installation guide](../../plugins/infrared/skills/use-infrared/references/install.md).
