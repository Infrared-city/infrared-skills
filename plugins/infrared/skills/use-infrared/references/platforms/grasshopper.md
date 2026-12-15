# Run Infrared in Grasshopper

Start with one Python 3 component in Rhino 8 and one small site.
Sky view factor needs neither weather nor a time window. Use it to check
the [model and the drawing](grasshopper-geometry-and-drawing.md) first.

## Load one copy of the SDK

All Python 3 components in a Rhino session share one process. The first
import selects the SDK for the others. When a new component seems to use
an old API, check `infrared_sdk.__version__` and `infrared_sdk.__file__`.

For a new component, put these lines at the top.

```python
#! python 3
# r: infrared-sdk==1.0.0
```

For several components, install once with Rhino's Python. A system install
can give you a wheel for a different Python version or CPU. Use a separate
folder for each Rhino Python version. This example is for macOS.

```bash
~/.rhinocode/py39-rh8/python3.9 -I -m pip install --upgrade \
    --target ~/infrared-rh8-libs infrared-sdk==1.0.0 pyproj
```

On Windows use the `python.exe` in the Rhino `py39-rh8` folder.
Copy [grasshopper_component.py](../../../../../../cookbook/snippets/grasshopper_component.py)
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
   buildings=buildings)` with the same inputs as the run. Show
   `would_bill_jobs` and check the price against the budget.
4. Start the [area run](../python/quickstart.md) on a change from OFF
   to ON. Save accepted job IDs in `on_accepted` for recovery after a crash.
   An `AreaRunError` means the map is incomplete. Keep the results of
   other variants and check [recovery options](../python/errors-and-retries.md).
5. Read the grid or get the surface render buffers before you close the
   client. Keep these data for a second draw.

For wind and pedestrian wind comfort, omit terrain. In 1.3, both ignore
`terrain_alignment` and move raised buildings to z = 0. Check
[terrain](../analyses/11-terrain-and-context.md) for other analyses.
For [interior daylight](../python/interior.md), use a building job.
Include nearby objects that shade the windows.

## Keep the canvas responsive

A direct wait blocks the canvas. A worker that edits the document can
crash Rhino. The [component example](../../../../../../cookbook/snippets/grasshopper_component.py)
splits the work. Supply three functions.

| Function | Thread | Work |
|---|---|---|
| `prepare(comp, inputs)` | UI | Copy the model and settings into a snapshot. |
| `run_analysis(ctx, stage)` | Worker | Open a client, get weather, run, read the result and close the client in `finally`. |
| `finish(comp, result, inputs)` | UI | Draw and return the output dictionary. |

Set `inputs["run"]` from the toggle. Set `inputs["fp"]` from the geometry,
location, analysis settings, weather and SDK version. Keep keys and
display settings out of this identifier. With the same inputs, a new
OFF to ON change can redraw the last result.

The first solve records the toggle. This prevents a saved ON value from
starting a paid run when the file opens. Progress updates repaint the
label. The worker schedules a solve on the UI thread when it finishes.

A failed draw used to lose the paid result. The example now keeps the
completed job in `scriptcontext.sticky` until `finish` succeeds. Fix the
drawing and solve again with the same inputs. See [common problems](grasshopper-pitfalls.md).
