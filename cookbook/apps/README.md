# App recipes

Small web apps that use the [Infrared SDK](https://infrared.city/docs/sdk/).

| App | What it shows |
|---|---|
| [`map-grid/`](map-grid/) | MapLibre + deck.gl. Draw an area, check the estimate, press Run, see the ground grid with a legend. |
| [`facades-3d/`](facades-3d/) | three.js. Solar radiation on facades and roofs, one colour per cell, value on hover. |
| [`cloudflare-proxy/`](cloudflare-proxy/) | Server setup. A Cloudflare Worker holds the API key and serves the app. |
| [`python-fastapi/`](python-fastapi/) | Python service for previews, runs and maps. |

## Run a browser app

Keep the three TypeScript folders together. Both apps use the
[proxy](cloudflare-proxy/README.md#what-the-worker-does).

1. Set `GITHUB_TOKEN` with package read access. The local `.npmrc` reads
   it during [installation](../../plugins/infrared/skills/use-infrared/references/install.md#typescript).
2. Set `INFRARED_API_KEY` in the server environment.
3. In the app folder, run `npm install` and `npm run dev`. Keep the server
   on localhost. Other users on your network could spend your tokens.
4. Open the local URL. Check the estimate before you press **Run**.

Use `npm run build` to check the types and build the app.
