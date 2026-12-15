# Show a ground map in SketchUp

Let the user click a site. Send nearby buildings to a small Python
service and draw the returned map on one face. The SDK in the service
handles tiling, uploads, retries, polling and result decoding.

The [Ruby example](snippets/sketchup.rb) contains
geometry, polling, drawing and packaging examples. It has **not been
tested in SketchUp**. Supply the service client and result handler.

## Connect the service

Start with the [FastAPI app](../recipes/python-fastapi-app.md).
Test its sample site first. The app accepts footprints. To send real
meshes, add an optional `meshes: dict | None = None` field to
`SiteRequest` in [main.py](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook/apps/python-fastapi/main.py).
In `site_buildings`, return `site.meshes` when supplied, before the
footprint and public data paths. Use this path for preview and run.
The app includes model fields in the request hash.

For one user, run the service locally. Set `INFRARED_API_KEY` in its
environment. For a hosted service, add [sign-in and limits](../recipes/persistence-and-users.md).
Give the extension only the service URL and the user's token. Use
HTTPS with certificate checks and set connection and read timeouts.

## Locate the model

SketchUp stores inches even when it displays metres. Read `Latitude`,
`Longitude` and `NorthAngle` from `model.shadow_info`. If both coordinates
are zero, confirm the location in Model Info before you continue.

1. Convert the click to metres and rotate to true north. The Ruby
   example takes the angle in radians. SketchUp supplies degrees.
2. Use `site_bounds` for the square around the click. Pass the model
   origin in `[lon, lat]` and the bounds to [`site_box`](../geospatial-crs.md#d-a-cad-or-bim-model-in-local-metres)
   in your Python service. Pass `[0, 0]` as `corner_en` to `face_arrays`.
   Convert the vertices in the service with the SDK helpers in that example.
3. Export one closed mesh per top-level group or component. Apply all
   nested transforms before you convert units. For each face, convert
   signed indices to zero-based indices. Add the number of vertices
   already in the mesh when you join faces.
4. Use the clicked ground as the height reference. Keep negative x and y
   for neighbours west or south of the site. They can still cast shade.
   For slopes, check [terrain support](../analyses/11-terrain-and-context.md).

## Run and draw

1. Send `polygon`, `analysis`, `params` and `meshes` to `POST /preview`.
   Show the token estimate. After the user accepts, send the same
   body to `POST /runs` and save the returned `run_id`.
2. Poll `GET /runs/{id}` from a timer. A sleep loop freezes SketchUp.
   Stop the timer on completion or error.
3. Read `result.json` and `result.png` under that run. Use the returned
   grid bounds with `lon_lat_to_local` at the model origin to get the
   south-west point and size in metres.
   Pass them to `draw`. A sampled JSON grid has fewer rows and columns
   but the same bounds.
4. Place the PNG with its bottom left at the south-west point.
   A single textured face keeps SketchUp responsive. Group it and
   label the [legend](../recipes/rendering-results-well.md) with the unit.
   Exclude JSON `null` cells from statistics.

Rotate model north and check the overlay again. Courtyards should still
line up. If the result rotates away, check the inverse transform.

## Dialog problems

| Symptom | Cause | Fix |
|---|---|---|
| The panel disappears on Mac | A utility window moves behind the model | Use `STYLE_DIALOG`. |
| The first callback fails | `window.sketchup` is still loading | Wait until it is available. |
| Selecting a tool crashes SketchUp | Selection runs inside a dialog callback | Start the tool on the next timer tick. |
| Reload adds another toolbar | Registration runs again | Guard it with `file_loaded?`. |
| A reopened dialog shows old results | The callback kept a local value | Read current module state in the callback. |
