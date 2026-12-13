# Widget queries: the numbers behind cards, chips and the place card

Levels: **MUST** (with an ID), **SHOULD**, **MAY**. Use the same numerical result for the [agent](agent-tools.md) and the UI.
Read the saved city or the stored area result in a backend worker. A query starts no job.

## 1. The query set  (**SHOULD** as a minimum for cards and a place card; names **MAY**)

| Query | Returns |
|---|---|
| Zone table of a result | One row per zone: `id`, `label`, `centre`, `siteP75`, `stats`. |
| Value at a point | `{ lon, lat, value, zone, zoneLabel, zoneStats? }`: the first zone that holds the point, never the `site` zone. |
| Statistics of drawn areas | The zone statistics of each user polygon. |
| Place card data | The zone rows of the base-case results, plus the sequence steps (forecast hours) of that zone. |
| Facade or roof values of an element | Statistics per input piece and per model element. |

**MUST M8:** every query takes the layer from a RUN LAYER (the same layer the card draws). Never query "the latest layer of an analysis": two layers can match.

## 2. How a zone table is made  (**SHOULD**)

1. Find the ground layer. Refuse zero or several matches and name them. (**MUST M8**)
2. For a saved city, read the 512 px WebP tiles of the finest zoom by byte range and decode them. Value = `lo + step * code`. A no-data code means no value. Do this in a worker (**MUST M4**). A 1,536 px mosaic took 41 ms and 18 zones 0.3 s in one test.
3. Take the cell values inside a polygon with an even-odd scanline over pixel centres. Respect holes. Skip missing values and cells outside the mapped footprint. Mask building footprints. Keep valid zero values.
4. Compute: `mean`, `p10`, `p90`, `max`, `min`, `cells`, the share above the site's 75th percentile, and, for UTCI, the share at or above 26, 32, 38 and 46 degrees C.
5. Zones are GeoJSON in lon/lat in sampling order. A point lies in the FIRST zone that holds it. The `site` zone is last and is never the answer of a point query.
6. A zone with no cell has `stats: null`. The UI shows no number. (**MUST M18**)

## 3. Mean or p90  (**SHOULD**; ignoring the reason risks **M19**)

- SUMS and SHARES (solar radiation, sun hours, hours at a stress level) use the MEAN of the zone. In most open zones the p90 equals the clear-sky value, so the p90 is the same everywhere and hides shade.
  In our audit solar chips said the same value on 7 of 9 zones, and sun hours on 14 of 18.
- Card, chip and alert SHOULD use the same statistic. Check that they agree before you ship.
- INTENSITIES (UTCI, wind speed, experimental flood depth) use the p90, because the hot or windy part of a zone is the question. For wind safety the MAX can be right.
- **MUST M19:** the card number, the chip and the alert use ONE rule per analysis.
- When the spread between zones is small, add contrast: show the p10 beside the p90 (shade against sun).
- If all zones are within about 0.5 K (UTCI), do not rank them. Say "no hot spot: the whole site is 32 to 33 degrees C".

## 4. Drawn areas  (**MAY**: a feature of one app; the ring rules are **SHOULD**)

- The user clicks points on the ground and closes a polygon. Store `{ id, name, ring }` with the outer ring in `[lon, lat]`, NOT closed (this is your own format, not GeoJSON: close the ring before any GeoJSON or SDK call) (the last point is not the first), in your project file.
- Send the rings and a layer reference. The backend closes each ring and runs the same zone table in the pool. Refuse a ring with fewer than 3 points.
- Ground polygons only. "Area from selected elements" gave wrong hulls (roofs, bridges, holes): cut it.
- Use the same area for a design case or a forecast hour.
- Test: a drawn area equal to a known zone gives the same numbers as that zone.

## 5. Place card  (**MAY**; "invent nothing" is **MUST M18**)

- One place at a time: `{ id, label, centre, poi }`. A click on a chip or a point of interest sets it.
- Content: one row per ground result of the base case for that zone (the statistic by section 3, a class dot), the sequence as a sparkline, the alert state, and "zoom to".
- A point of interest (for example a station) has its own icon, is always shown and is never clustered. List only values from located, sampled places. Do not invent exits or entrances.

## 6. Alerts and thresholds  (**MAY**)

- A rule is `(analysis, statistic, operator, value)` per zone, with a severity. One rule model can serve a single result and a sequence of hours. `minHours` (for example 2 hours in a row) belongs to the alert job, not to the chip.
- Evaluate the rule on the statistic the card shows. A rule on a p90 of a sum would fire everywhere.

## 7. Checks  (**MUST M19**, **M20**)

- Recompute each zone number from the native values by a second method ([tests-and-checks](tests-and-checks.md) section 3).
- Unit tests: holes in `valuesIn`, the first zone wins in a point query, `site` never wins, `stats: null` for an empty zone.
- Look at the chips on the map next to the table. The label point must lie inside its zone (use a "pole of inaccessibility" label point, not the centroid, for concave zones).

## Newer rules from field use

- **SHOULD:** measure the effect of a design in the affected area (the edit footprints or crowns plus a buffer of about 15 m), not in the zone p90. A zone p90 moves only when more than about 10 % of the zone changes.
- **SHOULD:** keep ONE result index: the newest finished run that covers the case, and its settings hash, giving current, outdated, or missing with the reason. Every view reads that index (see the two versioned contracts in `SKILL.md`).

## 8. Trace a selection in both directions (**MUST M8**, **M18**)

1. Match the displayed layer to its saved profile and element map. Never use a map from another revision.
2. For a route section, resolve the source IDs to its zone. For a ground point, sample the grid cell at its coordinates.
3. For a wall or roof, transform the picked position to the surface frame. Check the cell distance and surface ID. A miss returns no value. Never sample the ground below it.
4. For an element summary, check that the reading and the map use the same piece ID. If multiple elements share a piece, label the group statistic. Select the piece to highlight all its source elements.
5. Show the source ID, piece, statistic, unit, case, period and run ID. For an unmapped ID, give the reason and clear the previous reading.
