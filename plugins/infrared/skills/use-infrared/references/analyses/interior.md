# Interior daylight and energy

**Contents**

- [Daylight factor](#daylight-factor) · [Energy balance](#energy-balance)

Use the analysis ID as `analysis_type` or `analysisType`.
See [site layers](../inputs.md#which-analysis-uses-which-layer), [time windows](../inputs.md#weather-and-time-periods)
and [results](../results.md#rooms-and-points). For code see [Python](../python/reference.md#interior-rooms) and [TypeScript](../typescript/reference.md#interior-rooms).

## Daylight factor

### Purpose

Use beta `daylight-factor` for indoor illuminance as a percentage of open-sky illuminance
under a CIE overcast sky. Run one scene, an area or a saved city.

### Inputs

Use `read_gbxml` to supply rooms with windows in `analytical_model`, or
give `barriers` and `openings`. For a single request with `analytical_model`,
also give `sensor_points`. For an area, match each room to its building.
Without your own rooms, the area run can derive them from building meshes.

**Nested entities**

For `barriers`, `openings`, `context_geometry`, `sensor_surfaces` and `rooms`, put each
mesh's `coordinates` and `indices` in `geometry.payload`. Use `to_interior_entity` or `interior_entities`.
The SDK silently skips flat meshes here. Keep `ground_geometry` and `vegetation` flat.

TypeScript has no typed interior request. Pass a plain object with camelCase keys
at every level. Use `roomReflectances` and `analyticalModel` on the request and
`glazingTransmittance` on the window. The SDK sends kebab-case keys. The layer name stays `installations`.

**Geometry checks**

- Metres. Finite coordinates. Indices inside the array. Triangulated. One frame for all parts.
- Enclose the room. A missing wall is a hole that the sky pours through.
- Close it by vertex index: weld the room mesh. A room of separate, unwelded faces reads as open
  (values near the open-sky level, tens of percent), with no error.
- End the room at the inner face of the walls and slabs. A room that contains wall solids gives
  closed-cavity warnings and wrong values.
- Cover the floor with one pitch of points, and keep all points inside the room.
  The floor area is inferred from the points. A few stray points shift the mean.
- `get_area()` buildings are in the frame of the polygon corner. Your room may use another frame.
  Mixing them places the neighbours wrong, with no error.

Keep the wall behind the window. Place the opening in the wall plane, for example 1 cm inside.
Use the same frame for neighbours and the room. Include shading from trees, terrain and installations.

### Parameters

Use `DaylightFactorModelRequest`. For one building use `client.analyses.run_and_wait`.
Use `buildings` on a direct request or pass meshes to the area call. See the [Python room and gbXML example](../python/reference.md#interior-rooms).

| Field | Role |
|---|---|
| `barriers` | Walls and slabs. Categories `"wall"`, `"floor"` |
| `openings` | Windows, category `"window"`. Set the glass transmittance per opening |
| `rooms` | Optional closed volume for each room (category `"space"`) for room results |
| `sensor_points` | Your points. One value for each point |
| `sensor_surfaces` | Horizontal meshes (for example a roof). The model puts a grid on them. A facade is refused |
| `floors` | The storeys to calculate. Not with own sensors |
| `grid_size`, `analysis_height` | Sensor grid for floors: default 0.5 m and 0.8 m |
| `context_geometry` | Neighbours that cast shade. Without them the room reads too bright |
| `ground_geometry` | Terrain or ground meshes that cast shade, by ID |
| `installations` | Thin, two-sided meshes that block light, such as fins or screens, by ID |
| `room_reflectances` | `floor`, `walls`, `ceiling`: default 0.2, 0.5, 0.7 |
| `glazing_transmittance` | For a window without its own factor. Default 0.63 |
| `window_area` | Overrides the area for internal reflection. Each room uses its own window area by default. The floor estimate without rooms uses 2.0 m² |

If you send `sensor_points` and `sensor_surfaces`, the SDK refuses it. The `floors` and `buildings`
tiers need barriers with `category="floor"` and a position and rotation.

- `building_id` selects the target. `neighbour_shells` is an optional Boolean for surrounding shells.
- `sensor_range` gives `floor`, `start` and `end`. Leave it to the part splitter.
- `use_obb` selects oriented bounding boxes (default true). Optional `global_transform` follows each entity transform. Give `scale` (default 1), quaternion `rotation` (x, y, z, w, default identity) and `translation` (x, y, z).
- `floors` accepts indices or UUIDs. `window_area` accepts m² or a list of areas to sum.
- Use fractions from 0 to 1 for reflectance and transmittance. Solar-control glass lowers transmission. The model clamps out-of-range glass values.
- `daylight_bounces` takes 1 or 2. Omit it for split flux. Outside `ground_albedo` (0 to 1) acts only with bounces.

### Time period

None. No weather or sun position is necessary.

### Outputs

Keep `result.positions()` in metres from the origin with one XYZ triple per point,
the percentage readings and room tables.

`result.columns.values` gives each sensor value. `result.columns.room` identifies its room.
In TypeScript, each row in `result.rooms` gives `meanDf`, `medianDf`, `minDf`, `maxDf`
and `areaPctDfGe2` (area at 2 % or more). Read `windowArea` and `floorArea` in m².
The `irc` field gives the internally reflected component of the daylight factor, or `null`.
Each group in `result.groups` has `meanDf`.
For a saved city, use `await project.rooms("daylight-factor")`.

### How to read

Below about 1 % is dim, 1.5 to 4 % is normal and above 4 to 5 % is generous.
Values usually decrease away from the window. If they stay constant, check the room
geometry and the objects that block the light. The effect of neighbours varies by site.

Exterior obstructions can reflect sky light back through openings. A sealed room gives zero.
Windows in `barriers` become opaque. Check the opening mesh and per-window `glazing_transmittance` first.

### Limits

There is no sky selection, glare, direct sun, blind or window operation.
Even glass installations are opaque. Large floors can split into parts or fail.
Use `preview_parts` for an optional count and estimate. `PartsRunError` carries a schedule without a result.
Use `retry_from=exc.schedule` to retry failed parts only.

## Energy balance

### Purpose

Use beta `energy-balance` for annual heating and cooling need or for room temperatures
during a heat wave. The model uses hourly weather.

### Inputs

1. Give the location and a complete hourly year (8760 or 8784 values).
   For 8784 hours, pass the leap year with `year=`. The catalog has no
   future weather. Supply a morphed EPW with `parse_epw` or `parseEpw`.
2. On an area run the SDK makes rooms from each building mesh with `zoning={"mode": "storeys"}`
   (default) or `"perimeter-core"`. Your own rooms: `analytical_model=` (for example from
   `read_gbxml("office.xml", building="office")` for the matching area
   building ID). One building: `rooms` (closed volumes, category `"space"`),
   `barriers`, `openings`.
3. Set `energy_settings` with `EnergySettings(construction_preset="<id>", use_preset="<id>")`
   from `infrared_sdk`. Your values override the presets. `ENERGY_DEFAULT_*` warnings indicate defaults.
4. Set `energy_operation` and `energy_schedules` for operating hours.
5. Terrain, context and fixed `installations` shade the building. Energy
   treats the installations as opaque. The area and saved-city workflows
   read tree and ground layers. Their effect on energy is unverified.
   Do not add these layers to a single `execute()` request.

Keep room geometry nested as for daylight. Use `buildings` on `execute()` and
pass buildings to the area call for an area study. Use plain camelCase objects in TypeScript.
Keep `installations` as the layer name. Supply `terrain_alignment` for [terrain](../inputs.md#terrain-and-far-context) as needed.

### Parameters

Use `EnergyBalanceModelRequest.from_weather` with station rows or a parsed EPW.
Supply `latitude` and `longitude` in degrees. Use `year` to select the weather calendar.
Supply hourly `dry_bulb_temperature` (°C) and `global_horizontal_radiation` (Wh/m²).
Optional hourly columns include `direct_normal_radiation`, `diffuse_horizontal_radiation`
and `horizontal_infrared_radiation_intensity` (Wh/m²), `wind_speed` (m/s),
`atmospheric_station_pressure` (Pa) and `relative_humidity` (%).
The builder includes humidity for heat waves. With no pressure the model can
use `elevation` (station height in m). Check for gaps.

**Annual settings**

| Change | Field | Defaults |
|---|---|---|
| Insulation | `energy_settings.u_values`: `ext_wall`, `flat_roof`, `ground_floor`, `door`, `interior_wall`, `interior_floor` (W/m²K) | 0.28, 0.24, 0.28; `door` has no default, give one |
| Glazing | `energy_settings.glazing`: `u_value` (centre of glass, not the whole window), `shgc`, `frame_fraction`, `frame_u_value`, `edge_psi` | 1.1, 0.60, 0.30, 1.4, 0.06 W/mK |
| Use | `energy_settings.occupancy`: `heating_setpoint`, `cooling_setpoint`, `internal_gains` (all gains, W/m²), `ventilation_per_floor_area` (m³/(h·m²)) | 20 °C, 26 °C, 2.55, 0.85 |
| Air | `energy_settings.airtightness.n50` (air changes at 50 Pa; replaces `ach_infiltration`), `ach_infiltration`, `heat_recovery` (0–0.95, ventilation air only) | 0.10 1/h, 0 |
| Mass | `energy_settings.construction_class` (`very-light`, `light`, `medium`, `heavy`, `very-heavy`), or `internal_heat_capacity` (10,000–1,000,000 J/(m²·K) of floor) | `medium` |
| Presets | `energy_settings.construction_preset` (for example `at/pre-1919@1`), `energy_settings.use_preset` (`dwelling@2`, `office@2`, `school@2`, `retail@2`); `list_energy_presets()` | A value you give beside a preset wins |
| Schedules | `energy_operation` (`continuous` or `intermittent`, hours, `weekdays` or `all`); `energy_schedules`: hourly `heating_setpoint`, `cooling_setpoint`, `internal_gains_factor`, `ventilation_factor` (24 values, or weekday and weekend profiles) | Gains and ventilation are factors (1.0 = constant) |
| Zoning (area runs) | `zoning.mode` (`storeys` or `perimeter-core`), `zoning.storey_height`, `zoning.wwr` (per facing `n`, `e`, `s`, `w`), `zoning.perimeter_depth`, `zoning.min_core_width` | `storeys`, 3.0 m, 0.30, 4.57 m, 3.0 m |
| Context | `context_geometry`, `installations`; trees and ground materials in area runs and saved cities only | A single energy request does not use trees or ground materials |

Read preset IDs offline by `kind` and `title` in `list_energy_presets()["presets"]`.
Under `energy_settings` use finite values.

- Use non-negative U-values. Interior U-values must be positive. Glazing `shgc` and `frame_fraction` are 0 to 1. The frame and glass U-values use W/(m² K).
- Set `thermal_bridge_surcharge` in W/(m² K), minimum 0, default 0.05. Use `ground_level_z` in metres (default 0, tolerance 0.5 m) for ground contact. `ground_albedo` is 0 to 1, default 0.2.
- In Python `EnergySettings`, use `material` and `roof_material` for wall and roof solar absorptance.
  For a roof on a mesh, use `roof_material` on a Python `DotBimMesh`, `roof-material` in a Python mesh dictionary
  and `roofMaterial` in TypeScript.
- The model uses `medium` for an unknown construction class.
- Ventilation and infiltration rates cannot be negative. With `n50`, infiltration depends on wind and stack effect. Recovery acts on ventilation only.
- Keep `energy_operation`, `energy_schedules` and `zoning` at the top level. Continuous operation is the default. Intermittent operation needs `days` and `hours` with `0 <= start < end <= 24` in local legal time. Only duration counts.
- Apply operation first. Omitted schedules keep constants. Use 24 entries (hours 0–23) or `weekdays` and `weekend` lists. Null means off.
- Use 1–30 m for storey height, 0–1 for each facing ratio, 0.5–50 m for perimeter depth and 0–100 m for minimum core width. A narrower core joins the perimeter.

**Heat-wave controls**

Set `heat_wave` for this mode. Omitted blocks mean closed windows, no sun protection and no cooling.
The defaults below apply when you include a block.

| Operation | Field | Defaults |
|---|---|---|
| Night ventilation, window opening | `night_ventilation`: `mode` (`single-sided`, `cross`), `opening_fraction`, `opening_height`, `fan_ach`, `schedule`, `only_when_cooler`, `min_room_temperature` | single-sided, 0.1, 1.0 m, no fan, open 22:00–07:00, true, 20 °C |
| Blinds, shutters, film | `solar_shading`: `type` (`external-shutter`, `external-blind`, `internal-blind`, `film`), `schedule`, `close_above_irradiance` (W/m² on the glass), `orientations` (`n`, `e`, `s`, `w`) | external-blind, closed 09:00–19:00, no limit, every side |
| Room air conditioner | `cooling`: `type` (`portable-single-hose`, `portable-dual-hose`, `split`, `ideal`), `capacity` (W), `setpoint`, `schedule`, `rooms`, `eer`, `exhaust_flow` | portable-single-hose, 2600 W, 26 °C, every hour, every room |
| Wall, roof, floor build-up | `layers.wall`, `layers.roof`, `layers.floor`: each 1–20 layers inside to outside, with `thickness` (m), `conductivity`, `density`, `specific_heat` | |
| Occupant | `comfort`: `air_speed`, `clothing`, `metabolic_rate` | 0.1 m/s, 0.5 clo, 1.0 met |
| Other | `hourly_profile`, `initial_mass_temperature`, `moisture_gains` | profile on by default |

Use these typical ranges as guidance. The model can accept values outside them.

- `warm_up_days` defaults to 7 (usually 3–60, rounded). `heating` defaults to false. `initial_mass_temperature` uses the warm-up result or a supplied °C value (usually 10–40). `moisture_gains` defaults to 2 g/(h m²) of floor (usually 0–100).
- Comfort ranges are 0–5 m/s, 0–3 clo and 0.7–4 met.
- Use local standard time and share schedules from 0 to 1 with the same daily or weekly shape. Null means zero. Night opening fraction is 0–1. Usual opening height is 0.1–5 m and fan rate 0–30 per hour. The operative temperature control has a 1 K dead band.
- `solar_shading.fc` is the transmitted share (0–1). Defaults in the listed device order are 0.15, 0.25, 0.65 and 0.5. `applies_to` takes `all` (default), `roof` or `facade`. Use 0–1500 W/m² for the usual threshold. Film stays closed and refuses a threshold or schedule.
- Usual cooling ranges are 500–7000 W and 20–30 °C. Ideal cooling has no capacity limit. In the listed order `eer` defaults to 2.6, 2.6, 3.5 and 3.0 W/W (usually 1.5–6 at 35 °C). `exhaust_flow` defaults to 250, 0, 0 and 0 m³/h (usually 0–600). Select rooms by zone ID.
- Each construction layer needs thickness (usually 0.001–2 m), conductivity (0.01–5 W/(m K)), density (0.5–5000 kg/m³) and specific heat (50–5000 J/(kg K)). Layers set mass and time lag. U-values stay separate. Omitted elements use the construction class.

### Time period

Supply the full year even for heat waves. A partial year can pass construction and fail area preview.
The default heat wave uses the hottest seven days. Alternatively supply `start` and `end`
as MM-DD within one year, excluding February 29. Include both days, up to 31 days.

### Outputs

- For annual energy, `client.run_area_and_wait(eb, polygon, buildings=...)` returns an `EnergyAreaResult`.
  Call `result.buildings()` for a dictionary of columns with one row per building.
  The columns are `building_id`, `zones`, `floor_area_m2`, `heating_kwh`, `cooling_kwh`,
  `heating_eui`, `cooling_eui`, `monthly_heating_kwh` and `monthly_cooling_kwh`.
  Both EUI values are NaN for a building with no zone.
- Saved city: `project.update(payloads=[eb], ...)`; select the layer by [period](../saved-city.md#read-and-export).

Read annual and monthly kWh for zones and buildings. EUI gives annual kWh/m².
Heat-wave mode leaves annual values NaN. Read `heat_wave.hourly` for hourly profiles.

### How to read

In Python, each summary array in `result.heat_wave` follows `zone_ids` order.
In TypeScript, read the fields on `result.heatWave`, such as `zoneIds`,
`peakAirTemperature`, `peakOperativeTemperature` and `airKelvinHoursAbove26`.

- `peak_air_temperature` and `peak_operative_temperature` give peaks in °C.
  You can also read peak SET, PET and UTCI.
- `air_kelvin_hours_above_26` gives kelvin-hours. It sums the excess above 26 °C each hour.
  For hours above 26 °C, count values above 26 in `result.heat_wave.hourly["air_temperature"]`
  for each zone. `hot_nights` counts nights.
- `tm59_night_hours` counts night hours. `en16798_hours_above` counts
  hours above the category II adaptive limit.
  See also `tm59_night_share_pct` and `en16798_kelvin_hours_above`.
- `saturation_day` gives the day of saturation or NaN.
- `set_kelvin_hours_worst_7_days` measures SET above 30 °C over the worst week.

### Limits

Keep one building whole. A separate storey loses heat through its slabs.
Use need to compare designs. Delivered energy also depends on boilers, heat pumps or chillers.
Annual runs give no hourly room temperatures, window opening or blinds.
`energy_schedules.ventilation_factor` changes air flow only. It does not model an open window. Heat-wave mode supports one room cooling configuration.

The hourly profile is on by default. Set `hourly_profile=False` to skip
it. The annual zone and building values are NaN in heat-wave mode.
For large runs, the SDK can omit hourly profiles and keep zone summaries.
Check for `ENERGY_HEATWAVE_HOURLY_CAPPED`. Use a shorter window or
a smaller area if you need hourly values.

Profiles are omitted above 25,000,000 for rooms × hours × 7.
A missing TypeScript profile leaves the hour count undefined.
Read saved rooms with `project.rooms("energy-balance")`.
