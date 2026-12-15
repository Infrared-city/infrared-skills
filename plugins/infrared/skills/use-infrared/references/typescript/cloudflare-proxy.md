# Production: keep the API key in a proxy (Cloudflare Worker)

Keep `INFRARED_API_KEY` on the server. A browser user can read the app
bundle and `VITE_*` variables. Start with the
[cookbook proxy app](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook/apps/cloudflare-proxy)
and its [map client](map-grid.md). Use the same proxy during development.

## Protect the token budget

Show the estimate before you accept a run. The default endpoint
is production. Set `INFRARED_BASE_URL` only if Infrared gave you another endpoint.

On a Node server, give the handler a verified session or `null`.
The site and cap come from the server.

```ts
import { InfraredClient, initializeCore, areaGridValuesF32, type Polygon,
         type AreaBuildings } from "@infrared-city/infrared-sdk";

await initializeCore();
const client = new InfraredClient({ apiKey: process.env.INFRARED_API_KEY });
const payload = { analysisType: "sky-view-factors" } as const;
type Site = { polygon: Polygon, buildings: AreaBuildings, maxTokens: number };
async function grid(session: { site: Site } | null) {
  if (!session) throw new Error("Sign in");
  const { polygon, buildings, maxTokens } = session.site;
  const plan = await client.previewArea(polygon, { payload, buildings, exact: true });
  if (!(plan.estimatedCostTokens <= maxTokens)) throw new Error("Check budget");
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
[Serve many users](https://infrared.city/docs/sdk/#serve-many-users).
