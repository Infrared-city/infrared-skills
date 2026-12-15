# Troubleshoot Grasshopper

Start with the [component](grasshopper.md) and [drawing guide](grasshopper-geometry-and-drawing.md).
A successful job can still put a plausible map in the wrong place.
Show the site, buildings and result together before you report values.

**Never block Rhino's UI thread.** A run can take minutes; one blocking
wait freezes Rhino for the whole run. Wait on a worker and draw on the UI thread.

## Before you run

- Install the SDK with Rhino's own `pip`. On an ARM Mac we saw `uv`
  select x86_64 wheels that Rhino could not load.
- Clean each building separately. After `clean_mesh`, set
  `mesh_cleaning="off"` on the surface request to avoid a second pass.
  Check the facade outline. If it disappears, leave cleaning on.
- Read `result.columns.render_buffers()` before `client.close()`. Keep
  the buffers for drawing so the preview can run after the client closes.

## The component

| Symptom | Likely cause | What helps |
|---|---|---|
| New methods are missing | Another component imported an old SDK first | Check the version and file path. Use one install and restart Rhino. |
| Opening a file starts a paid job | Run was saved ON | Record the initial value. Start on the next OFF to ON change. |
| The canvas freezes | The solve waits for the server | Wait on a worker. Use the UI thread for the document and drawing. |
| Each progress update runs downstream components | Each update schedules a solve | Repaint the label. Schedule one solve at the end. |
| Rhino crashes while drawing | Two components draw at once | Share one lock. If it is busy, schedule a later solve. |
| The Layers panel crashes on Mac | A loop calls `Layers.Modify` | Report hidden layers and let the user show them. |
| `ActiveDoc` is missing | A new Mac file can have no active document | Find the intended document in `OpenDocuments()`. |
| “Unable to cast” in SDK mode | A standard output such as `Param_Mesh` | Use `ScriptVariableParam`. Build replacement parameters before removing old ones in `BeforeRunScript`. |
| The geometry input is a GUID | The input has no type hint | Look it up in `scriptcontext.doc` first, then in the Rhino document. |
| A nested layer gives the wrong objects | A name matches several layers | Pass the layer object to `FindByLayer`. |

## The result

| Symptom | Likely cause | What helps |
|---|---|---|
| Buildings miss the grid | Wrong units, axes or origin | Check metres, z up and the south-west corner of the site bounds. |
| Wind ignores the hill | Wind and PWC use flat ground | Omit terrain. In 1.3, look for `WIND_GEOMETRY_MOVED_TO_GROUND`. |
| Wind has seams | The 1.0 merge crops overlaps | Use [directional blending](../analyses/01-wind-speed.md). It is the default in 1.3. |
| A large building fails | Its sensors cannot split across jobs | Increase `surface_grid_size` and preview again. |
| Walls look dark | Bright roofs set the scale | Choose one scale from wall cells across variants. |
| Many faces have zero direct sun | They face away from the sun or touch other solids | Check orientation and contact before changing geometry. |
| Room daylight is near zero | Missing openings or a low sensor plane | Check windows in the wall plane and `analysis_height` against sill height. |
| Room daylight is very high | Light enters through gaps | Close the room from floor to slab. Check neighbouring shade. |
| The mesh has spikes | A bulk copy was incomplete | Check vertex and face counts. |
| Textures disappear | The preview shows vertex colours only | Use a conduit or bake and switch to Rendered mode. |
| An old result still appears | Its conduit is active | Clear the items and disable the old conduit. |
| Bake returns `Guid.Empty` | Invalid mesh | Check `IsValidWithLog()` for degenerate faces. Retry from the saved result. |

## If an agent drives Rhino

Open a model first. Give `rhinocode script` an absolute path.
Change the canvas on the UI thread. Assign new IDs to copied parameters
and check their wires. After `SetSource`, refresh the Panels and save
the `.gh` file in Grasshopper. Rhino's Save command writes the `.3dm`.
