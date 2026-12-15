# Map grid: sky view factor on a map

MapLibre (light basemap) + deck.gl `BitmapLayer`. Draw an area or use the default
one in central Vienna. The panel shows the tile count and token estimate before you run.
Press **Run** to get the sky view factor of each 1 m ground cell.

![Sky view factor over central Vienna](screenshot.png)

## Run it

Follow the [browser app setup](../README.md#run-a-browser-app).

## Files

| File | What it does |
|---|---|
| `src/main.ts` | Core start, client, map, draw tool, preview, Run. |
| `src/grid-image.ts` | `areaGridValuesF32` → coloured canvas. Flips the rows (row 0 = south). |
| `src/ramp.ts` | A viridis ramp and the HTML legend. |
| `vite.config.ts` | Dev server + the proxy from `../cloudflare-proxy/src/proxy.ts`. |

See [Draw a ground grid](../../../plugins/infrared/skills/use-infrared/references/typescript/map-grid.md)
for the grid orientation, legend and other analyses.
