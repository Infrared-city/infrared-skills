# Before you run

Read this page before the first job. Each item here is a trap that does not raise an error:
the job runs, bills and gives a plausible result that is wrong.

## Coordinates (mandatory)

| Data | Frame |
|---|---|
| `polygon`, `vegetation`, `ground_materials` | WGS84 degrees, `[lon, lat]`. Not `[lat, lon]`, not a projected CRS |
| `buildings`, `context_geometry`, `ground_geometry` | Metres, x east, y north, z up. `(0, 0)` = south-west corner of the polygon's bounding box |
| Ground result | 2-D grid, row 0 = south (flip rows for an image). Place it with `result.bounds` |
| Facade and roof result | The metre frame of your meshes. `origin` = centre of cell `(0, 0)`, not a corner |

Details: [geospatial-crs](geospatial-crs.md) before a job, [grid-conventions](interpretation/grid-conventions.md) before a result.

## Inputs: your data first

- Your own buildings, trees and ground are the main path ([byo-inputs](byo-inputs.md)). Ask what the user
  has (BIM, Rhino, IFC, GeoJSON). Public data (Overture, city data) is a fallback. Its source and heights
  vary: say so. To get data and to shape it for the SDK are two jobs: read [shaping-data](shaping-data.md).
- Give the buildings around your area too. Tall far buildings in `buildings` shade each tile
  (up to 2,500 m). A hill or a building that is not in `buildings` goes in `context_geometry`
  ([11](analyses/11-terrain-and-context.md)).

## Area runs, cost and results

- The SDK cuts the area into 512 m tiles, uploads the geometry once, sends one job for each tile and
  analysis, polls and merges. A failed tile raises (no map with holes).
- Price first: `preview_area(polygon, payload=request)` gives a fast price; `exact=True` plans the
  real jobs. Set `max_tokens` to stop a run that costs more.
- A repeat of the same request is free while the server keeps its jobs (24 hours; for pedestrian wind
  comfort and UTCI with `advanced-wind`, only inside the same 12-hour window, 00-12 or 12-24 UTC).
  There is no result cache after that: a new run is billed in full.
- Read values with the helper: `result.physical_grid()` (Python), `areaGridValuesF32(result)`
  (TypeScript). Never read the raw array: its stored type differs by analysis. NaN means no value.
  A facade at 0.0 is real. Ground cells under buildings can be 0.0: mask them before a mean.
- Use a fixed colour scale for each analysis: [rendering-results-well](recipes/rendering-results-well.md).

## Silent traps

- A frame error: lat/lon swapped, Y-up, centimetres, origin not at the south-west corner.
- An open mesh. Overlapping solids give facades at 0 ([geometry-pitfalls](geometry-pitfalls.md)).
- Weather left out of a thermal or solar request: billed, then fails. Use `from_weatherfile_payload`.
- No `ground_geometry` means a flat plane. Terrain in `buildings` gives a shattered mesh.
- Night hours in a `direct-sun-hours` window count as sun.
- A bare UTCI request (no ground materials, trees or terrain) gives flat one-colour maps. Use the rich
  call in [07](analyses/07-thermal-comfort-utci.md). A UTCI window can include dark hours.
- Interior entities must be nested ([10](analyses/10-interior-daylight-factor.md)).
- `preview_area` without `payload=` prices the wind grid.
- Wind speed: always merge with `strategy="directional_blend"`, or tiles show seams.
