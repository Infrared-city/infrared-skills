# Run Infrared in Grasshopper

Start with one Python 3 component in Rhino 8 and one small site.
Sky view factor needs neither weather nor a time window. Use it to check
the [model and the drawing](#model-and-drawing) first.

For selected objects in the Rhino ScriptEditor, see [Rhino](rhino.md).

## Contents

- [Load the SDK](#load-one-copy-of-the-sdk) · [Site and cost](#check-the-site-and-the-cost) · [Responsive canvas](#keep-the-canvas-responsive)
- [Model and drawing](#model-and-drawing) · [Troubleshooting](#troubleshooting)

## Load one copy of the SDK

All Python 3 components in a Rhino session share one process. The first
import selects the SDK for the others. Check `infrared_sdk.__version__`
and `infrared_sdk.__file__` in Rhino.

Use [the Python install command](../install.md#python) with Rhino's
own Python. A system install can give you a package that Rhino cannot
load. For Rhino 8 on macOS, replace `python` with
`~/.rhinocode/py39-rh8/python3.9 -I`. On Windows use the `python.exe`
in the Rhino `py39-rh8` folder. Add `--target ~/infrared-rh8-libs`
on macOS, or give the full path of a separate folder on Windows.
Use one folder per Rhino Python version.

Copy [grasshopper_component.py](snippets/grasshopper_component.py)
to your script path. For a shared install, call its `load_sdk()` before
other SDK imports in each component. Restart Rhino after an upgrade if
an open component already loaded the SDK.

## Check the site and the cost

Set `INFRARED_API_KEY` in the environment that starts Rhino.
`InfraredClient()` reads it there. A Grasshopper Panel saves its text
in the shared definition. Use Panels for months, hours and legend limits.

1. Prepare the polygon and meshes. Draw them together and check north,
   scale and ground level. See [model inputs](../byo-inputs.md).
2. Pick the [analysis](../analyses-at-a-glance.md). For weather, read the
   site EPW or choose a [nearby station](../python/weather-and-time.md).
   Use the same weather for all variants.
3. For an area run, call `client.preview_area(polygon, payload=request,
   buildings=buildings, exact=True)` with the same inputs as the run.
   Show `would_bill_jobs` and check `estimated_cost_tokens` against the budget.
4. Start the [area run](../python/quickstart.md) on a change from OFF
   to ON. Save accepted job IDs in `on_accepted` for recovery after a crash.
   An `AreaRunError` means the map is incomplete. Keep the results of
   other variants and check [recovery options](../python/errors-and-retries.md).
5. Read the grid or get the surface render buffers before you close the
   client. Keep these data for a second draw.

For wind and pedestrian wind comfort, omit terrain. Both ignore
`terrain_alignment` and move raised buildings to z = 0. Check
[terrain](../analyses/11-terrain-and-context.md) for other analyses.
For [interior daylight](../python/interior.md), use a building job.
Include nearby objects that shade the windows.

## Keep the canvas responsive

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

A failed draw used to lose the paid result. The example now keeps the
completed job in `scriptcontext.sticky` until `finish` succeeds. Fix the
drawing and solve again with the same inputs. See [common problems](#troubleshooting).

## Model and drawing

Put [rhino_site.py](snippets/rhino_site.py) and the
[mesh and conduit helpers](snippets/grasshopper_mesh.py) together on
the Python search path in Rhino.
The [texture and statistics helpers](snippets/grasshopper_texture.py)
also work outside Rhino with NumPy.

### Check the model

1. Set the site origin at the south-west corner of the polygon bounds.
   Use `SiteFrame` to convert model units to metres and turn the model
   to true north. Check x east, y north and z up. Use `to_model` to
   reverse the change when you draw. If the model has an
   [EarthAnchorPoint](rhino.md#read-the-selection), use `SiteFrame.from_anchor`.
2. Use `aoi_polygon` for a rectangular site. The polygon, trees and ground
   materials use WGS84 longitude and latitude. Buildings, terrain and
   context use site metres. See [input formats](../byo-inputs.md).
3. Give each building a stable, unique ID. Combine the mesh parts of one
   Brep with `Append`. Keep buildings that touch separate. Welding them
   together can remove a wall you want to measure.
4. Call `building_entry` for each mesh. It copies whole arrays, splits
   quads, rounds site coordinates to millimetres and calls `clean_mesh`.
   Inspect open shells. Cleaning can correct the direction of a closed
   solid but cannot close a missing wall.
5. Check the triangle count. Default meshing can split a flat panel into
   many triangles. Simplify flat panels and distant hills. Keep the full
   height of neighbours that cast shade.

### Add trees and ground

Use List Access for the trees, ground outlines and material names.
Keep each outline with its material when you sort or filter a list.
Use the same `frame` and `polygon` as the buildings.

- For a tree circle, use the centre and twice the radius. Supply the
  height separately. For a solid, use the height of its bounding box
  and check the crown width in plan.
- For each ground patch, use one simple closed polyline. Split a patch
  around holes first. An outer loop alone fills a courtyard.
  Give one material for all patches or one per patch.

Use an XYZ triple for `centre` and a list of XYZ arrays for `outlines`.
Give the tree height and circle radius in model units. These [site helpers](snippets/rhino_site.py)
return the [SDK layers](../byo-inputs.md#trees) in longitude and latitude.

```python
from rhino_site import ground_materials, tree_feature

x, y, _ = frame.to_site([centre])[0]
tree = tree_feature(polygon, (x, y), height * frame.k, 2 * radius * frame.k)
vegetation = {"tree-a": tree}
rings = [frame.to_site(points)[:, :2] for points in outlines]
ground = ground_materials(polygon, rings, materials)
```

Draw the tree crowns and colour the patches by material. Check for gaps
and overlaps. For [models that use these layers](../analyses-at-a-glance.md),
pass `vegetation=vegetation` and `ground_materials=ground` to both
the preview and the run. Include both layers in `inputs["fp"]`.

### Read the result

For ground, follow the [grid guide](../interpretation/grid-conventions.md).
Use the [class legend](../interpretation/wind-results.md) for wind comfort.

For walls and roofs, call `result.columns.render_buffers()` before
closing the client. A stored result can need the original `layout`.
Use `columns.has_value(i)` to check a cell. Zero can be a real value.

| If you need | Use |
|---|---|
| Area, mean and peak by building | `result.building_aggregates` |
| Values in a selected region | `columns.physical_values()` and `building_stats(columns, mask)`. The helper uses full cell areas, including at edges. |
| A wall scale unaffected by bright roofs | `wall_limit(buf)` on valid wall cells. Use one scale for all variants. |
| Cell positions | [Surface frames and cell centres](../surface-results-integration.md) |

### Draw large results

Repeated calls from Python to Rhino for each point can take minutes.
Use `make_mesh` to copy contiguous arrays in bulk. Check the counts.
For small models, `colour_mesh` builds the colour list once. Keep the
vertex order after you assign colours. `Compact()` can change it.

For a ground map, use one rectangle or give the terrain planar texture
coordinates. Set v = 0 at the south edge. `write_png` flips the rows
once. A second flip puts the north end of the grid in the south.

For a large facade, draw the outline and use a texture for the cells.
This avoids two triangles per cell.

1. Give `facade_atlas` the render buffers, colour table and limits.
   Use 256 RGB colours and one extra colour for missing data.
2. For each page, save the image with `write_png`. Pass its positions
   and texture coordinates to `page_mesh(frame, pos, uv)`.
3. Check a cell centre on each side of the building. If colours bleed
   across edges, check the repeated border around each surface. The
   packer groups similar orientations, uses power-of-two image sizes
   and fills empty space with the page mean colour.

### Preview and bake

Grasshopper preview shows vertex colours. For textures, use one
`IRConduit` per component and Rhino's Rendered mode. Empty and disable
the old conduit before you enable a replacement.

Keep the raw result before you bake. Store the PNG files beside the
`.gh` file so that the materials can find them later. Use one white
material per page with `SetBitmapTexture` and `MaterialFromObject`.
Tag each object with the component ID and variant. On a new bake,
replace only objects with both tags. Check the return value of `AddMesh`.
Before you add a mesh, set the `ir-output` user string on its attributes
so that [Rhino selection](rhino.md) skips it.

## Troubleshooting

A successful job can still put a plausible map in the wrong place.
Show the site, buildings and result together before you report values.

### Before you run

- If Rhino cannot load the SDK, check that you used [Rhino's Python](#load-one-copy-of-the-sdk).
- Clean each building separately. After `clean_mesh`, set
  `mesh_cleaning="off"` on the surface request to avoid a second pass.
  Check the facade outline. If it disappears, leave cleaning on.
- Read `result.columns.render_buffers()` before `client.close()`. Keep
  the buffers for drawing so the preview can run after the client closes.

### The component

| Symptom | Likely cause | What helps |
|---|---|---|
| New methods are missing | Another component imported a different SDK first | Check the version and file path. Use one install and restart Rhino. |
| Opening a file starts a paid job | Run was saved ON | Record the initial value. Start on the next OFF to ON change. |
| The canvas freezes | The solve waits for the server | Wait on a worker. Use the UI thread for the document and drawing. |
| A slider moves but the old map stays | The component keeps the last result | The example returns empty outputs for changed inputs. Also clear any display conduit. |
| Each progress update runs downstream components | Each update schedules a solve | Repaint the label. Schedule one solve at the end. |
| Rhino crashes while drawing | Two components draw at once | Share one lock. If it is busy, schedule a later solve. |
| The Layers panel crashes on Mac | A loop calls `Layers.Modify` | Report hidden layers and let the user show them. |
| `ActiveDoc` is missing | A new Mac file can have no active document | Find the intended document in `OpenDocuments()`. |
| “Unable to cast” in SDK mode | A standard output such as `Param_Mesh` | Use `ScriptVariableParam`. Build replacement parameters before removing old ones in `BeforeRunScript`. |
| The geometry input is a GUID | The input has no type hint | Look it up in `scriptcontext.doc` first, then in the Rhino document. |
| A nested layer gives the wrong objects | A name matches several layers | Pass the layer object to `FindByLayer`. |

### The result

| Symptom | Likely cause | What helps |
|---|---|---|
| Buildings miss the grid | Wrong units, axes or origin | Check metres, z up and the south-west corner of the site bounds. |
| Wind ignores the hill | Wind and PWC use flat ground | Omit terrain. Look for `WIND_GEOMETRY_MOVED_TO_GROUND`. |
| Wind has seams | Check the merge settings | Use the default [directional blend](../analyses/01-wind-speed.md). |
| A large building fails | Check `FACADE_BUILDING_TOO_LARGE` | Increase `surface_grid_size` and preview again. |
| Walls look dark | Bright roofs set the scale | Choose one scale from wall cells across variants. |
| Many faces have zero direct sun | They face away from the sun or touch other solids | Check orientation and contact before changing geometry. |
| Room daylight is near zero | Missing openings or a low sensor plane | Check windows in the wall plane and `analysis_height` against sill height. |
| Room daylight is very high | Light enters through gaps | Close the room from floor to slab. Check neighbouring shade. |
| The mesh has spikes | A bulk copy was incomplete | Check vertex and face counts. |
| Grid lines cover the legend labels | Grasshopper previews the label planes | Give Text Tag 3D planes parallel to World XY. Hide the plane output preview. |
| Textures disappear | The preview shows vertex colours only | Use a conduit or bake and switch to Rendered mode. |
| An old result still appears | Its conduit is active | Clear the items and disable the old conduit. |
| Bake returns `Guid.Empty` | Invalid mesh | Check `IsValidWithLog()` for degenerate faces. Retry from the saved result. |

### If an agent drives Rhino

Open a model first. Give `rhinocode script` an absolute path.
Change the canvas on the UI thread. Assign new IDs to copied parameters
and check their wires. After `SetSource`, refresh the Panels and save
the `.gh` file in Grasshopper. Rhino's Save command writes the `.3dm`.
