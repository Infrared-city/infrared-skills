# Wind

**Contents**

- [Wind speed](#wind-speed) · [Pedestrian wind comfort](#pedestrian-wind-comfort)

Use the analysis ID as `analysis_type` or `analysisType`.
See [site layers](../inputs.md#which-analysis-uses-which-layer), [time windows](../inputs.md#weather-and-time-periods)
and [results](../results.md#ground-grids). For code see [Python](../python/reference.md#wind) and [TypeScript](../typescript/reference.md#wind).

## Wind speed

### Purpose

Use `wind-speed` for a flow field near pedestrian height under one incoming wind.

### Inputs

Supply building meshes and optional trees. The model uses a solid box of fixed size
at each tree position. Tree size and species do not change the box.
The wind model ignores `ground_geometry`. The SDK lowers raised
geometry to flat ground, keeps towers on podiums and puts trees at z = 0.
Check `WIND_GEOMETRY_MOVED_TO_GROUND`. Ground materials and facade finishes have no effect.
Python accepts `terrain_alignment` values `as-is` (default) and `to-ground` for older wind requests.
Neither value changes how the SDK places the geometry.

### Parameters

Use `WindModelRequest`. Both wind inputs are required.

| Field | Type | Note |
|---|---|---|
| `wind_speed` | float | `> 0` and `<= 30` m/s at 10 m. Keep the fractional part of the speed |
| `wind_direction` | int | Meteorological: 0 = from north, 90 = from east. Use whole degrees from 0 to 360. The SDK refuses fractions |
| `latitude`, `longitude` | degrees | Required to place trees. Area runs set both values for each tile |

### Time period

One snapshot. No weather array or date is necessary.

### Outputs

One ground grid in m/s. Overlapping tiles blend along the wind direction.

### How to read

A bearing of 270° means wind from the west. Keep fractional speeds from an EPW mean.
Keep calm cells separate from missing cells. Use [the wind scale](../results.md#legends-and-colour-scales).

### Limits

The model clips buildings at 100 m. The SDK drops installations with a warning.
A screen alone cannot change the wind. Run several directions to study exposure.
For a yearly comfort class use [pedestrian wind comfort](#pedestrian-wind-comfort).

## Pedestrian wind comfort

### Purpose

Use `pedestrian-wind-comfort` to classify pedestrian conditions with one selected standard.

### Inputs

Supply [building meshes](#wind-speed), optional trees and an hourly wind record.
The comfort model also uses a fixed solid box for each tree on flat ground.
It ignores terrain and `terrain_alignment`.
Keep each speed in m/s with its direction in degrees. Check the station and file name.

### Parameters

Use `PwcModelRequest`. Give both lists and a criterion.
With trees, supply `latitude` and `longitude` in degrees. Area runs set both for each tile.

- `criteria` (`PwcCriteria`): `vdi_3787`, `lawson_1970`, `lawson_2001`, `lawson_lddc`, `davenport`,
  `nen_8100_comfort`, `nen_8100_safety`. Wire/TypeScript strings use hyphens (`lawson-lddc`, `vdi-3787`).
- `wind_speed` and `wind_direction` are lists with one value per hour, of equal length.
  At least two speeds must be above 0 m/s for the Weibull fit.

### Time period

Use a full year for a yearly check. Filter the weather with a time period to
select the record. A summer record gives summer classes only.

### Outputs

The ground grid contains class codes. Read `result.legend[i]` for a valid code `i`.
`result.safety` is a separate annual check. It includes the share of hours above a limit and the safety class.

| Criteria (Python enum / wire string) | Safety speed | Fails when | `classes` |
|---|---|---|---|
| `lawson_lddc` / `lawson-lddc` | 15 m/s | more than 0.022 % of hours | pass, fail |
| `lawson_2001` / `lawson-2001` | 15 m/s (S15), 20 m/s (S20) | more than 0.023 % of hours | pass, S15, S20 (worst wins) |
| `davenport` / `davenport` | 15.1 m/s | 0.01 % of hours or more | pass, fail |
| `nen_8100_comfort`, `nen_8100_safety` / `nen-8100-comfort`, `nen-8100-safety` | 15 m/s | at least 0.05 % (limited), at least 0.30 % (dangerous) | none, limited, dangerous |
| `vdi_3787` / `vdi-3787` | 15 m/s | 0.01 % of hours or more | pass, danger-not-excluded |
| `lawson_1970` / `lawson-1970` | none | no layer: `safety` is `None` | |

Read `exceedance` as percentages by speed, row and column. The ratio is
exceedance divided by the limit. A ratio of 1 is at the limit. NaN means no value.
`class_codes` indexes `classes`. Zero means pass and 255 means no value.
`labels` gives names and `None` for missing cells. See [Python](../python/reference.md#wind)
and [TypeScript](../typescript/reference.md#wind) for GeoTIFF export.

### How to read

The SDK blends overlapping wind fields. Check for missing fields and calm hours.
The legend lists only present classes. Match names across runs before you compare.
Keep the criterion and weather fixed. Exclude NaN and building footprints.
Report the area share per class or the mode. Use discrete colours.
A comfortable cell can fail the safety check. Lawson comfort has no class S.
`nen_8100_safety` gives a storm check in the main grid too.

### Limits

The safety layer comes with the area result archive and appears in `to_dict()`.
A direct synchronous response, an older server or `lawson_1970` can give no layer.
Check warnings for missing fields. A fallback can change both maps.
The same height and installation limits apply as for wind speed.
