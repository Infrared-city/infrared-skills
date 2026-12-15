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

The SDK cuts the area into tiles (512 m for most analyses; wind and
pedestrian wind comfort step more finely, so they make more jobs), uploads
the geometry once, sends the jobs, polls, and merges. A failed tile raises,
so you never get a map with holes; server-failed jobs are refunded. When a
repeat run is billed again and when it is reused is explained in
[saved-city](saved-city.md).

- **Never read the raw array.** Its stored type changes per analysis
  and gives plausible wrong numbers. Use `result.physical_grid()` in Python
  or `areaGridValuesF32(result)` in TypeScript. NaN means no value.
  A facade at 0.0 is a real value. Ground cells under buildings can be 0.0,
  so mask them with the footprints before a mean or a minimum.
- **Colour:** a fixed scale per analysis keeps maps comparable
  ([rendering-results-well](recipes/rendering-results-well.md)). Legends
  are a ramp (numbers) or classes (pedestrian wind comfort); see
  [saved-city](saved-city.md#the-legend-ramp-or-classes).
- **Cost:** the preview sends no job and costs no token. It gives the jobs
  and the price for exactly these inputs; facade runs and wind analyses
  count jobs differently from plain ground maps, so trust the preview over
  a rule of thumb. 1.0: `would_bill_jobs`. 1.3: pass `exact=True`
  (`exact: true`) for the bill and set `max_tokens` (`maxTokens`) near
  1.2 x that price. Key and tokens: <https://platform.infrared.city/dashboard?tab=subscription>.

## Battle scars

**These still run and bill, but the result is wrong:**
- A frame error: lat and lon swapped, Y-up meshes, centimetres, or the
  origin not at the south-west corner ([geospatial-crs](geospatial-crs.md)).
- Open meshes, or overlapping solids that leave facades at 0
  ([geometry-pitfalls](geometry-pitfalls.md)). Terrain put in `buildings`
  comes back as a shattered mesh; no `ground_geometry` means a flat plane.
- Night hours inside a `direct-sun-hours` window count as sun.
- A bare UTCI request (no `ground_materials`, `vegetation` or terrain)
  gives a flat one-colour map. The full call is in [07](analyses/07-thermal-comfort-utci.md).
  A UTCI window can include evening hours: `advanced` physics models the
  warm afterglow after sunset.
- On 1.0, shade from beyond 128 m past a tile is missing, and wind speed
  needs `strategy="directional_blend"` or tiles show seams. 1.3 blends by
  default.
- A flat 100 % comfort statistic says nothing about the place ([08](analyses/08-thermal-comfort-statistics.md)).
- `preview_area` without `payload=` prices the wind grid, not your analysis.

**These are billed and then fail, or surprise you later:**
- A thermal or solar request without weather is billed and then fails.
  Python's `from_weatherfile_payload` avoids it.
- Name a `variant` for each [saved-city](saved-city.md) edit. Defaults
  changed between builds. Repeating an in-place move can move a building twice.
- Interior entities must be nested (rooms inside buildings).
- `advanced-wind` physics costs about 5 times as much per job; the preview
  shows by how much.

Read `result.warnings` after every run ([warnings-and-refusals](warnings-and-refusals.md)).
