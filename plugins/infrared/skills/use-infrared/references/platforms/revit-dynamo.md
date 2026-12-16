# Revit with Dynamo

**Contents**

- [Setup](#setup) · [Read the model](#read-the-model) · [Coordinates](#coordinates)
- [Run](#run) · [Draw results](#draw-results) · [Check results](#check-results)
- [Troubleshooting](#troubleshooting)

## Setup

Use Dynamo to read the selection and draw the result in Revit. Run the
[Python SDK](../../SKILL.md#preview-install) in a separate process. This keeps Revit
responsive while the SDK waits for results. Start with one building on
flat ground and a sky view study.

The Revit steps are not yet tested in a real run. Revit cannot run natively on macOS.

## Read the model

1. Set Dynamo to **Manual**. Show the selected categories and any skipped
   elements in a Watch node. Stop if the selection has no building geometry.
2. Read both solids and meshes. Use `Face.Triangulate()` for solid faces.
   For a family, [GetInstanceGeometry()](https://help.autodesk.com/cloudhelp/2026/ENU/Revit-API-MainReference/files/html/22d4a5d4-dfc2-7227-2cae-b989729696ec.htm)
   already puts the geometry in the model that owns it. A second instance
   transform moves the building twice.
3. For each loaded link, apply the link transform once to place its points
   in the host model. Include the link instance ID in each building ID.
   Two copies of the same link can have the same element IDs.

**Export an OBJ for the platform**

Clip basements at ground level so the lowest point does not lift the
building. Follow the [OBJ checks for platform uploads](https://github.com/Infrared-city/infrared-skills/tree/sdk-1.3-preview/cookbook/sample-data/platform-upload#check-an-obj).

## Coordinates

1. Check **Manage > Location**. A template can still have its default
   location. Confirm which model point has the known longitude and latitude.
   The internal origin, project base point and survey point can differ.
2. Express each vertex in metres from that point, with x east, y true
   north and z up from ground level. Revit API lengths are in feet.
   Keep the transform so you can reverse it when you draw the result.

## Run

Have the graph write a UTF-8 JSON file with these fields.

| Field | What to write |
|---|---|
| `site` | WGS84 `[longitude, latitude]` of the reference point in degrees. Convert Revit site angles from radians. |
| `triangles` | An object with one flat list per building ID. Each triangle has nine numbers, `[x1, y1, z1, x2, y2, z2, x3, y3, z3]`. Append the next triangle to the same list. |
| `margin_m` | Positive distance in metres to add on each side of the selection. |

For example, connect the file path, site point, building IDs, matching
triangle lists and margin to the five inputs of a Python node.

```python
import json

path, site, ids, meshes, margin = IN
triangles = {str(key): list(mesh) for key, mesh in zip(ids, meshes)}
if len(triangles) != len(ids) or len(ids) != len(meshes):
    raise ValueError("Give each mesh a unique building ID.")
with open(path, "w", encoding="utf-8") as file:
    json.dump({"site": list(site), "triangles": triangles, "margin_m": margin}, file)
OUT = path
```

Set `INFRARED_API_KEY` in the Python environment. Keep it out of the
graph, JSON and Watch output. Anyone with a copy could use it.

For an optional estimate, save [revit_dynamo.py](snippets/revit_dynamo.py) beside the file and run
`python revit_dynamo.py site.json` outside Revit. The script prints the
token estimate. It starts no simulation.

- `site_inputs(site, triangles, margin_m)` returns the polygon and buildings.
  It uses the [SDK coordinate helpers](../inputs.md#the-sdk-projection)
  to place the vertices. It cleans each building separately.
- Draw the footprints and boundary over the plan. Check a corner away from
  the reference point to catch a wrong rotation. Check the base in section.
- For a [run](../python/quickstart.md#run), keep submission separate from
  graph evaluation. Dynamo can evaluate a node with its previous input
  before it reads the edit. A second submission can cost tokens.
- Save each result with the document ID, revision, site point and transform
  before you draw it or start another target. A legend error then needs
  only a redraw. Check the open document and revision before you redraw.

## Draw results

For a ground map, call `ground_cells(result, site)` in Python. It returns
a value and four corners in site metres for each valid cell. The order
is south-west, south-east, north-east, north-west. See [masks and zeros](../results.md#masks-and-zeros).

Pass the corner and value arrays back to Dynamo as lists. Set z to ground
level, then reverse the model transform. For a slope, sample the terrain
at each corner. For [facades and roofs](../results.md#facades-and-roofs),
use the surface frames and keep the building IDs.

Group the faces by colour. Build a mesh for each colour and put the meshes
in a [DirectShape](https://help.autodesk.com/cloudhelp/2026/ENU/Revit-API-MainReference/files/html/bfbd137b-c2c2-71bb-6f4a-992d0dcf6ea8.htm).
Set `ApplicationId` for the tool and `ApplicationDataId` for the result.
Exclude these shapes from future selections. Put the legend in a drafting
view and update it in place to keep its position on a sheet.

**Transient display alternative**

For the Analysis Visualization Framework (AVF), set the number of
measurements when you create the `SpatialFieldManager`. This count is
fixed for that manager. Register an `AnalysisResultSchema` and call
`UpdateSpatialFieldPrimitive` with that many measurements per point.
Use `CurrentMeasurement` to show one at a time. Restore the display
from saved values when the view reopens.

For about a million faces, consider `DirectContext3D`. For rooms, try
`View.SetElementOverrides` or a colour fill scheme. The display methods in this section
are not yet tested in Revit. Convert 3D Tiles before import.

## Check results

Check the plan and an elevation against the source. Check one cell value and the legend in a Shaded view.
Verify the document and revision before restoring a result.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| You cannot pick a wall | A result covers it. Hide the result for the pick and restore visibility in a `finally` block, even if the user cancels. |
| The map has a hole across the site | A road or floor went into `buildings`. Separate ground from buildings. For a Toposolid, keep only the [upper surface](../inputs.md#terrain-and-far-context). |
| The grid misses the walls | Check the [grid placement](../results.md#ground-grids) and the inverse link transform. |
| One colour covers the whole map | Check the values against the legend. If the bins differ but the faces share a material, try one `TessellatedShapeBuilder` per colour. This method is untested. Check the result in a Shaded view. |
