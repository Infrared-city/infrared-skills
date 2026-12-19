# Interior: daylight factor (`daylight-factor`)

Daylight at points inside a room, in % of the open-sky illuminance, under a CIE overcast sky.
Beta. It needs no time and no weather. For API and SDK users only (SDK 1.3 or later).
It runs as a single job on one building, or on an area. Call code: [../python/interior.md](../python/interior.md).

## Method

The default is the fast hybrid method (split flux). `daylight_bounces=1` or `2` traces the light
that the room surfaces and the ground outside reflect: slower. `ground_albedo` (0 to 1) acts only
with `daylight_bounces`.

## Inputs (single job)

| Field | Role |
|---|---|
| `barriers` | Walls and slabs. Categories `"wall"`, `"floor"` |
| `openings` | Windows, category `"window"`. Glazing is read only from here |
| `rooms` | Optional closed volume for each room (category `"space"`) for room results |
| `floors` | The storeys to calculate: `floors=[0, 1]` (index) or `floors=["uuid"]` |
| `sensor_points` | Your points. One value for each point |
| `sensor_surfaces` | Horizontal meshes (for example a roof). A facade is refused |
| `grid_size`, `analysis_height` | Sensor grid on floors: default 0.5 m and 0.8 m |
| `context_geometry` | Neighbours that cast shade. Without them the room reads too bright |
| `room_reflectances` | `floor`, `walls`, `ceiling`: default 0.2, 0.5, 0.7 |
| `glazing_transmittance` | Light transmittance of a window, 0 to 1. Default 0.63 |
| `window_area` | Optional override of the window area. Default: from the `openings` mesh |
| `building_id` | The one `buildings` entry to grid |

The SDK refuses `sensor_points` together with `sensor_surfaces`.
SDK 1.3 removes `floor_index` and `floor_uuid`: use `floors`. The service still accepts the old
`floor-index` and `floor-uuid` fields with an `INPUT_RENAMED` warning.
Other 1.3 names: `spatial_volumes` is `rooms`, `opening_factor` is `glazing_transmittance`,
`target` is `building_id`.

## Nested entities

Interior entities are nested: `{"geometry": {"payload": {"coordinates", "indices"}}}`.
A flat mesh in a nested field is skipped with no error, and the room reads wrong.
Convert with `to_interior_entity` (one mesh) and `interior_entities` (a dict of meshes).
`ground_geometry` and `vegetation` stay flat.

## Geometry rules

- Metres. Finite coordinates. Triangulated. One frame for all parts.
- Enclose the room. A missing wall is a hole that the sky pours through.
- Weld the room mesh. Separate, unwelded faces read as open (tens of percent), with no error.
- End the room at the inner face of the walls and slabs.
- Cover the floor with one pitch of points, all inside the room. Stray points shift the mean.
- Do not put a window in `barriers`: it is then opaque.
- A sealed room or a room with no openings gives exactly 0. That is the answer.

## Area run

`run_area_and_wait(df, polygon, buildings=...)` makes rooms from each building mesh (or takes your
`analytical_model` rooms or `sensor_points`). It sends one job for each tile with buildings, more
for a tile with very many sensor points. Each job is billed. The result is one
`DaylightFactorResult`: one group for each building. Points in no building give `DAYLIGHT_POINTS_OUTSIDE`.

## Limits and cost

- A large building is split into parts of about 300,000 points. Each part is one billed job.
  `client.analyses.preview_parts(request)` shows the parts and the price first.
- A failed part raises `PartsRunError`. Send only the failed parts again with `retry_from=exc.schedule`.

## Result

`result.columns` has `x`, `y`, `z`, `values` (%), `room` and `validity` for each sensor.
`result.rooms` gives mean, median, min, max and the area at 2 % or more for each room.
A room sensor above 100 % has no value. Read the field: below about 1 % is dim, 1.5 to 4 % is
normal, above 4 to 5 % is generous. Values fall off away from the window. A uniform field in a room
with openings means that the geometry did not reach the model.
