# Sky, views, sunlight and solar energy

**Contents**

- [Sky view factor](#sky-view-factor) · [View-out](#view-out) · [Direct sun hours](#direct-sun-hours)
- [Daylight availability](#daylight-availability) · [Solar radiation](#solar-radiation)

Use the analysis ID as `analysis_type` or `analysisType`.
See [site layers](../inputs.md#which-analysis-uses-which-layer), [time windows](../inputs.md#weather-and-time-periods)
and [results](../results.md#facades-and-roofs). For code see [Python](../python/reference.md#sun-and-solar) and [TypeScript](../typescript/reference.md#sun-and-solar).

## Sky view factor

### Purpose

Use `sky-view-factors` to measure the share of visible sky.

### Inputs

Supply buildings and optional trees. Trees always use leaf-on values. Installations, including glass, are opaque.

### Parameters

`SvfModelRequest` needs only the analysis ID. Latitude and longitude are optional. See `exclude_downward` for surface runs.

Use the [sensor fields](../inputs.md#sensors). The default is a 1 m ground grid.
Choose `analysis_surfaces` (`facades`, `roofs` or `all`) or `sensor_points` with optional `sensor_normals`.
`surface_grid_size` defaults to 2 m (minimum 0.25 m). `surface_offset` defaults to 0.1 m (minimum 0).
Use [terrain and context](../inputs.md#terrain-and-far-context) for relief and distant shade.

### Time period

None. Python refuses time and weather fields. The sky view does not change with season.

### Outputs

One percentage per cell or point. Zero means closed sky. A value of 100 means open sky.

### How to read

Check the building positions if every value is 100. One run covers all seasons for the same geometry.

### Limits

An open sky can still give hours of shade when a building blocks the sun. Use direct sun hours to check this.

## View-out

### Purpose

Use experimental `view-out` to check what a person can see from a facade cell.

### Inputs

Use buildings, trees, installations, terrain and context. Overlay trees and targets to check obstruction.

- Supply your own park or water polygons as `areas`. Public data has no park or sea layer.
  In `layers`, use named GeoJSON polygons in longitude and latitude.
  Give objects as `landmarks` with mesh IDs and coordinates in local metres.
- For a tower, keep it in `buildings` and give its landmark the same ID.
  With two IDs, the building hides the landmark, and the run warns
  `VIEW_LANDMARK_OVERLAPS_BUILDING`.

### Parameters

Use `ViewOutModelRequest`. Only `analysis_surfaces="facades"` is valid (default).
Use [surface spacing, offset and cleaning](../inputs.md#sensors). Location fields are optional.

- `outputs` accepts `composition`, `areas` and `landmarks`. If omitted on an area or city run, it selects the supplied targets without composition. A request without targets or outputs fails.
- Use `view_areas` and `view_landmarks` on a request. Single jobs take ID-to-mesh mappings in metres. Area runs and projects can also place GeoJSON targets. Use flat shapes for polygons and meshes for towers.
- `feature_reach_m` (`featureReachM`) defaults to 2,500 m from the target bounds. Use a positive distance or `None` for all targets. A saved city keeps this setting until you change it.

### Time period

None. No weather data is necessary.

### Outputs

Read the IDs from `view_result.named_columns` or `project.stats()`.
Each column holds a float32 array. NaN means no value.
`columns.physical_values()` gives only the first measure.

Composition gives shares of sky, terrain, buildings and vegetation, open space below the horizon and median distance in metres.
A target gives its share of the 120° × 90° view. A landmark also gives the visible share of its silhouette.
A saved city keeps one facade layer per measure. Omit `colours`.

### How to read

A distant tower can have a fully visible silhouette but occupy little of the view.
Check the column and target ID. Covered sensors and sensors facing straight up or down have no reading.
See the [view-out notebook](https://github.com/Infrared-city/infrared-skills/blob/sdk-1.3-preview/cookbook/notebooks/10_view_out.ipynb).
Use identical buildings and polygon to attach [wall temperatures](heat.md#wall-surface-temperature).

### Limits

Keep at most 16 targets per tile across both kinds. Check `VIEW_TARGET_OUT_OF_REACH`.
Increasing feature reach alone can omit intervening obstacles. Include them in `context_geometry`
and extend `context_reach_m`. Target count and sensor spacing affect the plan.
See the view-out calls in [Python](../python/reference.md#view-out) and [TypeScript](../typescript/reference.md#view-out).

## Direct sun hours

### Purpose

Use `direct-sun-hours` to measure time in direct sun.

### Inputs

Use buildings, trees and opaque installation shapes. Include tall neighbours beyond the site. No weather array is necessary.

### Parameters

Use `SolarModelRequest` with `latitude` (−90 to 90°), `longitude` (−180 to 180°) and `time_period`.
`accuracy` is `standard` by default. Choose `precision` for finer rays and a longer run.
The model ignores the optional `fast` flag. New surface runs exclude downward readings by default.

Use the [sensor fields](../inputs.md#sensors). The default is a 1 m ground grid.
Choose `analysis_surfaces` (`facades`, `roofs` or `all`) or `sensor_points` with optional `sensor_normals`.
`surface_grid_size` defaults to 2 m (minimum 0.25 m). `surface_offset` defaults to 0.1 m (minimum 0).
Use [terrain and context](../inputs.md#terrain-and-far-context) for relief and distant shade.

### Time period

The daily window includes the start and end hours on each selected date.
Only hours with the sun above the horizon can count as direct sun.

### Outputs

Total hours of direct sun per ground cell, facade or roof cell, or point.

### How to read

Divide by the number of selected days for mean hours per day.
Divide by the number of selected hours for the fraction in sun.
High summer exposure can increase heat stress.

### Limits

The model does not subtract cloud cover. Compare totals only for equal windows.
If low sun lights streets behind towers, check terrain and far shade.

## Daylight availability

### Purpose

Use `daylight-availability` to measure how often a point gets enough daylight.

### Inputs

Supply buildings and location. Leaf-off trees let more light through. Installation transmittance affects shade. No weather array is necessary.

### Parameters

Use `SolarModelRequest` with `latitude` (−90 to 90°), `longitude` (−180 to 180°) and `time_period`.
`accuracy` is `standard` by default. Choose `precision` for finer rays and a longer run.
The model ignores the optional `fast` flag. New surface runs exclude downward readings by default.

Use the [sensor fields](../inputs.md#sensors). The default is a 1 m ground grid.
Choose `analysis_surfaces` (`facades`, `roofs` or `all`) or `sensor_points` with optional `sensor_normals`.
`surface_grid_size` defaults to 2 m (minimum 0.25 m). `surface_offset` defaults to 0.1 m (minimum 0).
Use [terrain and context](../inputs.md#terrain-and-far-context) for relief and distant shade.

### Time period

Night hours are removed. A day is valid. Use a season to see the effect of winter or summer.

### Outputs

The share of time with enough daylight in percent for each cell or point. If the sun stays below the horizon for the full window, all values are 0 %.
Check for `DAYLIGHT_NO_SUN_HOURS`.

### How to read

Compare the same dates and hours. Pair with direct sun hours. Annual results can hide seasonal changes.

### Limits

This percentage gives no illuminance in lux. Use [daylight factor](interior.md#daylight-factor) for an indoor overcast sky.

## Solar radiation

### Purpose

Use `solar-radiation` to measure incident energy and panel yield.

### Inputs

Use direct and diffuse radiation from a station or EPW. Include buildings, trees and nearby shade.
North of 23.5° N, leaf-off trees let more sun through from November to March.
Ground material sets reflectance under each sensor. A feature `albedo` of 0 to 1 overrides it. Without a material use 0.2.

### Parameters

Use `SolarRadiationModelRequest.from_weatherfile_payload` with `latitude` and `longitude` in degrees,
`time_period` and hourly `direct_normal_radiation` and `diffuse_horizontal_radiation` in Wh/m².
Set surface fields on `SolarRadiationModelBaseRequest`.

Use the [sensor fields](../inputs.md#sensors). The default is a 1 m ground grid.
Choose `analysis_surfaces` (`facades`, `roofs` or `all`) or `sensor_points` with optional `sensor_normals`.
`surface_grid_size` defaults to 2 m (minimum 0.25 m). `surface_offset` defaults to 0.1 m (minimum 0).
Use [terrain and context](../inputs.md#terrain-and-far-context) for relief and distant shade.

Give each panel or array a separate ID in `installations`. Use the `pv`
material preset. Set `pv-efficiency` from 0 to 0.4 or keep the default
of 0.18. One face is sufficient. Both sides get sensors. Meshes are in metres from the south-west corner of the
bounding box of the polygon.

`pv_only` defaults to false. With true an area run gives panel yield only,
one job per tile with panels and no grid. No panels gives `PV_ONLY_NO_PANELS`.

### Time period

Use the same window for weather and request. Use a full year for annual yield.

### Outputs

Read kWh/m² per cell or point over the window. `result.pv_yield` (`pvYield`) groups panels by ID.
Without a PV installation there is no panel yield.

### How to read

- Read `result.pvYield` in TypeScript. Each entry gives `yield-kwh` for
  both sides together. Each side gives `mean-irradiation` (kWh/m²),
  `area-m2` and `yield-kwh`. The front gets more sun. DC yield excludes
  inverter, cable and temperature losses.
- Dense layouts can give a coarser sensor grid on all panels of the
  same tile. Check `step-m` and `coarsened`.
- Both sides receive reflected light. A panel flat on a roof can get very
  little light on the back. A bright roof can increase the back yield of a
  tilted panel. For a one-sided panel, use `front`.
- Panels also shade the ground and facades. `lists-omitted` means the
  sensor lists are missing. `entries-omitted` means some panels are missing
  from the total. Check `PV_YIELD_ENTRIES_OMITTED` before you sum yields.

### Limits

Energy differs from power in W/m² and from hours of sun. Check location, season and window length before you infer shade.
Draw panels and buildings together. Check both panel positions and clearance above the roof.
See the [Python panel example](../python/reference.md#sun-and-solar) and [TypeScript panel example](../typescript/reference.md#sun-and-solar).
