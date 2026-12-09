# Wind results

Grid layout (cell pitch, NaN, row/column orientation, legend bounds, scenario diffs, GeoTIFF export) is shared across analyses — see [grid-conventions.md](grid-conventions.md). This file covers wind units, classes, and gotchas.

## wind-speed

Returns a 2-D grid (`physical_grid()`) of wind magnitude in **m/s** at pedestrian level (~1.5 m) for one (speed, direction) inflow.

| m/s | Feel |
|---|---|
| < 1.5 | Calm, may feel stagnant in heat |
| 1.5–3.5 | Comfortable |
| 3.5–6 | Breezy |
| > 6 | Strong / uncomfortable for sitting |

`wind_speed` payload field is a **`float`** in m/s (`> 0` and `<= 30` in SDK 1.3; `>= 0` in 1.0) — pass an EPW-derived mean as-is; truncating 3.9 to 3 shifts every cell by −23 %. `wind_direction` is a whole-degree `int`. Values outside 0–360 wrap. A fractional bearing is rejected at construction.

**Pitfalls:** single-direction snapshot (run several to estimate annual exposure); `wind_direction=270` means wind **from** the west; NaN ≠ zero. In SDK 1.3, `run_area_and_wait` and `merge_area_jobs` use directional blending by default so tile seams do not appear (on SDK 1.0, pass `strategy="directional_blend", wind_direction_deg=...`) — see [`../analyses/01-wind-speed.md`](../analyses/01-wind-speed.md).

## pedestrian-wind-comfort (PWC)

Returns a 2-D grid where each cell is a **comfort class code** (class names are in `result.legend`) (0 = best, higher = worse), under one of several criteria. Each criterion bins the *probability* (over the weather time series) that wind speed at that cell exceeds a fixed threshold; the class is the worst bin a cell falls into.

### Classes — Lawson LDDC

Lawson LDDC is a good default to communicate to users.

| Class | Index | Activity / feel |
|---|---|---|
| A | 0 | Sitting: calm, suitable for prolonged stationary use |
| B | 1 | Standing: light breeze, brief stops |
| C | 2 | Strolling: moderate flow |
| D | 3 | Business walking: windy, marginal for lingering |
| E | 4 | Uncomfortable: not suitable for stationary use |

The letters are the SDK class labels. The standard LDDC names above are for reading. The labels at run time are in `result.legend`: print them and use them in your legend.

The SDK output range is `int 0–4` for PWC. **For default reporting, anything class E is flagged as a hotspot.**

**Pitfalls:** values are class indices, not speeds — don't average; use mode or area-share. Frequency-based over the weather time series — re-running with summer-only vs annual weather shifts classes.

### Safety layer (SDK 1.3 preview)

`result.safety` is the yearly wind safety check, next to the comfort classes (it does not change them).
A cell fails when the share of hours per year above the safety speed (15 m/s; 15 and 20 m/s for Lawson
2001) is over the limit of the criteria. Read `safety.class_codes` with `safety.classes` (`pass`/`fail`,
`pass`/`S15`/`S20`, or NEN 8100 `none`/`limited`/`dangerous`), and `safety.ratio` (1 = at the limit) for a
colour scale. Report safety next to comfort, not inside it: a cell can be class B for comfort and still
fail safety. Details: [../analyses/02-pedestrian-wind-comfort.md](../analyses/02-pedestrian-wind-comfort.md).

## See also

- [grid-conventions.md](grid-conventions.md) — shared grid/plot/diff/GeoTIFF conventions
- `../analyses/01-wind-speed.md` — wind-speed payload reference
- `../analyses/02-pedestrian-wind-comfort.md` — PWC payload + criteria options
