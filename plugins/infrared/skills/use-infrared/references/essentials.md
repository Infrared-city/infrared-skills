# Essentials before your first run

What every Infrared job has in common: frames, inputs, tiles, results and
cost, plus the traps we and other users fell into. None of the traps
raises an error, so they are worth a minute before you spend tokens.

## Coordinates

A frame error does not raise. The job runs, bills, and gives a plausible result in the wrong place.

| Data | Frame |
|---|---|
| `polygon`, `vegetation`, `ground_materials` | WGS84 degrees, `[lon, lat]`. Not `[lat, lon]`, not a projected CRS |
| `buildings`, `context_geometry`, `ground_geometry` | Metres, x east, y north, z up. `(0, 0)` = south-west corner of the polygon's bounding box |
| Ground result | 2-D grid, row 0 = south (flip rows for an image). Place it with `result.bounds` |
| Facade and roof result | The metre frame of your meshes. `origin` = centre of cell `(0, 0)`, not a corner |

Read [geospatial-crs](geospatial-crs.md) before a job, [grid-conventions](interpretation/grid-conventions.md) before a result.

## Inputs: your data first
- Your own buildings, trees, ground and installations are the main path ([byo-inputs](byo-inputs.md)). Ask what the user has
  (BIM, Rhino, IFC, GeoJSON). Public data (Overture, city data) is a fallback. Its source and heights vary: say so. Getting data and shaping it for the SDK are two separate jobs: read [shaping-data](shaping-data.md) first.
- Sensors: ground, facades and roofs, or own points ([09](analyses/09-facade-terrain.md)). Terrain and far
  shade (1.3: far buildings shade each tile by default, `far_context="height"` up to 2,500 m, `context_reach_m` 600 m; 1.0: 128 m): [11](analyses/11-terrain-and-context.md). Time: [03](03-time-period.md).
- Weather (UTCI, comfort statistics, solar radiation): time window, then station or EPW rows, then `from_weatherfile_payload` (Python); TypeScript puts `latitude`, `longitude`, `dateFilters` and `weatherData` in the input. See [07](analyses/07-thermal-comfort-utci.md).

## Area runs and results
The SDK cuts the area into 512 m tiles, uploads the geometry once, sends one job for each tile and
analysis, polls, and merges. A failed tile raises (no map with holes); server-failed jobs are refunded automatically. A repeat of the same request while its jobs are still kept on the server is not billed again. There is no result cache: a new run later is billed in full ([saved-city](saved-city.md)).
- Always read values with the helper: `result.physical_grid()` (Python), `areaGridValuesF32(result)` (TypeScript). Never read the raw array: its stored type differs by analysis. NaN means no value. A facade at 0.0 is real. Ground cells under buildings can be 0.0: mask them with the footprints before a mean or a minimum.
- Use a fixed colour scale for each analysis: [rendering-results-well](recipes/rendering-results-well.md). Legend: a ramp (numbers) or classes (pedestrian wind comfort). Read [saved-city](saved-city.md#the-legend-ramp-or-classes) before you colour a layer.
- Cost: preview first. It sends no job and costs no token (it reads the public price list over the network). 1.0: price from `would_bill_jobs`. 1.3: the price is fast by default; pass `exact=True` (`exact: true`) for the bill and set `max_tokens` (`maxTokens`) to about 1.2 x the exact price. API key: <https://platform.infrared.city/dashboard?tab=subscription>. One job is one tile for one analysis.


## Battle scars (none of these raise an error)
- A frame error (see Coordinates): lat/lon swapped, Y-up, centimetres, origin not at the south-west corner. An open mesh. Overlapping solids: facades at 0 ([geometry-pitfalls](geometry-pitfalls.md)).
- Weather left out of a thermal or solar request: billed, then fails. Use `from_weatherfile_payload`. No `ground_geometry` means a flat plane. Terrain in `buildings` gives a shattered mesh.
- Night hours in a `direct-sun-hours` window count as sun. On 1.0, shade beyond 128 m past a tile is missing. A bare UTCI request (no `ground_materials`, `vegetation`, terrain) gives flat one-colour maps. Use the rich call in [07](analyses/07-thermal-comfort-utci.md). A UTCI window may include dark hours: `advanced` models the afterglow after sunset.
- 1.3: UTCI `physics` defaults to `advanced` in Python and TypeScript (Python `physics=None` opts out to `standard`); on 1.0 set it. `advanced-wind` costs several times more per tile. Wind speed and PWC blend overlapping tiles by default; on 1.0 pass `strategy="directional_blend"` for wind speed, or tiles show seams. A flat 100 % statistic says nothing: see [08](analyses/08-thermal-comfort-statistics.md).
- Saved city (1.3): an edit with no `variant` changes `live`, and a repeated edit call applies the edits two times ([saved-city](saved-city.md)).
- Interior entities must be nested. `preview_area` without `payload=` prices the wind grid. Read `result.warnings` on every run ([warnings-and-refusals](warnings-and-refusals.md)).
