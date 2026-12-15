# Interior: energy balance (`energy-balance`)

The heating and cooling energy **need** of each room (zone) of each building. Beta. It is not
delivered energy: no boiler, heat pump or chiller efficiency applies. Call code:
[../python/interior.md](../python/interior.md).

**Use SDK 1.3 for this workflow.** The hourly model refuses the monthly
request from 1.0.0. Keep monthly and hourly results separate.

## Inputs (SDK 1.3)

1. Weather: one year of hourly data (8760 or 8784 values) and the location.
   `EnergyBalanceModelRequest.from_weather(parse_epw("site.epw"), latitude=..., longitude=...)` fills them.
   For 8784 hours, pass the leap year with `year=`. You can also use
   a full year of station records. In TypeScript, pass
   `weather: client.weather.parseEpw(text)` or `weatherData` with `dateFilters`.
2. Rooms: on an area the SDK makes them from each building mesh: `zoning={"mode": "storeys"}`
   (default) or `"perimeter-core"`. Your own rooms: `analytical_model=` (for example from
   `read_gbxml("office.xml", building="office")` for the matching area
   building ID). One building: `rooms` (closed volumes, category `"space"`),
   `barriers`, `openings`.
3. `energy_settings=EnergySettings(...)`: presets (`construction_preset`, `use_preset`;
   `list_energy_presets()` lists them), U-values, glazing, occupancy, airtightness. All optional.
   A value that you give beside a preset wins.
4. `energy_operation` and `energy_schedules`: when the building runs.
5. Terrain, context and fixed `installations` shade the building. Energy
   treats the installations as opaque. The area and saved-city workflows
   read tree and ground layers. Their effect on energy is unverified.
   Do not add these layers to a single `execute()` request.

## Check the room inputs

The 1.1 previews introduced these settings for the hourly workflow.
SDK 1.0 used a different model. Set these fields under `energy_settings`.

| Field | What to check |
|---|---|
| `construction_preset`, `use_preset` | For example `at/pre-1919@1` with `office@2`, `dwelling@2`, `school@2` or `retail@2`. |
| `u_values` | Include `interior_wall` and `interior_floor` where needed. There is no stated default for `door`. |
| `glazing` | `u_value` is the centre-of-glass value. The frame is separate. The default `edge_psi` is 0.06 W/(m K). |
| `occupancy` | Use `internal_gains` and `ventilation_per_floor_area` in place of separate gains and `ach_natural`. |
| `airtightness.n50` | Air changes per hour at 50 Pa replace `ach_infiltration` (default 0.10 per hour). |
| `heat_recovery` | Ventilation air only. Range 0 to 0.95, default 0. |
| `construction_class` | `very-light`, `light`, `medium` (default), `heavy` or `very-heavy`. A specified `internal_heat_capacity` of 10,000 to 1,000,000 J/(m² K) overrides the class. |

Keep `energy_operation`, `energy_schedules` and `zoning` at the top
level. Gain schedules are factors. The default storey height is 3 m
and `wwr` is 0.30 per facing. For `perimeter-core`, `perimeter_depth`
defaults to 4.57 m and `min_core_width` to 3 m.

## Run and price

- Area: `client.run_area_and_wait(eb, polygon, buildings=...)` gives an `EnergyAreaResult`
  (TypeScript: cast the result to `EnergyAreaResult`). `result.buildings()` gives one row for each building.
- Saved city: `project.update(payloads=[eb], ...)`; `project.rooms("energy-balance")` reads it.
- `preview_area` gives a rough price (10 rooms for each building). `exact=True` gives the price that
  the run bills.

## Rules

- Keep one building whole. A single storey sent alone loses heat through its slabs.
- Use the result to compare designs. The older monthly method in the public guide uses different inputs.

## Heat-wave mode (since 1.2, preview)

Set `heat_wave=HeatWave(...)` to get hourly room results in place of
annual energy. The default window is the hottest 7 days. Choose up to
31 days within one year. Use `night_ventilation` for open windows,
`solar_shading` for blinds or shutters, `cooling` for room units and
`layers` for wall, roof and floor construction. See the
[design parameters](../design-parameters.md#5-rooms-heat-wave-week-operations).

| Heat-wave input | Choices |
|---|---|
| `night_ventilation.mode` | `single-sided` (default) or `cross`. The default `min_room_temperature` is 20 °C. |
| `solar_shading.type` | `external-blind` (default), `external-shutter`, `internal-blind` or `film` |
| `cooling.type` | `portable-single-hose` (default), `portable-dual-hose`, `split` or `ideal` |
| `layers.wall`, `layers.roof`, `layers.floor` | Give 1 to 20 layers for each part, from inside to outside. |

Read `EnergyAreaResult.heat_wave` in Python or `heatWave` in TypeScript.

- Peak room air and operative temperatures, SET, PET and UTCI.
- **Kelvin-hours (air) above 26 and 31 °C.** Each hour contributes the
  temperature excess. Hot nights count nights with room air above 26 °C.
- TM59 night hours and `tm59_night_share_pct`. EN 16798-1 gives hours
  above the category II adaptive limit and `en16798_kelvin_hours_above`.
- `saturation_day` gives the day the room air saturates, or NaN if it does not.
- `set_kelvin_hours_worst_7_days` measures SET above 30 °C over the worst week.

The hourly profile is on by default. Set `hourly_profile=False` to skip
it. Jobs with more than 500 rooms return no hourly profile.
