# Use selected buildings in Rhino

Use the Python 3 ScriptEditor to read a selection from the open model.
For a component with inputs and a Run toggle, use [Grasshopper](grasshopper.md).

## Read the selection

1. [Install the SDK](grasshopper.md#load-one-copy-of-the-sdk).
   Save [rhino_site.py](snippets/rhino_site.py) and
   [grasshopper_mesh.py](snippets/grasshopper_mesh.py) in one folder.
   Add that folder and the SDK folder to the Python search path.
   Set `INFRARED_API_KEY` in the environment that starts Rhino.
2. In Rhino, set `EarthAnchorPoint` at a known point on the ground.
   Give its longitude, latitude and the direction of true north.
   The point can be anywhere on the site.
3. Select one closed mesh, solid Brep or solid extrusion per building.
   Include the neighbours that cast shade. Leave out terrain and results.
4. Use the [site polygon](../python/quickstart.md#site-inputs) for the study.
   Keep the same polygon for all variants. Read the model on the UI thread.

```python
import Rhino
from grasshopper_mesh import selected_buildings
from rhino_site import SiteFrame

doc = Rhino.RhinoDoc.ActiveDoc
unit = Rhino.RhinoMath.UnitScale(doc.ModelUnitSystem, Rhino.UnitSystem.Meters)
frame = SiteFrame.from_anchor(polygon, doc.EarthAnchorPoint, unit)
buildings = selected_buildings(doc, frame)
```

The helper places the anchor with `lon_lat_to_local` from the south-west
corner of the polygon bounds. It uses the anchor height in the model as
ground level. Check the selection over the polygon in plan. Check the
height of one building in elevation.

## Preview the cost

Pass only the polygon and mesh data to a worker. For example, check
sky view factor on the facades. This call starts no simulation.

```python
from infrared_sdk import InfraredClient, SvfModelRequest
from infrared_sdk.analyses.types import AnalysesName

request = SvfModelRequest(
    analysis_type=AnalysesName.sky_view_factors, analysis_surfaces="facades"
)
with InfraredClient() as client:
    plan = client.preview_area(polygon, payload=request, buildings=buildings, exact=True)
    print(plan.would_bill_jobs, plan.estimated_cost_tokens)
```

Check warnings and the budget before a [run](../python/quickstart.md#preview-and-run).
Use the same inputs. Read the [surface buffers](../surface-results-integration.md)
while the client is open. Use `frame.to_model` on the positions before
you [draw in Rhino](grasshopper.md#draw-large-results).

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| The result has a constant offset | The anchor was used as the site origin | Use the same polygon for the frame, preview and run. Check the anchor base point. |
| A building looks too small | The drawing and document units differ | Measure a known edge in Rhino. Correct the model scale before the preview. |
| A later selection includes an old result | A baked mesh looks like a building | Set the object attribute user string `ir-output` to `result` or `context` when you bake. The helper skips both. |
| A script tool returns no cost after a warning | The tool drops standard output when it receives error output | In a separate Python process, use `contextlib.redirect_stderr(sys.stdout)` around the preview. Keep the warnings. |
