# Rhino selection

**Contents**

- [Setup](#setup) · [Read the model](#read-the-model) · [Coordinates](#coordinates)
- [Run](#run) · [Draw results](#draw-results) · [Check results](#check-results)
- [Troubleshooting](#troubleshooting)

## Setup

Use the Python 3 ScriptEditor in Rhino 8 to read a selection from the open model.
For a component with inputs and a Run toggle, use [Grasshopper](grasshopper.md).

[Install the SDK](grasshopper.md#setup).
   Save [rhino_site.py](snippets/rhino_site.py) and
   [grasshopper_mesh.py](snippets/grasshopper_mesh.py) in one folder.
   Add both the script folder and SDK folder to the Python search path.

## Read the model

1. Select one closed mesh, solid Brep or solid extrusion per building.
   Include the neighbours that cast shade. Leave out terrain and results.
2. Use the [site polygon](../python/quickstart.md#site-inputs) for the study.
   Keep the same polygon for all variants. Read the model on the UI thread.

## Coordinates

In Rhino, set `EarthAnchorPoint` at a known point on the ground.
   Give its longitude, latitude and the direction of true north.
   The point can be anywhere on the site.

```python
import Rhino
from grasshopper_mesh import selected_buildings
from rhino_site import SiteFrame

doc = Rhino.RhinoDoc.ActiveDoc
unit = Rhino.RhinoMath.UnitScale(doc.ModelUnitSystem, Rhino.UnitSystem.Meters)
frame = SiteFrame.from_anchor(polygon, doc.EarthAnchorPoint, unit)
buildings = selected_buildings(doc, frame)
```

`SiteFrame.from_anchor` uses the [SDK projection](../inputs.md#the-sdk-projection).
It takes the anchor height as ground level.

## Run

Pass the polygon and buildings to a worker. Follow the [Python example](../python/quickstart.md#run).
For [facade sky view](../python/reference.md#surfaces-terrain-and-sensors),
use the surface example for the run and any optional preview.

## Draw results

This display method is not yet tested in a real run.
Use a `DisplayConduit` and `DrawMeshFalseColors` on an unwelded mesh.
Check `VertexColors.Count == Vertices.Count`. Cache the mesh and replace the
colour array for a new run with the same layout. Use one textured quad for
flat ground. Rhino supports glTF directly. Decode 3D Tiles and PMTiles outside Rhino.

Follow the
[Grasshopper drawing steps](grasshopper.md#draw-results) for the result.
Use `frame.to_model` on the positions before you [draw in Rhino](grasshopper.md#draw-results).

Use `facade_atlas` for large surfaces. Keep the matching pages and UV coordinates.

## Check results

Check the selection over the polygon
in plan. Check one building height in elevation.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| The result has a constant offset | The anchor was used as the site origin | Use the same polygon for the frame, preview and run. Check the anchor base point. |
| A building looks too small | The drawing and document units differ | Measure a known edge in Rhino. Correct the model scale before the run. |
| A later selection includes an old result | A baked mesh looks like a building | Set the object attribute user string `ir-output` to `result` or `context` when you bake. The helper skips both. |
| A script tool returns no cost after a warning | The tool drops standard output when it receives error output | In a separate Python process, use `contextlib.redirect_stderr(sys.stdout)` around the preview. Keep the warnings. |
