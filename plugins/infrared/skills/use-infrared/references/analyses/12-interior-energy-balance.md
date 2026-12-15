# Interior: energy balance (`energy-balance`)

The heating and cooling energy **need** of each room (zone) of each building. Beta. It is not
delivered energy: no boiler, heat pump or chiller efficiency applies. Call code:
[../python/interior.md](../python/interior.md).

**Needs SDK 1.3.** SDK 1.0 sent a monthly method. The server refuses it now. The 1.3 model is an
hourly room model, and its results are not comparable with the monthly 1.0 results.

## Inputs (SDK 1.3)

1. Weather: one year of hourly data (8760 or 8784 values) and the location.
   `EnergyBalanceModelRequest.from_weather(parse_epw("site.epw"), latitude=..., longitude=...)` fills them.
   TypeScript: `weather: parseEpw(text)` (or `weatherData`) and `dateFilters` in the input.
2. Rooms: on an area the SDK makes them from each building mesh: `zoning={"mode": "storeys"}`
   (default) or `"perimeter-core"`. Your own rooms: `analytical_model=` (for example from
   `read_gbxml("office.xml")`). One building: `rooms` (closed volumes, category `"space"`),
   `barriers`, `openings`.
3. `energy_settings=EnergySettings(...)`: presets (`construction_preset`, `use_preset`;
   `list_energy_presets()` lists them), U-values, glazing, occupancy, airtightness. All optional.
   A value that you give beside a preset wins.
4. `energy_operation` and `energy_schedules`: when the building runs.
5. Trees, terrain, context and ground materials of the area shade the buildings (area run and
   saved city only).

## Run and price

- Area: `client.run_area_and_wait(eb, polygon, buildings=...)` gives an `EnergyAreaResult`
  (TypeScript: cast the result to `EnergyAreaResult`). `result.buildings()` gives one row for each building.
- Saved city: `project.update(payloads=[eb], ...)`; `project.rooms("energy-balance")` reads it.
- `preview_area` gives a rough price (10 rooms for each building). `exact=True` gives the price that
  the run bills.

## Rules

- Keep one building whole. A single storey sent alone loses heat through its slabs.
- Use the result to compare designs. The older monthly method in the public guide uses different inputs.

## Heat-wave week (1.3)

`heat_wave=HeatWave(...)` runs an hourly room model for one week (default:
the hottest 7 days) with night ventilation, blinds or shutters, a room air
conditioner and wall build-ups, and returns per-room peak temperatures,
hours above 26 and 31 °C, hot nights, TM59 and EN 16798 hours. It replaces
the annual values. Fields and outputs: [design-parameters](../design-parameters.md#5-rooms-heat-wave-week-operations--13).
