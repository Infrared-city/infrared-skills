# Build a small demonstration

Choose one question and one site. For example, show how much sky a
pedestrian can see from a courtyard. This needs only a site model.

| What the reader needs | Starting point |
|---|---|
| A figure for a study | [Python quick start](../python/quickstart.md) |
| A map with a site picker | [Browser map](../typescript/map-grid.md) |
| Values on walls and roofs | [3D viewer](../typescript/facades-3d.md) |
| A map inside a CAD model | [SketchUp](../platforms/sketchup-plugin.md) |
| A service for several clients | [FastAPI](python-fastapi-app.md) |

## Show the first map

1. Choose a model you can share. Label its source and location.
2. Check the price with preview. Save the first result and its bounds.
3. Load that result as a labelled example. A visitor can inspect it
   without starting a job. Keep the key on the server behind a
   [proxy](../typescript/cloudflare-proxy.md).
4. When a visitor changes the inputs, show the new preview and wait
   for Run. Show progress and replace the example when the run finishes.
5. Keep the same [colour scale and unit](rendering-results-well.md)
   for each variant. Check the result against the site outline.

For a Python interface, keep one client for the process. Use
`on_progress` to update the display and `physical_grid()` for values.
See [responsive apps](../building-fast-apps.md) and
[storage for multiple users](persistence-and-users.md).
