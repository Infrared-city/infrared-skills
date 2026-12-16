# SketchUp

**Contents**

- [Setup](#setup) · [Read the model](#read-the-model) · [Coordinates](#coordinates)
- [Run](#run) · [Draw results](#draw-results) · [Check results](#check-results)
- [Troubleshooting](#troubleshooting)

## Setup

Let the user click a site. Send nearby buildings to a small Python
service and draw the returned map on one face. The SDK in the service
handles tiling, uploads, retries, polling and result decoding.

The [Ruby example](snippets/sketchup.rb) contains
geometry, polling, drawing and packaging examples. It has **not been
tested in SketchUp**. Supply the service client and result handler.

Start with the [FastAPI app](https://github.com/Infrared-city/infrared-skills/tree/sdk-1.3-preview/cookbook/apps/python-fastapi).
Test its sample site first. The app accepts footprints. To send real
meshes, add an optional `meshes: dict | None = None` field to
`SiteRequest` in [main.py](https://github.com/Infrared-city/infrared-skills/tree/sdk-1.3-preview/cookbook/apps/python-fastapi/main.py).
In `site_buildings`, return `site.meshes` when supplied, before the
footprint and public data paths. Use this path for preview and run.
The app includes model fields in the request hash.

For one user, run the service locally. Set `INFRARED_API_KEY` in its
environment. For a hosted service, add [sign-in and limits](../architecture-patterns.md#users-and-storage).
Give the extension only the service URL and the user's token. Use
HTTPS with certificate checks and set connection and read timeouts.

## Read the model

Export one closed mesh per top-level group or component. Apply all
   nested transforms before you convert units. For each face, convert
   signed indices to zero-based indices. Add the number of vertices
   already in the mesh when you join faces.

## Coordinates

SketchUp stores inches even when it displays metres. Read `Latitude`,
`Longitude` and `NorthAngle` from `model.shadow_info`. If both coordinates
are zero, confirm the location in Model Info before you continue.

1. Convert the click to metres and rotate to true north. The Ruby
   example takes the angle in radians. SketchUp supplies degrees.
2. Use `site_bounds` for the square around the click. Pass the model
   origin in `[lon, lat]` and the bounds to [`site_box`](../python/reference.md#coordinates-and-geometry)
   in your Python service. Pass `[0, 0]` as `corner_en` to `face_arrays`.
   Convert the vertices in the service with the SDK helpers in that example.

Use the clicked ground as the height reference. Keep negative x and y
   for neighbours west or south of the site. They can still cast shade.
   For slopes, check [terrain support](../inputs.md#terrain-and-far-context).

## Run

1. Send `polygon`, `analysis`, `params` and `meshes` to `POST /runs` on a Run action.
   Save `run_id`. For an optional estimate use the same body with `POST /preview`.

2. Poll `GET /runs/{id}` from a timer. A sleep loop freezes SketchUp.
   Stop the timer on completion or error.

## Draw results

1. Read `result.json` and `result.png` under that run. Use the returned
   grid bounds with `lon_lat_to_local` at the model origin to get the
   south-west point and size in metres.
   Pass them to `draw`. A sampled JSON grid has fewer rows and columns
   but the same bounds.
2. Place the PNG with its bottom left at the south-west point.
   A single textured face keeps SketchUp responsive. Group it and
   label the [legend](../results.md#legends-and-colour-scales) with the unit.
   Exclude JSON `null` cells from statistics.

**Alternative displays**

For a temporary display, use [`Sketchup::Overlay`](https://ruby.sketchup.com/Sketchup/Overlay.html)
in SketchUp 2023 or later. Load one colour ramp with `id = view.load_texture(image_rep)`.
Pass its ID and one UV per point to
[`view.draw(GL_TRIANGLES, points, texture: id, uvs: uvs)`](https://ruby.sketchup.com/Sketchup/View.html#draw-instance_method).
These texture options are available from SketchUp 2020.
For permanent meshes, use `EntitiesBuilder` or `fill_from_mesh`.
Convert 3D Tiles before import. These alternatives are not yet tested in SketchUp.

## Check results

Mark the four image corners with different colours. Check each corner
against its model point after [`position_material`](https://ruby.sketchup.com/Sketchup/Face.html#position_material-instance_method).

Rotate model north and check the overlay again. Courtyards should still
line up. If the result rotates away, check the inverse transform.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| The panel disappears on Mac | `STYLE_UTILITY` hides the panel when SketchUp loses focus | Return to SketchUp or use [`STYLE_WINDOW`](https://ruby.sketchup.com/UI/HtmlDialog.html#initialize-instance_method). |
| The first callback fails | The dialog has no matching Ruby callback | Register `callback` with [`add_action_callback`](https://ruby.sketchup.com/UI/HtmlDialog.html#add_action_callback-instance_method) before you show the dialog. Call `sketchup.callback(...)` from JavaScript. |
| Selecting a tool crashes SketchUp | Selection runs inside a dialog callback | Start the tool on the next timer tick. |
| Reload adds another toolbar | Registration runs again | Guard it with `file_loaded?`. |
| A reopened dialog shows old results | The callback kept a local value | Read current module state in the callback. |
