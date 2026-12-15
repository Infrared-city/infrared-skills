# Breaking changes from SDK 1.x to 1.3

| Code or data from SDK 1.x | What to do in SDK 1.3 |
|---|---|
| Public packages from PyPI (1.0) or npm (1.1) | [Install the test releases](install-1.3.md) and check the package in the host. |
| Monthly energy requests | The service refuses them. Use the hourly room model with location and a full year of hourly weather. Recompute the baseline. |
| `solar_model`, `thermal_model`, `global_transform`, `system-efficiency`, `unzoned-interior-b` | Remove these inputs. Unknown fields fail validation. |
| Indoor `spatial_volumes`, `target` and `exterior_ground_reflectance` | Use `rooms`, `building_id` and `ground_albedo`. |
| `opening_factor`, `floor_index` or `floor_uuid` | Use `glazing_transmittance` and a list such as `floors=[0]`. |
| `emit_cell_tris=True`, `SurfaceTriangles` or `SurfaceSensorGrid.triangles()` | Use `result.columns.render_buffers()` or `surfaceRenderBuffers(columns)`. |
| `transport="json"` for area runs | The SDK uses binary and warns `TRANSPORT_JSON_REMOVED`. Remove the option. |
| 1.0 schedules or schedules from the JSON route | `SCHEDULE_FROM_OLDER_SDK` prevents a retry. Start a fresh run. |
| Saved cities from 1.1 test builds | Rebuild from the inputs. Use `client.project` for 3D tiles. |
| An edit with no variant changed `live` | It creates a named variant. Set `variant="live"` only to edit the live design. |
| Wind speed outside (0, 30] m/s or direction outside 0–360° | Correct the input before submission. Use whole degrees. |
| Wind with `terrain_alignment` | Wind uses height above ground and ignores this option. |
| Wind and pedestrian comfort baselines | Recompute with blended fields. Check the price of comfort runs again. |
| Default thermal physics | The default is `advanced`. Set `standard` explicitly to keep that tier. Check roof and ground materials. |
| Local shade only | Check `far_context`. Tall buildings can affect results at a distance. |
| Tree feature collections and building parts | Trees now count. Check tree sizes, building IDs and the height of the highest part after a merge. |
| Reuse of 1.0 jobs | Changed job keys mean the first repeat costs money once. Thermal runs can include 36 hours of weather history. Local wind also has 12-hour UTC windows. |
| `preview_area` or `previewArea` as a full plan | The default is a fast estimate. Request `exact` and await the TypeScript call. |
| Tile limits, `max_workers`, `job_timeout` or `batch_submit` | Remove these controls. Use `max_tokens` for cost and `area_timeout` for time. |
| Jobs above the cap treated as failures | Check `not_sent` or `notSent` on an update. An area run can stop after earlier analyses have started. |
