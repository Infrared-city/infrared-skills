# Seven decision examples (**MAY**)

Choose one question. Inspect the active model before you write rules.
Use the [analysis matrix](../../use-infrared/references/analyses-at-a-glance.md) to check the settings, inputs and surfaces.
These are examples of app workflows. Use the actual model codes and local conditions.

## 1. Campus heat

Which courtyard needs shade in the afternoon? Map paths, buildings and trees. Draw a ground zone at each entrance.
Select a local summer day and a station. Show the station, date and hours.
Use `thermal-comfort-index` and report the 90th percentile (p90) of UTCI in each zone.
UTCI is an equivalent temperature in °C. It differs from air temperature.
For a period, use `thermal-comfort-statistics` if its classes answer the question.

## 2. Bridge wind

Where is the crossing exposed to wind? Map the approaches as ground, the piers as solids and the deck as a separate structure.
Check the clearance in section. For a reading above the deck, use [3D wind (beta)](experimental-3d-wind.md) if available.
Select the required height and check its reference level along the span. Report a missing slice if the height is unavailable.
Use `wind-speed` or `pedestrian-wind-comfort` for suitable ground locations on the approaches.

## 3. Roof solar energy

Which roof receives the most solar energy per unit area? Give each roof its own group and retain nearby shade.
Select the roof surface of `solar-radiation`. Check the weather file and common period.
Inspect a roof cell and report the area-weighted mean in kWh/m². Keep separate roofs distinct.

## 4. Road flood (beta)

Which low sections need a drainage review? Buffer the road centreline and map carriageways, footways, verges and barriers.
Check road levels, culverts, pits and the rainfall source. Use [flood (beta)](experimental-flood.md) if available.
Show the collection areas at each time step. Keep maximum depth separate. Report depths only after terrain checks and validation.

## 5. Rail, ports and utilities

Where do people need shelter? Define zones along a platform, quay or service route.
Map shelters, warehouses, cranes and equipment that cast shade. Check quay height and water level against one datum.
Use `direct-sun-hours` for a daylight window. Report the mean hours by zone. Check that the entire route remains in the mask.
Use a surface result for an elevated platform only if the analysis supports that surface.

## 6. City buildings

Which facade needs a daylight study? Map each building separately. Retain the adjacent blocks that obstruct the sky.
Use `daylight-availability` for an exterior surface that the installed SDK supports. Check a selected wall cell.
Daylight does not establish direct sun exposure. For a room, check the indoor inputs for `daylight-factor`.
For a building energy study, check the annual weather and inputs for `energy-balance`.

## 7. Entrance canopy

Does the proposed canopy shade the entrance during the arrival period?
Map the canopy as an obstruction. Draw a ground zone under it and retain the opening.
Run `direct-sun-hours` for the same daylight window in both options.
Inspect both overlays. Compare the mean for the same entrance zone and show the canopy with its result.
