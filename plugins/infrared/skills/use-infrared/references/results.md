# Read and draw results

Build the geometry once. Keep the values and validity mask for each run or layer.
When a user changes the period or scenario, load the matching values and apply
the colour ramp at draw time. Reuse geometry only if the layouts match.
Rebuilding geometry with new colours for each run slows the viewer.

A ground or facade cell has one value per measure for the run window.
There is no hourly series per cell. To show another hour, select a layer or
run for that hour. A wall group can have a daily profile. A room can have
an hourly heat-wave profile.

## Contents

- [Ground grids](#ground-grids) · [Masks and zeros](#masks-and-zeros) · [Legends and colour scales](#legends-and-colour-scales)
- [Facades and roofs](#facades-and-roofs) · [Render buffers](#render-buffers) · [Rooms and points](#rooms-and-points)
- [Browser viewers](#browser-viewers) · [Saved tiles](#saved-value-tiles) · [Export](#export) · [Compare designs](#compare-designs)

## Ground grids

An area run returns one merged `AreaResult`. Python `merged_grid` has
shape `[rows, cols]`. In TypeScript keep `mergedGrid`, `valueDtype`,
`gridShape`, `valid` and `bounds` together. The stored numbers can be codes.
Use the readers below. Check `areaGridHasValue(result, cell)` in TypeScript.
Keep `safety` and `pv_yield` (`pvYield`) with the result when present.

| | Python | TypeScript |
|---|---|---|
| Ground grid | `result.physical_grid()` (float64, NaN = no value; `dtype=np.float32` halves memory) | `areaGridValuesF32(result)` (Float32Array) |
| Facade or roof cells | `result.columns.physical_values()` | `surfaceValuesF32(columns)` |
| Render buffers | `result.columns.render_buffers()` | `surfaceRenderBuffers(columns)` |
| Legend range | `result.min_legend`, `result.max_legend` | `result.minLegend`, `result.maxLegend` |

For wind comfort, read [class names](analyses/wind.md#pedestrian-wind-comfort) from `result.legend`.
There is no numeric legend range. Check [units](../SKILL.md#simulations)
before you plot a result.

| Property | Value |
|---|---|
| Cell pitch | 1 m by 1 m |
| One tile | 512 m. A larger area is tiled |
| Outside the polygon, or off the terrain | NaN. This is "no data", not "cold" or "dark" |
| Under a building footprint, on a terrain-draped run | Can be 0.0. Mask the footprint before you measure ground values. |
| Row 0 | South edge of the grid |
| Column 0 | West edge of the grid |
| North up | `origin="lower"` in matplotlib, unflipped in Plotly |
| Extent | `result.bounds` = (west, south, east, north) of the real grid |

Keep the whole image when you use `result.bounds`. The grid can extend
past the polygon. For a north-up image in Leaflet, Canvas or MapLibre,
reverse the rows once. XYZ tiles already start in the north.

## Masks and zeros

Exclude footprints and missing cells from ground statistics. For a mesh,
project its triangles onto the horizontal plane. Use their union as
the footprint. Supply a Boolean `footprints` array on the same grid.

Intersect the study mask with valid cells outside all footprints.
Check for an empty selection before you compute a mean, minimum or
share above a threshold. Keep missing ground cells transparent.
See the [Python examples](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook/scripts/README.md#draw-ground-results) for class colours, changes, GeoTIFF and terrain.
For terrain, sample the source mesh under the grid centres in site metres.
The raster contains no z. Draw it slightly above the relief. Inspect
a known building in plan and the slope in section.

## Legends and colour scales

Use `legend_range`, `shared_legend_range` and `registry_fixed_range`
or `legendRange`, `sharedLegendRange` and `registryFixedRange`.
Choose `exact` for the measured limits, `trimmed` for the 2nd and 98th
percentiles or `fixed` for supplied finite limits with min below max.
For a flat field, show one colour. Avoid division by zero.
For a [saved layer](saved-city.md#read-the-legend), use `facts.legend`.

Use a sequential ramp such as viridis for continuous data.
Show the measure, units, endpoints and midpoint. Keep the scale fixed
when a reader filters or compares maps. Use one scale for walls and
roofs. Label a wall-only scale if you isolate walls.
For wind comfort, assign one swatch per **name** from each result's
legend. Always use nearest or closest sampling for class colours.
Never average or interpolate class codes.

| Measure | Suggested display scale |
|---|---|
| Wind speed | 0 to 20 m/s. The upper end is open. Use the last colour above 20 and label it `> 20 m/s`. |
| UTCI | Use the shared range for the study in °C. |
| Sky view, daylight availability, comfort statistics | 0 to 100% |
| Direct sun hours | 0 to the number of selected daylight hours |
| Solar radiation | Choose one range for the study period in kWh/m². |

The display scale does not limit the input wind speed. See
[wind inputs](analyses/wind.md#wind-speed).
For a [difference map](#compare-designs), use a separate
scale with zero at the centre.

## Facades and roofs

A surface run gives a `SurfaceAnalysisResult`. Its `columns` hold every surface in rows
(`S` surfaces), and all cells in one value array:

| Field | Meaning |
|---|---|
| `result.columns.ids` | Surface IDs: `"<your-building-id>/<surface-index>"`. They map back to your elements |
| `origin` (S, 3) | **Centre of cell (0, 0)** in the frame that you submitted, in metres |
| `u_axis`, `v_axis` (S, 3) | Unit vectors in the surface plane |
| `grid_size`, `nu`, `nv` | Cell size and cell counts |
| `cell_offsets` (S+1) | Surface `i` owns `values[cell_offsets[i]:cell_offsets[i+1]]`, row-major in v (`j * nu + i`) |
| `values`, `physical_values()` | Stored values, and real values. NaN = no value |
| `mean`, `peak`, `area` | Roll-ups for each surface |
| `cell_area` | Fraction of each cell inside the surface, 0 to 1 (not m2) |

Cell centre: `origin + u_axis * (i * grid_size) + v_axis * (j * grid_size)`.
The cell corners are the centre `+/- 0.5 * grid_size` along each axis.
Reading `origin` as a corner puts every surface half a cell off, about 1.4 m diagonal at the
default 2 m grid. The error is uniform, so it looks fine.

In TypeScript, get the ID with `surfaceId(columns, row)`. The `ids` string
holds all IDs together. Read values with `surfaceValuesF32(columns)` and
check each cell with `surfaceHasValue(columns, cell)`.
The legacy `vertexValues` requires removed cell triangles and throws on current results.
When a flow mixes result types, check `SurfaceAnalysisResult` or the
TypeScript `surface-columns` kind before reading columns.

Take the building ID before the last slash. Use `result.building_aggregates`
or `result.aggregates["buildings"]` for area, mean and peak per building.
These values can drive element colours, rankings and dashboards.

The outward unit normal is `u_axis × v_axis`. Calculate its compass bearing
with `degrees(atan2(n[0], n[1])) % 360`. North is 0°, east 90°, south 180°
and west 270°. A facade has `abs(n_z) <= 0.5`. The z component of `v_axis`
alone can give the wrong class. Check a summer sun-hours map by facing.
In the northern hemisphere expect more sun on an unobstructed south wall than on a north wall.

Keep valid zeros in party walls and light wells. State whether a mean includes
them. Inspect zero sun hours and zero sky view in 3D from the user's side.
Look for [overlapping solids](inputs.md#buildings-and-mesh-checks) and missing openings.
A culled cell has no value. Paint missing facade cells opaque neutral grey.
A transparent gap can reveal an inner face with a valid zero.
On roofs or ground, you can discard missing cells over other valid readings.

## Render buffers

`columns.render_buffers()` (TypeScript: `surfaceRenderBuffers(columns)`) gives a few flat arrays
for deck.gl, three.js or WebGL: outline triangles in cell units, `frames`, `dims`, one value for each
cell, a validity mask and an `anchor` for the model transform.
Python returns `value_min`, `value_max` and `any_valid`. The
`SurfaceRenderBuffers.from_kernel` class method builds this result.
TypeScript returns `valueMin`, `valueMax` and `anyValid`. If no cell is
valid, both limits are zero.
The shader finds the cell from the outline point. No mesh for each cell.

- Check the **validity mask**. Zero can be a real value.
- Draw both faces of every frame.
- In TypeScript, treat `buffers.outline` and `buffers.outlineOffsets` as read-only. Without a separate layout they are the arrays from `columns`. Copy them with `.slice()` before you edit them or transfer them to a worker.
- Save any layout bytes before you call `layout.free()` on each TypeScript `FacadeLayout`. Use a `finally` block to release the WebAssembly memory.
- Keep one run to one site so the corners stay accurate.
- Save the layout (frames and outline) once for each geometry (`FacadeLayout.to_bytes`) and the values
  for each run (`columns.to_bytes`). Rejoin with `attach_values`, which refuses a mismatch.
- To keep the layout of a run you merge, ask the merge: `mergeSurfaceAreaJobs(schedule, { facadeLayout: true })` gives `facadeLayoutParts` (Python `merge_area_jobs(schedule, facade_layout=True)` gives `facade_layout_parts`). Open a part with `FacadeLayout.fromBytes` (Python `FacadeLayout.from_bytes`). A merge without every capture gives no parts.
- Free memory: `client.forget_schedule(schedule)` for a schedule you will not merge.

For each frame read `corner`, `u_step` and `v_step` from `frames`.
Read `nu`, `nv` and `start` from `dims`. The outline offsets delimit
triangles. Each vertex has cell coordinates `(s, t)`.
Place it at `anchor + corner + s * u_step + t * v_step`.
Keep the double-precision anchor in the model transform.
Clamp `floor(s)` and `floor(t)` to the column and row ranges.
Read cell `start + row * nu + column`. Test its validity bit before
you apply the legend. Draw one mesh of outline triangles. An outline
triangle can cover many cells, so vertex colours alone lose detail.

### Textures

A surface quad starts at `origin - (u + v) * grid_size / 2` and ends at
`origin + u * (nu - 0.5) * grid_size + v * (nv - 0.5) * grid_size`.
Pack surfaces into an atlas. Use separate channels for value and validity.
For a custom two-channel texture, store the value in R and a validity
flag in G. Skip the value if G is zero. A valid zero has G = 1.
For saved tiles, use the [tile encoding](#saved-value-tiles) instead.
Clip to the outline, repeat the edge texels in a one-texel border and
sample the nearest cell. Keep the original values for picks and export.

### Picking and sampling

Decode once. Use barycentric coordinates on a hit triangle to recover
`(s, t)` and use the same cell rule as the shader. Find the surface by
binary search in the cell offsets. For a known 3D point, find the nearest
plane within a tolerance and the cell under the point. Check both surface
IDs at an edge. See the [sampling example](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook/apps/facades-3d#sample-values).

## Rooms and points

For custom outdoor points, pair `output` with the original points in order.
For indoor daylight, keep the n × 3 sensor positions in metres from the
origin, daylight factor in percent, room IDs and room tables.
For energy, read annual and monthly heating and cooling in kWh by zone
and building. Distinguish totals from kWh/m². Hourly room values come
only from `heat_wave.hourly` or `heatWave.hourly` when present.
See [interior results](analyses/interior.md).

## Browser viewers

For a local model with z up, set `camera.up.set(0, 0, 1)` before you
create `OrbitControls`. Set `polygonOffset` on the context material to
draw it behind the results. This prevents flicker on coincident faces.

In a three.js GLSL3 `ShaderMaterial`, declare `out vec4 fragColor;` in
the fragment shader and write to it. Use `texelFetch` for exact cell reads.
A float32 attribute can hold an integer cell index exactly through 2²⁴
(16,777,216). Split larger meshes into blocks with local indices or use
integer attributes. One mesh with 217,083 cells on 10,031 surfaces
took 2.7 s to draw.

### Saved value tiles

Start with the [variant and layer](saved-city.md#build-your-own-viewer).
The store holds values. Apply the legend in the viewer.

**Ground in MapLibre**

1. In an `addProtocol` handler, open each PMTiles archive in the ground index. Select the archive whose header covers the requested zoom. Call `getZxy(z, x, y)`.
2. Decode the lossless WebP without colour conversion or alpha premultiplication. Read R and G as bytes. For `value_u16_webp`, use `code = 256 * R + G` (65535 means no data). For `value_u8_webp`, use R (255 means no data).
3. Read `lo`, `step` and `nodata.code` from `facts.values`. Make missing pixels transparent. For each valid pixel, use `value = lo + step * code`. Apply [the legend](saved-city.md#read-the-legend) and return a PNG. Set `raster-resampling` to `nearest`.

For deck.gl use `BitmapLayer` for one image or `TileLayer` for tiles.
Use nearest sampling. A `PMTilesOverlay` can display a map on 3D Tiles.
It needs the same decode and colour steps for these value tiles.

**Facades in three.js**

1. Open the 3D Tiles 1.1 tileset with `TilesRenderer` from `3d-tiles-renderer`. Register `new GLTFExtensionsPlugin({ meshoptDecoder: MeshoptDecoder })` for the compressed GLB meshes.
2. On `load-model`, read each mesh's `userData.structuralMetadata.textures`. Use the `EXT_structural_metadata` property texture indices for the value and mask. Use nearest sampling, no colour conversion and no mipmaps.
3. In the shader, check `no_value` and the missing code. For raw PNG bytes, use R for 8 bits or `256 * R + G` for 16 bits. Apply the same scale and legend as for ground. If a reader returns the physical `value`, do not scale it again.

CesiumJS can use a `CustomShader` on the metadata. It needs a separate
PMTiles reader. For deck.gl, use `Tile3DLayer` with a decoder for the
value texture. See [browser setup](architecture-patterns.md#browser-drawing).

## Export

For an area result, use `result.to_geotiff("result.tif")` or
`await areaResultToGeoTiff(result, { path: "result.tif" })`.
For [saved layers](saved-city.md#read-and-export), use the project export.

If you need to write a custom raster, flip the rows for north-up output.

For a custom GeoTIFF install rasterio. Write float32 with NaN for missing
cells in EPSG:4326. Use `from_bounds` with the grid bounds and dimensions.
Reproject the file to the local projected CRS for a metric raster.
For PNG, reverse the south-first rows once. Use `client.weather.gen_grid_image`
or `renderGridPng`. Supply the criterion for wind comfort and subtype for
comfort statistics. See [Python](python/reference.md#results-and-export)
and [TypeScript](typescript/reference.md#results-and-export).

## Compare designs

![Subtract baseline A from variant B](images/ab-compare.svg)

1. Keep a [baseline and a named change](inputs.md#design-variants). Read both warning lists.
2. Draw the maps on one scale. Overlay footprints. Check bounds, grid shape, units, period and sensor positions. Stop if the maps do not align.
3. For ground, use the common valid cells inside the study area. Exclude the union of **both** designs' footprints. Report the area of that mask.
4. Subtract baseline A from variant B. For UTCI, negative kelvin values indicate cooling. Use a two-colour scale centred on zero with equal limits in both directions. Report a flat zero field as no change.
5. For wind comfort, compare area shares by class name. For roof irradiation, weight finite means by positive surface area. Inspect missing areas first. Group walls by bearing. Use [panel yield](analyses/sun-and-solar.md#solar-radiation) for panel kWh.
6. For cell statistics, full cell areas reproduce SDK aggregates. To measure actual wall coverage, multiply by `cell_area` (`cellArea`). This matters on small faces. Use the same weights for the mean and percentiles.
7. Include maps, source data, period, units, assumptions, limits and the effect across the selected area.
