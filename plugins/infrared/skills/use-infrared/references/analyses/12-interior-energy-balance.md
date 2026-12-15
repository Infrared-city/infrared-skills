# Interior: energy balance (`energy-balance`)

The hourly model gives heating and cooling need in kWh/m² per year
for each zone. The buildings table gives kWh per building. The result
excludes boiler, heat pump and chiller efficiency. This model is in beta.
See the [Python example](../python/interior.md).

## Inputs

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

## Check the room inputs

Set these fields under `energy_settings`.

| Field | What to check |
|---|---|
| `construction_preset`, `use_preset` | Read `list_energy_presets()["presets"]` offline. Choose each `id` by `kind` and `title`. |
| `u_values` | Include `interior_wall` and `interior_floor` where needed. There is no stated default for `door`. |
| `glazing` | `u_value` is the centre-of-glass value. The frame is separate. The default `edge_psi` is 0.06 W/(m K). |
| `occupancy` | Give total `internal_gains` in W/m² and `ventilation_per_floor_area` in m³/(h·m²) of floor area. |
| `airtightness.n50` | Air changes per hour at 50 Pa replace `ach_infiltration` (default 0.10 per hour). |
| `heat_recovery` | Ventilation air only. Range 0 to 0.95, default 0. |
| `construction_class` | `very-light`, `light`, `medium` (default), `heavy` or `very-heavy`. A specified `internal_heat_capacity` of 10,000 to 1,000,000 J/(m² K) overrides the class. |

Keep `energy_operation`, `energy_schedules` and `zoning` at the top
level. Gain schedules are factors. The default storey height is 3 m
and `wwr` is 0.30 per facing. For `perimeter-core`, `perimeter_depth`
defaults to 4.57 m and `min_core_width` to 3 m.

## Run and price

- For annual energy, `client.run_area_and_wait(eb, polygon, buildings=...)` returns an `EnergyAreaResult`.
  Call `result.buildings()` for a dictionary of columns with one row per building.
  The columns are `building_id`, `zones`, `floor_area_m2`, `heating_kwh`, `cooling_kwh`,
  `heating_eui`, `cooling_eui`, `monthly_heating_kwh` and `monthly_cooling_kwh`.
  Both EUI values are NaN for a building with no zone.
- Saved city: `project.update(payloads=[eb], ...)`; select the layer by [period](../saved-city.md#read-and-export).
- For the planned job count, use `preview_area` with `exact=True`.

## Rules

- Keep one building whole. A single storey sent alone loses heat through its slabs.
- Use energy need to compare designs. Equipment efficiency affects actual consumption.

## Heat-wave mode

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

The hourly profile is on by default. Set `hourly_profile=False` to skip
it. The annual zone and building values are NaN in heat-wave mode.
For large runs, the SDK can omit hourly profiles and keep zone summaries.
Check for `ENERGY_HEATWAVE_HOURLY_CAPPED`. Use a shorter window or
a smaller area if you need hourly values.

### TypeScript example

TypeScript has no typed interior request. Pass a plain object with camelCase keys
at every level, including `analyticalModel` and `energySettings`. The SDK sends
kebab-case keys. The layer name stays `installations`.
Set `RUN_BUDGET` to the approved token cap. Use a full year of weather even for
a short heat wave. If the profile is absent, the hour count is `undefined`.
Read saved rooms with `await project.rooms("energy-balance")`.

```ts
import { InfraredClient, initializeCore } from "@infrared-city/infrared-sdk";

await initializeCore();
const client = new InfraredClient({ apiKey: process.env.INFRARED_API_KEY });
const budget = Number(process.env.RUN_BUDGET ?? 0);
const latitude = 48.208, longitude = 16.371;
const polygon = { type: "Polygon" as const, coordinates: [[
  [16.371, 48.208], [16.372, 48.208], [16.372, 48.209],
  [16.371, 48.209], [16.371, 48.208],
] as [number, number][]] };
const buildings = await client.buildings.getBuildingsInArea(polygon);
const [station] = await client.weather.getWeatherFileFromLocation(latitude, longitude, 100);
console.log(station.uuid);
const period = { start: { month: 1, day: 1, hour: 0 }, end: { month: 12, day: 31, hour: 23 } };
const weatherData = await client.weather.filterWeatherData(station.uuid, { period });
const payload = {
  analysisType: "energy-balance", latitude, longitude, weatherData,
  dateFilters: { period }, zoning: { mode: "storeys" }, heatWave: {},
} as const;
const plan = await client.previewArea(polygon, { payload, buildings, exact: true });
console.log(plan.plannedJobCount, plan.estimatedCostTokens);
if (!Number.isSafeInteger(budget) || budget <= 0 || !(plan.estimatedCostTokens <= budget)) {
  throw new Error("Check the energy plan and budget");
}
const result = await client.runAreaAndWait(payload, polygon, { buildings, maxTokens: budget });
console.log(result.warnings);
const wave = result.heatWave;
if (!wave) throw new Error("No heat-wave result");
const hourly = wave.hourly;
wave.zoneIds.forEach((id, z) => {
  const air = hourly?.airTemperature.subarray(z * wave.hours, (z + 1) * wave.hours);
  console.log(id, wave.peakAirTemperature[z], air?.filter(t => t > 26).length);
});
```
