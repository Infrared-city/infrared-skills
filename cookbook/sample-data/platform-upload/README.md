# Platform upload sample set

Use these files for a synthetic block in Vienna. Add them when you create a project or open the Data-layers panel. The platform upload parsers validated the files.

| File | Layer | Notes |
|---|---|---|
| `buildings.geojson` | Buildings | 32 footprints, `height_m` 6–32 |
| `variant-b.geojson` | Design variant | same block, taller — becomes Variant A/B |
| `trees.geojson` | Trees | 60 Points, `height` + `crownDiameter` set |
| `surfaces.geojson` | Ground surfaces | all 5 canonical materials tagged |
| [Weather files](../vienna-demo/weather/) | Weather | Download the Vienna EPW or supply your own. |

## Contents

- [Choose a file](#choose-a-file) · [Prepare GeoJSON](#prepare-geojson) · [Check an OBJ](#check-an-obj)
- [Place and save the site](#place-and-save-the-site) · [When the result looks wrong](#when-the-result-looks-wrong)

Use these files in the browser. The browser replaces invalid tree sizes with 8 m height and 5 m diameter.
The [SDK](../../../plugins/infrared/skills/use-infrared/references/inputs.md#trees) defaults to 6 m and 4 m respectively.
See also the [open city example](../vienna-demo/).

## Choose a file

| Source | Export | Check first |
|---|---|---|
| QGIS, ArcGIS or OSM | GeoJSON (`.geojson` or `.json`) | EPSG:4326, longitude first. Put attributes in `properties`. |
| Rhino, Grasshopper, Blender or SketchUp | Wavefront OBJ (`.obj`) | Metres, up axis and object names. |
| [Revit with Dynamo](../../../plugins/infrared/skills/use-infrared/references/platforms/revit-dynamo.md#read-the-model) | Wavefront OBJ (`.obj`) | Check the ground level, true north and site position. |
| Weather station | EnergyPlus weather (`.epw`) | One complete file for the site. |

Convert IFC, shapefiles and native CAD files before upload. You can
supply just the buildings. The platform gets missing layers from its
data sources. Files of the same kind combine in the draft.

## Prepare GeoJSON

Use a `FeatureCollection`. Close each polygon ring. Put the outer ring
first and the holes after it. The importer chooses a layer for each
feature. One file can contain all three geometry layers.

| Feature | Layer | Properties to supply |
|---|---|---|
| Polygon or MultiPolygon | Building | `height_m` in metres |
| Point | Tree | `height` and `crownDiameter` in metres |
| Polygon with a material or surface tag | Ground | `material` set to `water`, `concrete`, `asphalt`, `vegetation` or `soil` |

The importer checks `material`, then `surface` if `material` is absent.
A non-empty string sends the polygon to ground.
Remove both fields from building polygons. The importer splits a
MultiPolygon into separate features. Use one Point per tree because
the importer skips MultiPoint.

Building height comes from a positive height, then the difference
between top and base elevation, then floor count times 3 m.
The importer limits the result to 3–200 m and uses 10 m if no height
is available.

For trees, use a height of 1–30 m and a crown diameter of 1–20 m.
If either value is missing or out of range, the importer replaces
both with 8 m and 5 m. Convert circumference before export.
For `archetype`, use `round`, `conical` or `columnar`.

For ground, you can also supply one collection per material in a
single object. Use one coordinate system throughout. Unknown material
names can give concrete. Only ground inside the site affects results.

## Check an OBJ

OBJ files have no unit. A large site in metres can look plausible in
feet. A wrong scale also changes how the importer identifies trees.
Use names such as `building_1`, `tree_1` and `ground_1`. Export faces
with positive indices. The importer skips free-form curves.

In **Review model**, set **Units** first. A unit change starts the
classification again. Set the up axis and orientation, then select
**Show all**. Check each group and select **Apply**.

## Place and save the site

1. Select the files. The browser builds a local draft. Closing the tab
   before **Save** loses the draft.
2. Check the combined map. Files without a location start at the site
   centre. Drag each file to move it. Shift-drag to rotate it.
3. Draw the analysis boundary. A change to this boundary affects all
   scenarios in the project. Buildings and trees outside can still
   cast shade. The platform keeps them visible.
4. Check the scale and the number of objects. Select **Save** to write
   the project.

## When the result looks wrong

| Symptom | Likely cause | What helps |
|---|---|---|
| Features appear far away | Swapped axes or projected metres | Check [reprojection](../../../plugins/infrared/skills/use-infrared/references/inputs.md#coordinates-and-crs) and export longitude, latitude. |
| Every building is 10 m high | Missing height field | Check `properties.height_m` on one feature. |
| Every tree looks the same | One size field failed | Check both values and use crown diameter. |
| Buildings appear as trees | Wrong OBJ scale | Check the height of a known object after changing units. |
| Objects are missing | The file reached a limit | Check for more than 100,000 building polygons, 10,000 trees or 10,000 ground polygons per upload. Trees inside the site come first. |
| The site shows an area warning | The analysis area exceeds 6 km² | Check the boundary. A run cannot exceed 128 non-empty tiles. |
| The upload fails | File too large or wrong format | Check the extension and the 40 MB limit per file. |
| Weather fails to load | Missing location or dry-bulb data | Use an unedited EPW with a `LOCATION` header and usable hourly readings. |
