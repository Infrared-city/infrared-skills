# Grasshopper in Rhino

**Contents**

- [Setup](#setup) · [Read the model](#read-the-model) · [Coordinates](#coordinates)
- [Run](#run) · [Draw results](#draw-results) · [Check results](#check-results)
- [Troubleshooting](#troubleshooting)

## Setup

Start with one Python 3 component in Rhino 8 and one small site.
Sky view factor needs neither weather nor a time window. Use it to check
the [model and the drawing](#read-the-model) first.

For selected objects in the Rhino ScriptEditor, see [Rhino](rhino.md).

Set `INFRARED_API_KEY` in the environment that starts Rhino 8.
A Panel saves its text in the shared definition. Keep the key out of Panels.

All Python 3 components in a Rhino session share one process. The first
import selects the SDK for the others. Check `infrared_sdk.__version__`
and `infrared_sdk.__file__` in Rhino.

Use [the Python install command](../../SKILL.md#preview-install) with Rhino's
own Python. A system install can give you a package that Rhino cannot
load. For Rhino 8 on macOS, replace `python` with
`~/.rhinocode/py39-rh8/python3.9 -I`. On Windows use the `python.exe`
in the Rhino `py39-rh8` folder. Add `--target ~/infrared-rh8-libs`
on macOS, or give the full path of a separate folder on Windows.
Use one folder per Rhino Python version.

For Grasshopper, copy [grasshopper_component.py](snippets/grasshopper_component.py)
to your script path. For a shared install, call its `load_sdk()` before
other SDK imports in each component. Restart Rhino after an upgrade if
an open component already loaded the SDK.

Put [rhino_site.py](snippets/rhino_site.py) and the
[mesh and conduit helpers](snippets/grasshopper_mesh.py) together on
the Python search path in Rhino.
The [texture and statistics helpers](snippets/grasshopper_texture.py)
also work outside Rhino with NumPy.

## Read the model

1. Give each building a stable, unique ID. Combine the mesh parts of one
   Brep with `Append`. Keep buildings that touch separate. Welding them
   together can remove a wall you want to measure.
2. Call `building_entry` for each mesh. It copies whole arrays, splits
   quads, rounds site coordinates to millimetres and calls `clean_mesh`.
   Inspect open shells. Cleaning can correct the direction of a closed
   solid but cannot close a missing wall. If you already cleaned the
   mesh, check the facade outline before you set `mesh_cleaning="off"`.
3. Check the triangle count. Default meshing can split a flat panel into
   many triangles. Simplify flat panels and distant hills. Keep the full
   height of neighbours that cast shade.

Use List Access for trees, ground outlines and materials. Keep each outline with its material when you sort or filter.

- For a tree circle, use the centre and twice the radius. Supply the
  height separately. For a solid, use the height of its bounding box
  and check the crown width in plan.
- For each ground patch, use one simple closed polyline. Split a patch
  around holes first. An outer loop alone fills a courtyard.
  Give one material for all patches or one per patch.

## Coordinates

1. Set the site origin at the south-west corner of the polygon bounds.
   Use `SiteFrame` to convert model units to metres and turn the model
   to true north. Check x east, y north and z up. Use `to_model` to
   reverse the change when you draw. If the model has an
   [EarthAnchorPoint](rhino.md#coordinates), use `SiteFrame.from_anchor`.
2. Use `aoi_polygon` for a rectangular site. Check the [input formats](../inputs.md).
   Draw the layers together to check scale, north and ground level.

## Run

**Prepare the input layers on the UI thread**

Use the same `frame` and `polygon` as the buildings.
Use an XYZ triple for `centre` and a list of XYZ arrays for `outlines`.
Give the tree height and circle radius in model units. These [site helpers](snippets/rhino_site.py)
return the [SDK layers](../inputs.md#trees) in longitude and latitude.

```python
from rhino_site import ground_materials, tree_feature

x, y, _ = frame.to_site([centre])[0]
tree = tree_feature(polygon, (x, y), height * frame.k, 2 * radius * frame.k)
vegetation = {"tree-a": tree}
rings = [frame.to_site(points)[:, :2] for points in outlines]
ground = ground_materials(polygon, rings, materials)
```

Draw the tree crowns and colour the patches by material. Check for gaps
and overlaps.

For [models that read these layers](../inputs.md#which-analysis-uses-which-layer),
pass `vegetation=vegetation` and `ground_materials=ground`. Include both in `inputs["fp"]`.
Check terrain and weather for the analysis. You can show a [token estimate](../sdk-overview.md#estimates-and-limits)
on the canvas. Keep other variants on failure. See [recovery](../sdk-overview.md#save-and-resume).

A direct wait blocks the canvas. A worker that edits the document can
crash Rhino. The [component example](snippets/grasshopper_component.py)
splits the work. Supply three functions.

| Function | Thread | Work |
|---|---|---|
| `prepare(comp, inputs)` | UI | Copy the model and settings into a snapshot. |
| `run_analysis(ctx, stage)` | Worker | Open a client, get weather, run, read the result and close the client in `finally`. |
| `finish(comp, result, inputs)` | UI | Draw and return the output dictionary. |

Set `inputs["run"]` from the toggle. Set `inputs["fp"]` from the geometry,
location, analysis settings, weather and SDK version. Include the model
units, anchor and north direction. Keep keys and display settings out
of this identifier. With the same inputs, a new OFF to ON change can
redraw the last result.

The first solve records the toggle. This prevents a saved ON value from
starting a paid run when the file opens. Progress updates repaint the
label. The worker schedules a solve on the UI thread when it finishes.

The component keeps the result in `scriptcontext.sticky` until
`finish` succeeds. If the drawing fails, fix it and solve again with
the same inputs.

## Draw results

For ground, follow the [grid guide](../results.md#ground-grids).
Use the [class legend](../analyses/wind.md#pedestrian-wind-comfort) for wind comfort.

For walls and roofs, read the [surface buffers](../results.md#render-buffers)
before you close the client. Keep them for the next draw.

| If you need | Use |
|---|---|
| Area, mean and peak by building | `result.building_aggregates` |
| Values in a selected region | `columns.physical_values()` and `building_stats(columns, mask)`. The helper uses full cell areas, including at edges. |
| A wall scale unaffected by bright roofs | `wall_limit(buf)` on valid wall cells. Use one scale for all variants. |
| Cell positions | [Surface frames and cell centres](../results.md#facades-and-roofs) |

Repeated calls from Python to Rhino for each point can take minutes.
Use `make_mesh` to copy contiguous arrays in bulk. Check the counts.
For small models, `colour_mesh` builds the colour list once. Keep the
vertex order after you assign colours. `Compact()` can change it.

For a ground map, use one textured quad or give the terrain planar texture
coordinates. Set v = 0 at the south edge. `write_png` flips the rows
once. A second flip puts the north end of the grid in the south.

For a large facade, draw the outline and use a texture for the cells.
This avoids two triangles per cell.

1. Give `facade_atlas` the render buffers, colour table and limits.
   Call `images, pages = facade_atlas(buf, viridis_lut(), lo, hi)`.
   The [texture helper](snippets/grasshopper_texture.py) returns a
   `(257, 3)` table of `uint8` RGB values. Row 256 is grey for missing data.
2. For each page, save the image with `write_png`. Pass its positions
   and texture coordinates to `page_mesh(frame, pos, uv)`.

**Preview and bake**

The [atlas and PNG preview](rhino.md#draw-results) with `IRConduit` was
tested in Rhino 8 on Mac. Baking and `DrawMeshFalseColors` are untested.
Grasshopper preview shows vertex colours. For textures, use one
`IRConduit` per component and Rhino's Rendered mode. Empty and disable
the old conduit before you enable a replacement.

Keep the raw result before you bake. Store the PNG files beside the
`.gh` file so that the materials can find them later. Use one white
material per page with `SetBitmapTexture` and `MaterialFromObject`.
Tag each object with the component ID and variant. On a new bake,
replace only objects with both tags. Check the return value of `AddMesh`.
Use the [Rhino output tag](rhino.md#troubleshooting) to exclude baked meshes from the next selection.

**Vertex colour alternative**

`IRConduit` is a `DisplayConduit`. For an item with `(mesh, None)`,
it calls `DrawMeshFalseColors`.
Use an unwelded mesh with `VertexColors.Count == Vertices.Count`.
For a new run with the same layout, keep the mesh and replace the colours.

Rhino 8 cannot import the [compressed SDK GLB](../saved-city.md#read-and-export)
directly. Decode it first with `gltf-transform` or `gltfpack`, or use the
render buffers and atlas. Decode 3D Tiles and PMTiles outside Rhino.

## Check results

Check a cell centre on each side of the building. If colours bleed
   across edges, check the repeated border around each surface. The
   packer groups similar orientations, uses power-of-two image sizes
   and fills empty space with the page mean colour.

Check the ground overlay and the legend. Verify the baked object count and tags.

## Troubleshooting

**Component**

| Symptom | Likely cause | What helps |
|---|---|---|
| New methods are missing | Another component imported a different SDK first | Check the version and file path. Use one install and restart Rhino. |
| A slider moves but the old map stays | The component keeps the last result | The example returns empty outputs for changed inputs. Also clear any display conduit. |
| Rhino crashes while drawing | Two components draw at once | Share one lock. If it is busy, schedule a later solve. |
| The Layers panel crashes on Mac | A loop calls `Layers.Modify` | Report hidden layers and let the user show them. |
| `ActiveDoc` is missing | A new Mac file can have no active document | Find the intended document in `OpenDocuments()`. |
| “Unable to cast” in SDK mode | A standard output such as `Param_Mesh` | Use `ScriptVariableParam`. Build replacement parameters before removing old ones in `BeforeRunScript`. |
| The geometry input is a GUID | The input has no type hint | Look it up in `scriptcontext.doc` first, then in the Rhino document. |
| A nested layer gives the wrong objects | A name matches several layers | Pass the layer object to `FindByLayer`. |

**Result**

| Symptom | Likely cause | What helps |
|---|---|---|
| The mesh has spikes | A bulk copy was incomplete | Check vertex and face counts. |
| Grid lines cover the legend labels | Grasshopper previews the label planes | Give Text Tag 3D planes parallel to World XY. Hide the plane output preview. |
| Bake returns `Guid.Empty` | Invalid mesh | Check `IsValidWithLog()` for degenerate faces. Retry from the saved result. |

**If an agent drives Rhino**

Open a model first. Give `rhinocode script` an absolute path. For a missing runtime on macOS, see [Rhino troubleshooting](rhino.md#troubleshooting).
For a missing runtime on macOS, see [Rhino troubleshooting](rhino.md#troubleshooting).
Change the canvas on the UI thread. Assign new IDs to copied parameters
and check their wires. After `SetSource`, refresh the Panels and save
the `.gh` file in Grasshopper. Rhino's Save command writes the `.3dm`.
