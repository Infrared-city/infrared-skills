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
  shade are in [11](analyses/11-terrain-and-context.md). See [03](03-time-period.md) for time.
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
- **Cost**. Use `preview_area` or `previewArea` with the same inputs.
  The fast price is an estimate. Use `exact=True` (`exact: true`) for a
  plan and `max_tokens` (`maxTokens`) for the limit on first sends.
  Check the [account ledger](https://platform.infrared.city/dashboard?tab=subscription) for charges.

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
- Ground maps need terrain for automatic shade from distant buildings.
- A flat 100 % comfort statistic says nothing about the place ([08](analyses/08-thermal-comfort-statistics.md)).
- `preview_area` without `payload=` prices the wind grid, not your analysis.

**These are billed and then fail, or surprise you later:**
- A thermal or solar request without weather is billed and then fails.
  Python's `from_weatherfile_payload` avoids it.
- Check the [saved variant](saved-city.md) before you repeat an edit.
  You can move a building twice.
- Interior entities must be nested (rooms inside buildings).
- Check the price again if you select `advanced-wind`.

Read `result.warnings` after every run ([warnings-and-refusals](warnings-and-refusals.md)).
