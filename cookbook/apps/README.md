# App recipes

Use the [architecture guide](../../plugins/infrared/skills/use-infrared/references/architecture-patterns.md) to choose between a browser app with a proxy and a Python service.
The examples show how to read [ground grids and facade values](../../plugins/infrared/skills/use-infrared/references/results.md).

| App | What it shows |
|---|---|
| [`map-grid/`](map-grid/) | MapLibre + deck.gl. Draw an area, press Run, see the ground grid with a legend. |
| [`facades-3d/`](facades-3d/) | three.js. Solar radiation on facades and roofs, one colour per cell, value on hover. |
| [`cloudflare-proxy/`](cloudflare-proxy/) | Server setup. A Cloudflare Worker holds the API key and serves the app. |
| [`python-fastapi/`](python-fastapi/) | Python service for previews, runs and maps. |

## Run a browser app

Keep the three TypeScript folders together. Both apps use the
[proxy](cloudflare-proxy/README.md#what-the-worker-does).

1. Set `GITHUB_TOKEN` with package read access. The local `.npmrc` reads
   it during [installation](../../plugins/infrared/skills/use-infrared/SKILL.md#preview-install).
2. Set `INFRARED_API_KEY` in the server environment.
3. In the app folder, run `npm install` and `npm run dev`. Keep the server
   on localhost. Other users on your network could spend your tokens.
4. Open the local URL. Select **Run** to start a simulation.

Use `npm run build` to check the types and build the app.
Both apps request a full job plan and use the estimate as a token limit.
These [controls](../../plugins/infrared/skills/use-infrared/references/sdk-overview.md#estimates-and-limits) are optional in your app.
