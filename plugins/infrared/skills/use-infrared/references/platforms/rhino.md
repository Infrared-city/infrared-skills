# Rhino selection

**Contents**

- [Setup](#setup) · [Read the model](#read-the-model) · [Coordinates](#coordinates)
- [Run](#run) · [Draw results](#draw-results) · [Check results](#check-results)
- [Troubleshooting](#troubleshooting)

## Setup

Use the Python 3 ScriptEditor in Rhino 8 to read a selection from the open model.
For a component with inputs and a Run toggle, use [Grasshopper](grasshopper.md).

[Install the SDK](grasshopper.md#setup).
Save [rhino_site.py](snippets/rhino_site.py),
[grasshopper_mesh.py](snippets/grasshopper_mesh.py) and
[grasshopper_texture.py](snippets/grasshopper_texture.py) in one folder.
Add the script and SDK folders to the Python search path.

For automation, open a document from a template with views. The command
`_-New None` can leave you without a viewport. Close modal dialogs first.
Even a missing image dialog can block `rhinocode` without an error.
Put `# env: python 3` on the first line of the script. Use an absolute
path with `rhinocode script /absolute/path.py`. For text files use
`open(path, encoding="utf-8")`. Rhino Python can default to ASCII.
Use `_-ViewCaptureToFile` to capture the active view.

## Read the model

1. Select one closed mesh, solid Brep or solid extrusion per building.
   Include the neighbours that cast shade. Leave out terrain and results.
2. Use the [site polygon](../python/quickstart.md#site-inputs) for the study.
   Keep the same polygon for all variants. Read the model on the UI thread.

For public data, each value in `client.buildings.get_area(polygon).buildings`
is a `DotBimMesh` object. Read `mesh.coordinates` and `mesh.indices`.
Reshape each array into triples. See [tile coverage](../inputs.md#data-sources).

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
Check the selection over the polygon in plan. Check one building height in elevation.

## Run

Pass the polygon and buildings to a worker. Follow the [Python example](../python/quickstart.md#run).
For [facade sky view](../python/reference.md#surfaces-terrain-and-sensors),
use the surface example for the run and any optional preview.

## Draw results

Use the [Grasshopper drawing helpers](grasshopper.md#draw-results).
For flat ground, put the grid image on one quad. For large facades,
keep each `facade_atlas` page with its UV coordinates. Use `frame.to_model`
once per position. The `page_mesh` helper does this for you.

**Facade preview.** The PNG atlas and `IRConduit` were tested in Rhino 8
on Mac. Use Rendered mode. Keep the images in a separate folder for each
run so that Rhino loads the new textures. On the UI thread, use the
following code with a surface result and a writable folder.

```python
import os
import scriptcontext as sc
from grasshopper_mesh import IRConduit, page_mesh
from grasshopper_texture import facade_atlas, viridis_lut, write_png

buf = result.columns.render_buffers()
images, pages = facade_atlas(buf, viridis_lut(), result.min_legend, result.max_legend)
items = []
for i, (image, (pos, uv)) in enumerate(zip(images, pages)):
    path = os.path.join(folder, f"page{i}.png")
    write_png(path, image)
    items.append((page_mesh(frame, pos, uv), path))
old = sc.sticky.get("ir_conduit")
if old:
    old.Enabled = False
sc.sticky["ir_conduit"] = conduit = IRConduit(items)
conduit.Enabled = True
doc.Views.Redraw()
```

Baking and the `DrawMeshFalseColors` path are untested. For that path,
give the conduit `(mesh, None)`. Use an unwelded mesh with
`VertexColors.Count == Vertices.Count`. Replace the colours for each run.

Rhino 8 cannot import the [compressed SDK GLB](../saved-city.md#read-and-export)
directly. Decode it with `gltf-transform` or `gltfpack` first, or use the
render buffers above. Decode 3D Tiles and PMTiles outside Rhino.

**Interior daylight.** Use [sensor positions and colours](../results.md#rooms-and-points).
For a horizontal grid with 0.5 m spacing, leave a small gap between quads.
Use one mesh with four separate vertices per sensor. In this example,
`pos` is in site metres and `rgb` has one byte triplet per sensor.

```python
import numpy as np
import Rhino.Geometry as rg

mesh = rg.Mesh()
offsets = np.array([[-1,-1,0], [1,-1,0], [1,1,0], [-1,1,0]]) * 0.22
for point, colour in zip(pos, rgb):
    start = mesh.Vertices.Count
    for x, y, z in frame.to_model(point + offsets):
        mesh.Vertices.Add(x, y, z)
        mesh.VertexColors.Add(*map(int, colour))
    mesh.Faces.AddFace(start, start + 1, start + 2, start + 3)
mesh.Normals.ComputeNormals()
doc.Objects.AddMesh(mesh)
```

Use Ghosted mode to see the sensors through the room walls. Add a few
`doc.Objects.AddTextDot` labels with the percentage at each model point.
Room code `65535` means no room. Keep those sensors.

**Annual energy.** For [one zone per storey](../results.md#rooms-and-points),
read the `zones` rows from the annual result. Use the input building
bounds in site metres. The result has no room meshes. This example
places a box inside each storey with a small gap at the top and bottom.
Set `h` to the run's `zoning.storey_height` in metres.

```python
from System.Drawing import Color

def storey_box(vertices, storey, h):
    x, y, z = vertices.min(axis=0)
    xmax, ymax, _ = vertices.max(axis=0)
    base = z + storey * h
    points = frame.to_model(np.array([
        [x, y, base], [xmax, y, base], [x, ymax, base]
    ]))
    a, b, c = [rg.Point3d(*p) for p in points]
    plane = rg.Plane(a, b - a, c - a)
    return rg.Box(plane, rg.Interval(0, a.DistanceTo(b)), rg.Interval(0, a.DistanceTo(c)),
                  rg.Interval(0.1 / frame.k, (h - 0.1) / frame.k))

# bounds_input maps each building ID to its N x 3 array in site metres.
for zone_id, bid, storey, value, colour in zones:
    if bid not in bounds_input or storey < 0 or not np.isfinite(value):
        continue
    box = storey_box(bounds_input[bid], storey, h)
    attr = doc.CreateDefaultAttributes()
    attr.ColorSource = Rhino.DocObjects.ObjectColorSource.ColorFromObject
    attr.ObjectColor = Color.FromArgb(*map(int, colour))
    attr.SetUserString("ir-output", "result")
    attr.Name = f"{zone_id}  {value:.1f} kWh/m²"
    doc.Objects.AddBrep(box.ToBrep(), attr)
```

Label the boxes as storey estimates. For heating alone, use heating kWh
divided by floor area. Roof losses can increase this value on the top storey.

## Check results

Check that the ground image matches the building footprints in plan.
Check a facade cell against its raw value and the legend. Check that the
roof colours stay on the roof when you rotate the view.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| The result has a constant offset | The anchor was used as the site origin | Use the same polygon for the frame, preview and run. Check the anchor base point. |
| A building looks too small | The drawing and document units differ | Measure a known edge in Rhino. Correct the model scale before the run. |
| A later selection includes an old result | A baked mesh looks like a building | Set the object attribute user string `ir-output` to `result` or `context` when you bake. The helper skips both. |
| A change to a helper has no effect | Rhino keeps imported modules between runs | Restart Rhino or run `import sys` and `sys.modules.pop("grasshopper_mesh", None)` before you import the helper again. |
| `rhinocode` cannot find the requested runtime on macOS | Only a later major runtime is installed | Try `DOTNET_ROLL_FORWARD=Major rhinocode script /absolute/path.py` for that command only. |
| A script tool returns no cost after a warning | The tool drops standard output when it receives error output | In a separate Python process, use `contextlib.redirect_stderr(sys.stdout)` around the preview. Keep the warnings. |
