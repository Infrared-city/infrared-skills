# Prepare site inputs

## Contents

- [Data sources](#data-sources) · [Browser uploads](#platform-browser-uploads) · [Which analysis uses which layer](#which-analysis-uses-which-layer) · [Coordinates and CRS](#coordinates-and-crs)
- [Buildings and mesh checks](#buildings-and-mesh-checks) · [Trees](#trees) · [Ground materials](#ground-materials)
- [Installations](#installations) · [Terrain and far context](#terrain-and-far-context) · [LiDAR](#lidar)
- [Sensors](#sensors) · [Weather and time periods](#weather-and-time-periods) · [Design variants](#design-variants)

## Data sources

Start with the model the user has, such as BIM, Rhino, IFC or GeoJSON. Use public buildings, trees and ground from Overture or city data to fill gaps. Keep the original object IDs. Record the source, estimated heights and any assumptions about rooms, slabs or location. Separate data collection from conversion. Map each real object to its SDK layer. Check the [result format](results.md) before you choose how to store or display it.

Public data can extend to tile edges. A ground polygon can include z. Check tree sizes. To use measured values in a saved city, set `height` and `crownDiameter` in the trees layer. In an [edit](saved-city.md#edit-a-design), use `height_m` and `crown_m` (diameter).

In Python, install `infrared-sdk[geodata]`. For Parquet data in TypeScript, install `hyparquet` and `hyparquet-compressors`. Record whether heights come from surveys or estimates. Pass the full building result to `update` or an area run to keep its `.origin`. Combine bare maps only in the same frame. Use the keys of `.buildings` for IDs. In Python, use `.total_buildings` for the count. `len(area)` fails.

`client.buildings.get_area(polygon)` returns buildings for each whole 512 m tile.
A small polygon can thus give a large context model. The surface results
cover only buildings in the polygon. A selected building can extend past
the boundary. Match results by building ID. Keep the other buildings as context.

| Python `get_area` result | TypeScript call | Data | Count (Python / TypeScript) |
|---|---|---|---|
| `AreaBuildings` | `buildings.getBuildingsInArea` | `.buildings` (ID to mesh) | `.total_buildings` / `.totalBuildings` |
| `AreaVegetation` | `vegetation.getArea` | `.features` | `.total_trees` / `.totalTrees` |
| `AreaGroundMaterials` | `groundMaterials.getArea` | `.layers` | `.total_features` / `.totalFeatures` |

### Platform browser uploads

Use the [sample files](https://github.com/Infrared-city/infrared-skills/tree/sdk-1.3-preview/cookbook/sample-data/platform-upload#prepare-geojson) to check a browser import.

- **Buildings.** Remove `material` and `surface` from building polygons. A non-empty material tag sends a polygon to ground. The importer checks `surface` if `material` is absent. It limits heights to 3–200 m and uses 10 m if it cannot find a height.
- **Trees.** Use one GeoJSON Point per tree. The importer skips MultiPoint. Supply `height` of 1–30 m and `crownDiameter` of 1–20 m. If either is missing or out of range, the browser sets both to 8 m and 5 m. The [SDK defaults](#trees) are 6 m and 4 m.
- **OBJ.** In **Review model**, set **Units** first. A unit change restarts classification. Check the up axis, scale and groups before you apply the model.
- **Size.** Keep each file within 40 MB. A GeoJSON upload can contain up to 100,000 building polygons. The importer keeps up to 10,000 trees and 10,000 ground polygons. Check the counts after it splits MultiPolygons.
- **Site.** Check the analysis boundary against 6 km² and 128 non-empty tiles. An uploaded site can exceed the area guide and trigger a warning. A run above the tile limit fails.

## Which analysis uses which layer

Check this table before you change a design. A layer can have no effect without a warning. See the [analysis index](../SKILL.md#simulations) for the full names.

| Input | UTCI, TCS | Solar radiation | Sun hours, SVF | Daylight availability | Wind, PWC |
|---|---|---|---|---|---|
| `buildings` | Yes | Yes | Yes | Yes | Yes (clipped at 100 m) |
| facade `material` | Yes | Yes | Not read | Facade and roof sensors only | Not read |
| `roof-material` | See [physics levels](analyses/heat.md#thermal-comfort-index) | Yes | Not read | Surface sensors only | Not read |
| `vegetation` (trees) | Yes | Yes | Yes | Yes | Fixed boxes at tree positions for both models |
| `ground_materials` | Yes (albedo, `irrigated`, `soil-moisture`, `dt-max`) | Yes (reflectance) | Not read | Not read | Not read |
| `installations` (shape) | Yes, shade | Yes, shade | Yes, shade | Yes, shade | Dropped with warning (`INSTALLATIONS_NOT_SUPPORTED`) |
| installation `transmittance` | Yes | Yes | Not read (opaque) | Yes | Not read |
| installation `pv` preset | Shade like an opaque piece | Shade + `pv_yield` | Shade | Shade | Not read |
| `physics` | [Thermal levels](analyses/heat.md#thermal-comfort-index) | not a field | not a field | not a field | not a field |

| Analysis | Buildings and materials | Trees and ground | Installations | Terrain and context |
|---|---|---|---|---|
| Wall surface temperature | Wall and roof materials | Trees and ground materials | Wall shade | Thermal inputs |
| View-out | Building shapes and named targets | Trees can block views | Obstacles | Both can block views |
| Daylight factor | Rooms, windows and finishes | Trees and ground reflectance with bounces | Opaque | Shade |
| Energy balance | Rooms or building meshes, wall and roof absorptance | Area and city inputs only. Effect unverified. | Opaque | Shade |

Sun hours, daylight availability, sky view, solar radiation and thermal comfort can use terrain and distant shade. Wind uses height above local ground. It does not simulate terrain. See [sensors](#sensors) and [weather](#weather-and-time-periods) for other inputs.

## Coordinates and CRS

Use WGS84 GeoJSON (RFC 7946). Check longitude first. Small projected coordinates or swapped axes can pass validation.

| Input | Shape | Coordinates |
|---|---|---|
| `polygon` | One GeoJSON Polygon with one closed ring | WGS84 `[lon, lat]` |
| `buildings` | One mesh per ID with flat `coordinates` and triangle `indices` | Metres from the south-west corner of the polygon bounds |
| `vegetation` | One GeoJSON Point Feature per ID | WGS84 `[lon, lat]` |
| `ground_materials` | One GeoJSON FeatureCollection per material | WGS84 `[lon, lat]` |

A swapped axis or a model in centimetres can still produce a plausible map. Draw the layers together. Check x east, y north and z up. [Reproject GIS data](#convert-gis-and-cad-data) before you make the meshes. For binary geometry, each tile-local coordinate must be finite and have an absolute value below 100,000 m after conversion to float32.

- `run_area*` moves the run-frame geometry into each tile for you. Keep your vertices in the run frame.
- Own sensor points and interior geometry use their own local frame. See [sensors](#sensors) and [rooms](analyses/interior.md).

### The SDK projection

Use the SDK helpers for all site conversions. Use `polygon_origin(polygon)` in Python or `polygonOrigin(polygon)` in TypeScript. Both return the south-west corner of the run polygon’s bounding box as `(lon0, lat0)` in degrees. See the [design variants](#design-variants).

| Direction | Python | TypeScript |
|---|---|---|
| Degrees to metres | `lon_lat_to_local(origin, lon, lat)` | `lonLatToLocal(origin, lon, lat)` |
| Metres to degrees | `local_to_lon_lat(origin, x, y)` | `localToLonLat(origin, x, y)` |

For arrays, use `lon_lat_to_local_points` and `local_to_lon_lat_points` in Python. See the [Dynamo example](platforms/snippets/revit_dynamo.py).

### The frame rule

Results use the same frame as the meshes you submit.

- If you extend the polygon to the south or west, calculate the local coordinates again. The origin moves with the bounds.
- The `AreaBuildings` object from `client.buildings.get_area(...)` keeps its own frame. Pass the object itself, not `.buildings`: the SDK then places it correctly, also for a smaller run polygon.
- **Check before you measure.** Draw the result over your footprints. A constant offset does not show in the numbers.

### Negative coordinates are correct

Buildings south or west of the corner have negative x or y. The public fetch reads a margin around the polygon to include neighbours that can shade the site. The saved city keeps them. Trim the input if you only need the target area.

### Height and terrain

`z` is metres up and relative. The SDK uses no vertical datum. Only the agreement between your terrain and your buildings counts. Public buildings carry a height, not a ground elevation.

See [terrain alignment](#terrain-and-far-context) for buildings, trees and installations.

### Convert GIS and CAD data

- For Shapefile or GeoPackage, use GeoPandas `to_crs("EPSG:4326")` and Shapely `force_2d`. Select one polygon from a MultiPolygon. Check that it covers the study.
- For a bounding box or GeoTIFF, use its CRS and transform the corners with `always_xy=True`. Use a local projected CRS for metre buffers and snapping. Convert back to degrees.
- For CAD or BIM, rotate to true north. Use a survey point with known coordinates. Set a box from minimum and maximum east and north offsets. Convert model points to degrees at the anchor, then to metres at the polygon origin. Reverse both steps to draw.
- See [GIS conversion](https://github.com/Infrared-city/infrared-skills/tree/sdk-1.3-preview/cookbook/apps/python-fastapi/README.md#convert-gis-data-and-extrude-a-footprint) and the [SDK guide](https://infrared.city/docs/sdk/sdk.md).

### "My geometry is in the wrong place"

Nothing below raises an error. Work down the table.

| Symptom | Likely cause |
|---|---|
| Result over water, farmland or another country | Polygon not in WGS84, or `[lat, lon]`. Plot the outline on a known map. |
| Everything mirrored about the diagonal | `[lat, lon]` swap, or `pyproj` without `always_xy=True` |
| Trees or ground materials far from the site | Metre values given where lon/lat is expected |
| Grid and surfaces a constant few metres off the buildings | Polygon corner is not your `(0, 0)`. See the frame rule. |
| Site too bright | Check for missing distant buildings and terrain. Keep buildings with negative local coordinates. |
| Buildings float above or sink into terrain | Check the shared height reference and the alignment mode |
| Overlay squashed toward the south-west | Placed with the polygon bounds, not `result.bounds` |
| Exported GeoTIFF upside down | Check [row order](results.md#export). |

### What the SDK checks

`validate_polygon` (in `infrared_sdk.tiling.validation`, raises `PolygonValidationError`) checks only the shape: a GeoJSON `Polygon`, one ring, closed, at least 4 positions, `-180 <= lon <= 180`, `-90 <= lat <= 90`, no self-intersection. It turns a clockwise ring counter-clockwise.

It does **not** check:

- **The CRS.** A UTM easting of 400,000 is refused, but small projected values that fall inside the degree range are accepted.
- **Plausibility.** `[0, 0]` is a valid position.
- **The antimeridian.** A ring from 179 to -179 gives wrong tiles.
- **Polar sites.** Check the projection before you use it at high latitudes.

## Buildings and mesh checks

For a footprint with a positive height, use [Python extrusion](https://github.com/Infrared-city/infrared-skills/tree/sdk-1.3-preview/cookbook/apps/python-fastapi/README.md#convert-gis-data-and-extrude-a-footprint). Close one simple ring. Check crossings and repeated vertices. Triangulate concave roofs and floors with constrained Delaunay triangles. Face the roof up, the floor down and walls out. Use two triangles per wall edge. For holes or multiple footprints, use the [cookbook helper](https://github.com/Infrared-city/infrared-skills/tree/sdk-1.3-preview/cookbook/apps/python-fastapi/geometry.py).

Give each building its own closed mesh with a bottom face. The wire key is `geometries`. An open shell can pass with `BUILDING_SHELL_NOT_CLOSED`. Check that the coordinates and indices are flat lists. Overlapping copies of the same building can give [zero values on facades](#how-sensors-and-solids-interact). For OBJ and glTF, round coordinates before calling `clean_mesh` to join nearly equal vertices. For example, round to centimetres. Clean each building separately.

In Python, import `clean_mesh` with `from infrared_sdk.geometry import clean_mesh`. It joins exact matches, removes bad triangles and corrects winding. Read its report.

### How sensors and solids interact

- The SDK puts sensors on every body in `buildings`: your analysed buildings and the context bodies.
- A sensor inside a solid, or flush against a solid, sees no sky and no sun. Its SVF is 0 and its sun hours are 0. In 3D, the face is dark and flat.
- A value of 0 is a real result. It is not "no data".
- The SDK culls a cell that it cannot place (inside a solid, below the terrain). That cell comes back as NaN (no data) by design. A rerun does not change it.

Overlapping solids give large faces at 0. The causes below are the usual ones.

### Duplicate envelopes

Do not send a coarse block of a building together with its detailed mesh. A coarse block is, for example, an LoD1 box or a footprint extruded to a default height. The block fills the volume of the detailed building, and the detailed facades read 0.

Inspect the overlapping solids. Keep a podium if it has no detailed model.

### Hole filling of open meshes

Inspect each opening in plan and section. A non-planar edge can cross a facade when you close it with a flat floor. Repair the boundary before you add a face.

### Extending buildings down to the terrain (pedestal)

`terrain_alignment="as-is"` does not extend a building down to the terrain. If you add a pedestal yourself, add it only over open ground. A tower that starts on top of a podium must not get walls down through the podium. Those walls are inside the podium and read 0. See [terrain alignment](#alignment).

### Double shells in source meshes

City models (for example LoD2 or LoD3 towers) can contain a second, overlapping outer shell around slots, fins or balconies. The faces of the inner shell are inside the solid. Their sensors read 0 (correct for that mesh), or the SDK culls them.

If possible, merge or remove the inner shells before the run. If you cannot, expect these zeros and do not report them as shade.

### Building materials

- **Facade and roof materials** use `"material"` and `"roof-material"` (Python `DotBimMesh.material` / `roof_material`). Always give a `preset`, as in `{"version": 1, "preset": "brick"}`. Without it, the SDK uses `default` and reports `MATERIAL_PRESET_MISSING`. In both SDKs, use kebab-case for `rho-solar` (0–1), `emissivity` (0–1) and `pv-efficiency` (0–0.4). For [panel yield](analyses/sun-and-solar.md#solar-radiation), use `pv` installations. A field overrides the preset. Solar absorptivity is `1 - rho-solar`. The model treats `glass` as an opaque diffuse surface. Check `result.warnings` for invalid fields and unknown presets.

In TypeScript use `roofMaterial`. A Python mesh dictionary ignores `roof_material` and `roofMaterial` and reports `MATERIAL_KEY_MISSPELT`. The service reads `pv-efficiency` on facade materials even if the SDK does not type it. A roof preset such as `light-roof` on a facade gives `MATERIAL_ROOF_PRESET_ON_FACADE`.

## Trees

- `{id: Feature}` with a Point in lon/lat. Properties: `genus`, `height` (m), `crownDiameter` (m).
- `genus` selects a tree model. Give the size separately. A missing height or crown diameter silently defaults to 6 m or 4 m respectively. A zero, negative, null or NaN size uses the default and gives `TREE_SIZE_DEFAULTED`. Trees outside `[-180, 180] x [-90, 90]` are refused before a run. Crown keys are the **diameter**, not the radius. A radius makes every tree half as wide. Other property names (`crown_radius`, `treeHeight`) are ignored. The SDK warns when a size-like key holds a number but is not read.
- Leaf-off: north of 23.5 N, trees are bare from November to March. This changes the three sun analyses. SVF always uses leaf-on. Set `"transmissivity-leaf-off"` (0 to 1) in the properties of one tree when you supply it. Layer edits cannot change that property.

Season depends on month and hemisphere. Tropical sites stay leaf-on. There is no season switch. A tree `transmissivity` of 0 to 1 overrides the season all year.

## Ground materials

- One FeatureCollection in lon/lat for each material: `asphalt`, `concrete`, `soil`, `vegetation`, `water`. An unknown name raises. A UUID key is refused.
- UTCI, TCS, solar radiation and experimental wall surface temperature read them. Unspecified ground defaults to concrete. Solar radiation uses the ground reflectance of each material (0.2 without one).
- **Per-feature overrides:** a feature can carry `albedo` (0–1), `dt-max` (0–50 K), `irrigated: true`, or `soil-moisture` in its properties (beating the layer default). `ground_albedo` on the request sets one value for the whole run. Invalid values warn (`result.warnings`) without failing.
- Cut a new lawn out of the asphalt first. An overlap can hide a change without a warning. Check the boundaries again if you replace a fetched layer.

If a feature sets both `irrigated` and `soil-moisture`, the moisture value wins.

## Installations

![Shade and light through installations](images/installations-section.svg)

Give each installation as a thin mesh in `installations`. Use metres in the building frame.
For a sail, use triangles that face in both directions. For a [PV panel](analyses/sun-and-solar.md#solar-radiation), one face is sufficient. The model samples both sides.
To specify a material, set `material` to `{"version": 1, "preset": ...}`.
Add `transmittance` from 0 to 1 for sails and meshes (0 is opaque), or `pv-efficiency` from 0 to 0.4 for panels. Installation presets include `shade-sail-light`, `shade-sail-dark`, `shade-mesh`, `pv`, `metal`, `wood`, `glass`, `green-climbing`. A roof-only preset such as `light-roof` on a facade gives `MATERIAL_ROOF_PRESET_ON_FACADE`.

### How installations affect each analysis

If you omit `transmittance`, the preset sets the share of light that passes through. For `glass` it is 0.60 and for `glass-reflective` it is 0.20.

| Analysis | Effect |
|---|---|
| UTCI and comfort statistics | Each piece casts shade and exchanges heat. Light transmission depends on `transmittance`. The wind does not change. |
| Wall surface temperature | Each piece shades the wall behind it. |
| Solar radiation and daylight availability | Shade depends on `transmittance`. |
| Direct sun hours and sky view factor | All pieces are opaque, including glass. |
| Daylight factor and energy balance | All pieces are opaque and shade the rooms. |
| Wind speed and pedestrian wind comfort | The SDK removes installations and warns `INSTALLATIONS_NOT_SUPPORTED`. |

- Solar radiation reports `pv_yield` (TS `pvYield`): the yield of each `pv` installation by id and side (`front`, `back`). The field can be absent if no installation uses the `pv` preset.
- Give installations in one place: on the call, in layers, or on the request. Two places are refused.

## Terrain and far context

There is no terrain service. Omit `ground_geometry` and the ground is a flat plane at z = 0. A flat site can look correct. For a slope, supply the terrain yourself.

`terrain` is one flat mesh `{coordinates, indices}` in metres on the same frame and z datum as your buildings. Use the [height grid example](https://github.com/Infrared-city/infrared-skills/tree/sdk-1.3-preview/cookbook/scripts/README.md#terrain-mesh) to make a mesh. A GeoTIFF needs your own reader (`rasterio`) and a re-projection to the metre grid. The mesh must cover the whole polygon. A building beyond the edge is placed at the edge height.

A BIM terrain solid is closed. `ground_geometry` wants the top surface only. Keep the up-facing triangles (normal z above 0.5) and drop the bottom cap and the skirt.

When `terrain_alignment` is unset and `ground_geometry` is given, the SDK samples your buildings: z = 0 scenes are auto-seated onto terrain before a run (towers keep podiums, roof installations follow roofs, ground installations and trees go onto terrain); already-seated scenes stay as-is; mixed scenes stay as supplied and emit `TERRAIN_ALIGNMENT_UNCLEAR`. For UTCI and TCS, include the site materials and trees as well as the terrain.

For thermal runs, set the terrain fields in the [base request](analyses/heat.md).

Wind and PWC ignore `terrain_alignment`. The SDK lowers raised buildings for flat-ground wind calculations. Check `WIND_GEOMETRY_MOVED_TO_GROUND`. For room models, see [energy balance](analyses/interior.md#energy-balance).

### Alignment

| Mode | What happens | Use when |
|---|---|---|
| unset | Auto-detects: seats z = 0 scenes on terrain (with roof/ground installations and trees), leaves seated scenes as-is, warns on mixed scenes | Default |
| `"as-is"` | Trusts your geometry. No seating, no check | Your model already sits on its terrain and you want no auto-seating |
| `"auto-align"` | Seats every solid on the local ground, with a 0.5 m skirt | Buildings at z = 0 on a real terrain |
| `"assume-aligned"` | Checks only. A base outside terrain -1.5 to +1.0 m stops the run (422, with the offenders) | You want a mismatch to fail loud |

No mode moves the sensors: with terrain, the grid always drapes onto it. The modes change what happens to the solids. Compare individual surfaces. A small change in the mean can hide large changes on some facades.

The ground grid follows the terrain at about 1.5 m above it. The [raster](results.md#ground-grids) has no z values.

### Far shade and `context_reach_m`

Far shade and context reach apply to sun hours, solar radiation, sky view, daylight availability and thermal comfort. Room runs can also use distant shade for daylight and energy. Set `context_reach_m` on `run_area`, `preview_area` or `Project.update` (TypeScript `contextReachM`).

- Use `far_context="height"` (the default) for shade from tall buildings in `buildings`. Include terrain for ground maps. Use `far_context="off"` to turn off automatic far shade.
- Supply distant hills or other buildings as `context_geometry`. The default `context_reach_m` is 600 m. For area runs, `context_buffer_m` defaults to 10 m. Simplify large meshes and check warnings.
- **An object inside the analysed tile goes in as a building, not as context.** The tile and its margin (the detail zone) get no context, because context there would double the detailed buildings. The SDK leaves out the `context_geometry` triangles in that zone: they give no shade, and the run warns `CONTEXT_IN_DETAIL_ZONE`. Use terrain for a nearby hill and `context_geometry` for a distant hill.

For valley sites, check terrain coverage and `terrain_context_margin_m`.

## LiDAR

Use a reconstruction tool to make surfaces from the points. The SDK needs meshes for buildings and terrain. It cannot use a LAS file directly.

### Check one tile first

Open the point cloud with your building footprints. Check the coordinate reference system and units. Look at a plan view and a vertical section. Check that roof edges match the footprints and that the ground is below the roofs.

If the source stores small offsets and a large origin, restore the survey coordinates in double precision. With single precision, close points can fall on the same line. The [MALiBU3D example](https://github.com/Infrared-city/infrared-skills/tree/sdk-1.3-preview/cookbook/scripts/malibu) writes a LAS file and keeps the original land cover labels.

### Make the layers

- **Buildings.** A building label can cover several roofs. Use footprints to separate buildings. For a simple model, [extrude each footprint](python/reference.md#coordinates-and-geometry) by the roof height above the local ground. Give each closed mesh its own ID.
- **Terrain.** Use verified ground points to make a surface that covers the site. Roof and tree points in the surface can put buildings on false hills. For sky view, pass the surface as `ground_geometry={"terrain": mesh}` on the [request](python/reference.md#surfaces-terrain-and-sensors).
- **Trees.** A canopy label can cover several trees. Use a tree inventory or separate the crowns first. Supply [one point per tree](#trees).

### Check the fit before a run

[Reproject](#convert-gis-and-cad-data) the horizontal coordinates to WGS84. Keep tree points in `[lon, lat]`. Use the [SDK helpers](#the-sdk-projection) to convert all mesh vertices with the same site origin. Use one height reference in metres for buildings and terrain.

Draw the meshes together. If buildings look too tall, check whether you used roof elevation as building height. If they float above the ground, check [terrain alignment](#terrain-and-far-context) before the run.

## Sensors

Use separate requests for facade and point sensors with `sky-view-factors`, `solar-radiation`, `direct-sun-hours` and `daylight-availability`. [View-out](analyses/sun-and-solar.md#view-out) uses facades only. UTCI, TCS and wind refuse these sensor modes.

### Where the sensors go

| You set | Sensors land on | Comes back as |
|---|---|---|
| nothing | the ground, 1 m grid | `AreaResult` |
| `analysis_surfaces` | building shells: `"facades"`, `"roofs"`, `"all"` | `SurfaceAnalysisResult` |
| `sensor_points` | your points | `{"output": [...]}` |
| daylight-factor model | inside rooms | per-point values ([daylight factor](analyses/interior.md#daylight-factor)) |

Select one mode for each request. Run separate requests for ground and facades.

### The geometry channels

| Channel | Role |
|---|---|
| `buildings=` of the run (or `geometries` on the request) | Analysed. Sensors land here. |
| `context_geometry` | Casts shade only. Never analysed. |
| `ground_geometry` | Terrain. Never analysed. |
| `vegetation` | Trees, GeoJSON points, lon/lat |
| `ground_materials` | Material polygons, lon/lat |

The three mesh channels take `{id: {"coordinates": [...], "indices": [...]}}` in metres, with the origin at the south-west corner of the polygon bounding box.

For these outdoor models, `context_geometry` alone fails validation. Supply `ground_geometry`, `analysis_surfaces` or `sensor_points` with it.

Put the building you design and its near neighbours in `buildings`, and select your building with `building_ids`. Only far surroundings go in `context_geometry`: an object inside the analysed tile goes in as a building, not as context (the SDK leaves out context there, warning `CONTEXT_IN_DETAIL_ZONE`).

### Fields

- `surface_grid_size`: cell size in metres, default 2.0, minimum 0.25.
- `surface_offset`: distance in metres from the surface. The default is 0.1 m. Use a finite value of zero or more.
- `sensor_points`: `[x, y, z]` in the metre frame. The SDK refuses very large lists. `sensor_normals`: one non-zero normal for each point (optional).
- `analysis_surfaces` and `sensor_points` exclude each other.
- Use `result.columns.render_buffers()` to draw the surfaces.
- If the SDK refuses a large plan, raise `surface_grid_size` or simplify the mesh.

The outdoor ground pitch is fixed. For indoor daylight use `grid_size`. On a surface run, a target building can extend outside the polygon in a tile the polygon touches. Use `mesh_cleaning="auto"` (default) or `"off"` for meshes you checked. Leave `surfgrid_version` to the SDK. Omit `emit_cell_tris` or set it to false. For sun hours, daylight availability and sky view, new surface runs default to `exclude_downward=true` (Python 1.3.0rc5 and later, TypeScript 1.3.0-next.4 and later). This masks readings with normal z below −0.5. Counts, order and positions stay the same. Set false to keep these readings. Omit the option on an update to keep the saved setting. Do not enable it for points.

For point sensors send `geometries` with the points. Read `output` in input order. See [Python](python/reference.md#surfaces-terrain-and-sensors) and [TypeScript](typescript/reference.md#surfaces-terrain-and-sensors).

If the run returns many surfaces for one hill, move the terrain out of `buildings`. A constant offset indicates a wrong origin. For HTTP 413 or 422 see [limits](sdk-overview.md#estimates-and-limits).

## Weather and time periods

1. The public catalog: one typical year per station (TMYx). It has no forecast, no future climate and no single year that you choose.
2. Your own `.epw` file: `parse_epw("site.epw")`. It needs hourly data, 8760 rows (8784 in a leap year). The SDK reads it on your machine. Nothing uploads as a file.

Find stations with `get_weather_file_from_location(lat=..., lon=..., radius=...)` or `getWeatherFileFromLocation(lat, lon, radius)`. The radius is in km. Show the selected station file name and UUID. Results start with the nearest station. Read hours with `filter_weather_data` or `filterWeatherData`. For a hot day, take the highest daily mean of `dryBulbTemperature` from a full year in calendar order. Filter again for that day. Keep the date fixed across designs.

For a future climate, supply a generated or modified EPW. Record the method and source. In Python, `from_weatherfile_payload` selects the columns and hours from the document or station rows. Energy uses `from_weather`. In TypeScript, pass `latitude`, `longitude`, `weatherData` and `dateFilters` at the top level. There is no `fromWeatherfilePayload`. Use a list of allowed keys. Unknown top-level keys can disappear silently.

In Python, give all six `TimePeriod` fields as integer keyword arguments.

| Field | Range |
|---|---|
| `start_month`, `end_month` | 1 to 12 |
| `start_day`, `end_day` | 1 to 31 |
| `start_hour`, `end_hour` | 0 to 23 |

### Daily hours

The SDK selects a date span and the same hours each day. The start and end hours both count. Use local standard time from the weather file. For 1 June to 20 August, 08:00 to 18:00, each day has 11 selected hours. All of July is included.

In TypeScript, `dateFilters.period` contains `start` and `end`. Each has `month`, `day` and `hour`. With a parsed EPW file, pass `weather: client.weather.parseEpw(text)`. A saved-city `climate` label alone does not change the weather.

The analysis payload has a flat `timePeriod` with `startMonth`, `startDay`, `startHour`, `endMonth`, `endDay` and `endHour`. Take care with the separate `WeatherDocument.modelInputs` method. Its `timePeriod` takes the nested `TimeFilters` object, and its location is `site: { latitude, longitude }`.

### Winter and year windows

A window across the new year is **one** `TimePeriod`: `start_month=12 ... end_month=2` keeps December, January and February (990 hours at 08 to 18 h). The values come in file order: January first. Keep the winter window together. A full-year window is normal for pedestrian wind comfort.

### Which analyses use it

| Analysis | TimePeriod | Weather columns |
|---|---|---|
| wind speed, sky view factor | no | no |
| daylight availability, direct sun hours | yes | no (needs location) |
| solar radiation | yes | direct and diffuse radiation |
| UTCI, TCS, wall temperature | yes (dark hours allowed) | 7 columns |
| pedestrian wind comfort | yes (to cut the weather) | wind speed and direction lists |
| [Energy balance](analyses/interior.md#energy-balance) | Full year | Hourly weather for the year and the site location |

### Pitfalls

- Use the same `TimePeriod` for the weather filter and for the request.
- An hour range across midnight (`start_hour` greater than `end_hour`, for example 22 to 6) is refused before the run for solar radiation, direct sun hours, daylight availability, UTCI and TCS. `TimePeriod` accepts it at construction, so check the hours yourself before you run. Use two requests (for example 22 to 23 and 0 to 6) or one range inside a day. A weather-only selection (for example for pedestrian wind comfort) accepts it.
- Only hours with the sun above the horizon can count toward direct sun hours ([sun hours](analyses/sun-and-solar.md#direct-sun-hours)).
- `TimePeriod` is frozen. Build a new one to change it.
- Impossible dates (31 April, 30 February) raise at construction. A window across the new year is valid. 29 February is accepted.
- A gap in your EPW inside the window is an error before you pay. Supply the missing readings before the run.

## Design variants

Field names are Python (`snake_case`). TypeScript uses camelCase where the SDK types the field (`warmUpDays`, `contextReachM`, `energySettings: { uValues: { extWall } }`); some Python fields have no typed TypeScript name yet, so check the TypeScript source before you use one. Material keys are kebab-case keys of a plain object in both SDKs (`"rho-solar"`, `"pv-efficiency"`).

1. Keep the original model. Give each [saved variant](saved-city.md#edit-a-design) a name. Keep the polygon, station, time and sensor positions fixed.
2. Change one input at a time. To test a sail, add only `installations` to the second run. For trees, check the [layer table](#which-analysis-uses-which-layer). A change in crown size has no effect on wind.
3. Draw each layer beside its source. Check scale, north, heights, tree diameters and patch boundaries.
4. Check whether the analysis uses the changed property. For UTCI, `standard` ignores roof material. With `light-paint` the model includes a cooler wall but omits sunlight reflected onto people. Check the [physics tier](analyses/heat.md#thermal-comfort-index) and [panel yield](analyses/sun-and-solar.md#solar-radiation).

See the [Python](python/reference.md#design-variants) and [TypeScript](typescript/reference.md#design-variants) examples. Check warnings for ignored changes. [Compare the maps](results.md#compare-designs) before you report a difference.
