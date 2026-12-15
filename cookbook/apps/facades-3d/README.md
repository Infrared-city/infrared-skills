# Facades 3D: solar radiation on facades and roofs

three.js viewer. It runs solar radiation (June to August) with
`analysisSurfaces: "all"` and draws every facade and roof cell in its own colour.
Move the pointer over a wall to see the value of that cell.

![Solar radiation on facades and roofs in central Vienna](screenshot.png)

## Run it

Follow the [browser app setup](../README.md#run-a-browser-app).
Change the site with `?lon=..&lat=..` in the URL. Check the sensor count
and estimate before you run the analysis.

## Files

See [Draw facades in three.js](../../../plugins/infrared/skills/use-infrared/references/typescript/facades-3d.md)
for the scene, colours and sensor positions.

| File | What it does |
|---|---|
| `src/main.ts` | Core start, client, buildings and weather, preview, Run, hover. |
| `src/surface-mesh.ts` | Render buffers → three.js mesh + shader. Also `cellIndex`, `cellIsValid`. |
| `src/sample.ts` | Pick a cell, sample at 3D points, stats per building or surface, CSV/JSON export ([guide](../../../plugins/infrared/skills/use-infrared/references/typescript/facades-sampling.md)). |
| `src/context-mesh.ts` | All buildings as one grey mesh. |
| `src/ramp.ts` | A colour ramp and the HTML legend. |
