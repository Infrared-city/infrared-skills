# Terrain and far context

Terrain goes in `ground_geometry` on the request. Far objects that only cast shade go in
`context_geometry`. Call code: [../python/surfaces-and-sensors.md](../python/surfaces-and-sensors.md).

## The SDK does not fetch terrain

There is no terrain service. Omit `ground_geometry` and the ground is a flat plane at z = 0.
There is no error, and the result looks normal. Bring your own terrain every time.

`terrain` is one flat mesh `{coordinates, indices}` in metres on the same frame and z datum as your
buildings. Make a mesh from a height grid first (see the helper in the Python page). A GeoTIFF
needs your own reader (`rasterio`) and a re-projection to the metre grid. The mesh must cover the
whole polygon. A building beyond the edge is placed at the edge height.

A BIM terrain solid is closed. `ground_geometry` wants the top surface only. Keep the up-facing
triangles (normal z above 0.5) and drop the bottom cap and the skirt.

In SDK 1.3, when `terrain_alignment` is unset and `ground_geometry` is given, the SDK samples your
buildings: z = 0 scenes are auto-seated onto terrain before any job (towers keep podiums, roof
installations follow roofs, ground installations and trees go onto terrain); already-seated scenes
stay as-is; mixed scenes emit `TERRAIN_ALIGNMENT_UNCLEAR`. On wind models, `terrain_alignment` has
no effect (raised buildings move to z = 0 with `WIND_GEOMETRY_MOVED_TO_GROUND`). For UTCI and TCS
give the terrain with `physics="advanced"`: a thermal run on flat ground gives flat maps.
On SDK 1.0.0 there is no auto-seating: set `terrain_alignment="auto-align"` yourself on the request
that `from_weatherfile_payload` returns. The 1.0 base payload refuses it ([07](07-thermal-comfort-utci.md)).

Which analyses take it: the four solar analyses and UTCI and TCS. Wind and PWC take no `ground_geometry`.

## `terrain_alignment`

| Mode | What happens | Use when |
|---|---|---|
| unset (SDK 1.3) | Auto-detects: seats z = 0 scenes on terrain (with roof/ground installations and trees), leaves seated scenes as-is, warns on mixed scenes | Default in SDK 1.3 |
| `"as-is"` | Trusts your geometry. No seating, no check | Your model already sits on its terrain and you want no auto-seating |
| `"auto-align"` | Seats every solid on the local ground, with a 0.5 m skirt | Buildings at z = 0 on a real terrain (required explicitly on SDK 1.0) |
| `"assume-aligned"` | Checks only. A base outside terrain -1.5 to +1.0 m refuses the job (422, with the offenders) | You want a mismatch to fail loud |

No mode moves the sensors: with terrain, the grid always drapes onto it. The modes change what happens to the solids.
Do not compare modes by their mean: a small change of the mean can hide large changes on many
facades. Compare per surface.

## Results on the ground, with terrain

Run a plain grid analysis with `ground_geometry`. The 1 m grid drapes onto the relief
(z = terrain + 1.5 m). The terrain shades the sun.

- `physical_grid()` is a flat raster with no z. To draw it on the terrain, re-sample your own
  terrain at each cell centre ([../recipes/rendering-results-well.md](../recipes/rendering-results-well.md)).
- Row 0 is south, column 0 is west, pitch 1 m.
- Cells under a building footprint are `0.0` on this path, not NaN. NaN means outside the polygon
  or off the terrain. Mask the footprints with your own polygons before a shadow statistic.

## Far shade and `context_reach_m`

SDK 1.3, for sun hours, solar radiation, sky view, daylight availability and thermal comfort:

- **Automatic far shade (`far_context="height"`, the default):** a far building in `buildings` shades
  the tile through a low-detail copy, when it is tall enough for its distance (at most 2,500 m).
  `far_context="off"` gives the 1.0 result.
- **Custom `context_geometry`:** for a hill or a building that is not in `buildings`. It shades the
  tile up to `context_reach_m` / `contextReachM`, default **600 m** (`None`/`null` sends all);
  `context_buffer_m` defaults to **10 m**. A context mesh over about 50,000 triangles warns; the
  per-tile cap is **250,000 triangles**.
- **An object inside the analysed tile goes in as a building, not as context.** The tile and its
  margin (the detail zone) get no context, because context there would double the detailed buildings.
  The SDK leaves out the `context_geometry` triangles in that zone: they give no shade, and the run
  warns `CONTEXT_IN_DETAIL_ZONE`. Give a near hill or ridge as a building or as terrain.

SDK 1.0: a tile reads geometry only 128 m past its edge. An object farther away gives no shade and
no error, also `context_geometry`.

`terrain_context_margin_m` on `run_area` widens the terrain slice for valley and escarpment sites;
the payload grows with the square of the reach.

Advice: give far geometry as sparse, low-poly blocks and hills. Each mesh uploads once for every
tile that holds it.
