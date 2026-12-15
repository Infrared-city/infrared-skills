# Infrared SDK overview

Infrared simulates wind, sun, daylight and heat in and around buildings.
You describe a site in Python or TypeScript. The SDK prepares the inputs,
splits the site into tiles, sends jobs to Infrared and joins the results.
You can read values in your code, draw a map or keep a city for later edits.

## Which way to run

- **One-time area run.** For one map or study, use `run_area_and_wait`
  or `runAreaAndWait`. Start with [Python](python/quickstart.md) or
  [TypeScript](typescript/quickstart.md).
- **Saved city.** To edit the site and compare designs, use
  [`project.update`](saved-city.md#build-the-city). It reuses unchanged tiles.
- **Import a finished run.** To keep results you already have, use
  [`project.take_over` or `project.takeOver`](saved-city.md#import-a-finished-run).
  The import sends no jobs. For a ground grid, keep the original schedule.

## Contents

1. [Install the SDK](#install-the-sdk)
2. [Choose a model](#choose-a-model)
3. [Prepare the site](#prepare-the-site)
4. [Choose weather and climate](#choose-weather-and-climate)
5. [Set materials and physics](#set-materials-and-physics)
6. [Model rooms and energy](#model-rooms-and-energy)
7. [Plan the cost and run](#plan-the-cost-and-run)
8. [Read results and tiles](#read-results-and-tiles)
9. [Keep a saved city](#keep-a-saved-city)
10. [Build a viewer or share a report](#build-a-viewer-or-share-a-report)
11. [Check warnings and resume](#check-warnings-and-resume)
12. [Choose a runtime](#choose-a-runtime)

## Install the SDK

Use the test releases below. Follow the [installation steps](install.md)
for credentials and version checks. Read the
[migration notes](migrating.md) before you reuse saved work.

```bash
python -m pip install --pre -i https://test.pypi.org/simple/ \
  --extra-index-url https://pypi.org/simple/ "infrared-sdk[geodata]==1.3.0rc4"
```

For TypeScript, configure the project `.npmrc` for GitHub Packages
as shown on the installation page. Then run the following command.

```bash
npm install @infrared-city/infrared-sdk@1.3.0-next.4
```

Set `INFRARED_API_KEY` on the server or in your local environment.
Start with a small area you know well. See the [guide quick start](https://infrared.city/docs/sdk/#quick-start)
and the [Python](python/quickstart.md) or [TypeScript](typescript/quickstart.md) example.

## Choose a model

Use the ID as `analysis_type` in Python or `analysisType` in TypeScript.
The guide marks two models as beta and two as experimental. These can
change in a minor release. The guide labels only these four. This page lists the other eight as Stable.

| ID | Question | Output | Where | Status |
|---|---|---|---|---|
| [`wind-speed`](analyses/01-wind-speed.md) | How fast is the wind from one direction? | Speed in m/s | Ground | Stable |
| [`pedestrian-wind-comfort`](analyses/02-pedestrian-wind-comfort.md) | Where can people sit or walk comfortably? | Comfort class and a safety layer where applicable | Ground | Stable |
| [`direct-sun-hours`](analyses/04-direct-sun-hours.md) | How long does direct sun reach the site? | Hours | Ground, facades, roofs, points | Stable |
| [`daylight-availability`](analyses/03-daylight-availability.md) | How much of the window has enough daylight? | Share of time in % | Ground, facades, roofs, points | Stable |
| [`sky-view-factors`](analyses/05-sky-view-factors.md) | How much sky is visible? | Open sky in % | Ground, facades, roofs, points | Stable |
| [`solar-radiation`](analyses/06-solar-radiation.md) | How much energy arrives and what is the PV yield? | Irradiation in kWh/m² and DC energy in kWh per panel entry | Ground, facades, roofs, points, PV panels | Stable |
| [`thermal-comfort-index`](analyses/07-thermal-comfort-utci.md) | How hot does it feel outside? | UTCI in °C, optional class hours | Ground | Stable |
| [`thermal-comfort-statistics`](analyses/08-thermal-comfort-statistics.md) | How often is it comfortable, hot or cold? | Share of time in % | Ground | Stable |
| [`daylight-factor`](analyses/10-interior-daylight-factor.md) | How much daylight reaches a room under an overcast sky? | Daylight factor in % | Rooms, points, flat surfaces | Beta |
| [`energy-balance`](analyses/12-interior-energy-balance.md) | What heating and cooling do rooms need? How hot do they get in a heat wave? | Hourly model. Heating and cooling need in kWh/m² per year for each zone. The buildings table gives kWh per building. Heat waves give room temperatures in °C. | Zones (rooms and buildings are inputs) | Beta |
| [`view-out`](analyses/13-view-out.md) | Which facades see a park or landmark? | Shares of view in % for each area and landmark. With `outputs=["composition"]`, also the median view distance in m. | Facades | Experimental |
| [`wall-surface-temperature`](analyses/14-wall-surface-temperature.md) | Which outside walls stay hot? | Wall temperatures and ground UTCI in °C | Wall groups, ground | Experimental |

For a wind study, use one speed and direction to see flow around
buildings. For pedestrian wind comfort, give hourly speeds and directions
and choose a criterion. Check `safety` separately. Lawson 1970 has no
safety layer.

For a daylight study, choose the sensor location first. Outdoor daylight
availability measures a share of time. Indoor daylight factor measures
light under a fixed sky. Both give percentages with different meanings.

See [Simulation models](https://infrared.city/docs/sdk/#analyses)
and the [request classes](analyses-at-a-glance.md).

## Prepare the site

Draw the GeoJSON outline in `[longitude, latitude]`. Use metres east,
north and up from the south-west corner of its bounds for meshes.
Give each building a unique ID. Edits address each item by its ID,
so keep the same IDs for design edits.
If you lack a model, inspect the public buildings and trees before use.

Overlay the outline, footprints, trees and terrain. A misplaced tree
can cast a convincing shadow on the wrong street. Check heights in
section too. The default alignment places a scene that starts at z = 0
on the terrain and keeps a scene that already sits on it. Inspect
`TERRAIN_ALIGNMENT_UNCLEAR` if the scene mixes both.

Use `auto-align` to place solids, `assume-aligned` to check placement,
or `as-is` to keep supplied heights. `assume-aligned` refuses a building
that is wholly below the terrain. Wind uses heights above ground
and ignores `terrain_alignment`.

Keep nearby buildings in `buildings`. With `far_context="height"`,
tall buildings can cast shade from a distance. Include terrain for
distant shade on ground maps. Supply distant hills as `context_geometry`.
Its default reach is 600 m. Check `CONTEXT_IN_DETAIL_ZONE` if nearby
objects disappear from the shade calculation.

See [Inputs](https://infrared.city/docs/sdk/#your-inputs),
[Coordinates](https://infrared.city/docs/sdk/#coordinates) and
[Far shading](https://infrared.city/docs/sdk/#far-shading).

## Choose weather and climate

- Sky view and indoor daylight factor need no weather. Sun hours and
  daylight availability need a place and time. Use daylight hours for
  direct sun.
- For solar radiation, get direct and diffuse radiation. For thermal
  comfort and wall temperature, use the complete thermal weather inputs.
  Include trees and ground materials.
- Select a station from the public catalog or supply an EPW file.
  Record the station or file, site, dates and local standard time.
  The window includes the start and end hours. Check that the selected rows cover the window.
- In Python, use `from_weatherfile_payload` for the base request and
  weather. In TypeScript, supply `weatherData` or parsed `weather`
  with the location and `dateFilters`.
- For a future climate, supply the weather for that climate. `climate`
  names a saved layer. The name alone cannot change the weather.

See [Weather and time window](https://infrared.city/docs/sdk/#weather-and-time-period)
and [The same city under another climate](https://infrared.city/docs/sdk/#the-same-city-under-another-climate).

## Set materials and physics

Give the building a facade material and, if needed, a separate roof
material. Use ground polygons for paving, soil and grass. Ground layers must
not overlap. An overlap can have no effect, with no warning. Give trees a height and crown diameter.

Use `installations` for shade sails, screens or panels. Set the material
and check [which analyses use light transmission](design-parameters.md#how-installations-affect-each-analysis). For [PV yield](https://infrared.city/docs/sdk/#pv-yield),
use the `pv` preset and one ID per panel or array. Read `pv_yield`
(`pvYield`) by ID. `yield-kwh` is front + back. Use the front yield for a one-sided panel.

Choose a physics tier for UTCI, thermal comfort statistics or wall
surface temperature.

| Tier | When to use it |
|---|---|
| `standard` | The simpler level. With no roof material and one ground material, `advanced` gives the same values. |
| `advanced` | The default. Include roof material and heat that walls and ground release after sunset. |
| `advanced-wind` | The advanced level with local wind fields for UTCI. It costs more per tile. |

Rain and initial soil moisture affect cooling. UTCI and thermal comfort
statistics can also use 36 hours of weather before the selected window.
The model does not use this history if the window spans more than one
calendar month.
For a map that shows the same stress class everywhere, examine UTCI
class hours with `utci_output="histogram"`.

See [Materials](https://infrared.city/docs/sdk/#materials) and
[design parameters](design-parameters.md).

## Model rooms and energy

For indoor daylight, inspect the openings and room boundaries. A sealed
room can correctly give zero. Choose the grid height or give your own
points. Read the sensor values and the summary for each room.

For energy, give a location and a complete hourly weather year. The
model needs air temperature and global horizontal radiation. Give direct
normal and diffuse horizontal radiation too. The request accepts them
as optional. Choose the room geometry and operation.

- Use `storeys` zoning for one zone per storey or `perimeter-core` to
  separate perimeter rooms from the core. Set the storey height and
  window-to-wall ratios for the site.
- For a detailed model, supply rooms or import gbXML with `read_gbxml`
  (`readGbxml`). Inspect the import warnings for missing properties.
- List construction and use presets with `list_energy_presets()`
  (`listEnergyPresets()`). Select a construction preset (such as
  `at/pre-1919@1`) and a use preset (such as `office@2`). Explicit values override presets. Check building overrides.

The hourly model gives monthly and annual heating and cooling need.
Use the floor area to interpret intensity. Internal gains from people,
lighting and equipment (W/m² of floor, `energy_settings.occupancy.internal_gains`)
change the heating and cooling need.

For overheating, select `heat_wave` (`heatWave`). The default uses the
hottest seven days. You can specify up to 31 days. Try night ventilation,
shading or room cooling. Read hourly profiles, peaks, hot nights and
comfort indicators. In this mode the annual zone and building values are NaN.

See [Interior](https://infrared.city/docs/sdk/#interior-beta),
[energy settings](https://infrared.city/docs/sdk/#energy-settings-table)
and [gbXML](https://infrared.city/docs/sdk/#gbxml).

## Plan the cost and run

Use `client.preview_area` or `await client.previewArea(...)` with the payload,
polygon and layers you intend to run. The fast price is an estimate.
Use `exact=True` or `exact: true` for the planned job count. This
starts no simulation. Check the job count and token estimate.

More sensors can add jobs without changing the site.
`max_tokens` (`maxTokens`) caps what a run may cost. A run whose price
is over the cap sends nothing and raises an error with the price.
For a list, earlier analyses can already have started.
In a saved city, the SDK reports jobs past the cap in `not_sent` with
`MAX_TOKENS_REACHED`. The cap excludes automatic retries.

Use `run_area_and_wait` or `runAreaAndWait` to submit, wait and merge.
An identical repeat can be free for up to 24 hours. For pedestrian wind comfort
and for thermal comfort or wall temperature with `physics="advanced-wind"`,
the repeat is free only in the same 12-hour UTC window (00:00–12:00 or
12:00–24:00). In a later window you pay for wind again. Check the ledger.

See [Tiling and runs](https://infrared.city/docs/sdk/#run) and
[Cost and retry](https://infrared.city/docs/sdk/#cost-and-retry).

## Read results and tiles

Read `physical_grid()` or `areaGridValuesF32` for a ground grid. Row zero
is south. Flip the rows for a north-up image. Place it with the result
bounds. Preserve missing cells. Check units, limits and the legend.

For a surface run, use `result.columns` in Python and the returned
columns in TypeScript. Use render buffers to draw the faces. Save the
layout with the columns if you plan to reopen the result elsewhere.
The columns hold no outline.

Export a ground map as GeoTIFF for GIS. For a city viewer, follow the
links to the ground tiles, 3D tiles and terrain. Compare designs on
the same footprint and colour scale. Look at the maps before you report
a difference.

See [Results](https://infrared.city/docs/sdk/#what-comes-back) and
[3D Tiles](https://infrared.city/docs/sdk/#3d-tiles-from-a-run-to-a-viewer).

## Keep a saved city

Use `client.project` for a folder, a bucket or Infrared storage.
`project.price` checks a build or edit. `project.update` saves it.
Keep a baseline in `live` and a separate variant for each design.
An unnamed edit creates a variant. Read its returned name.

A variant can hold several climates and time windows. Define a sub-area
to compare designs on one outline. Check the base and gaps before you
combine designs. Promote a variant when it should open first.
To reuse a finished area run, keep its schedule and matching layout.

See [The saved city](https://infrared.city/docs/sdk/#the-saved-city),
[Import a run](https://infrared.city/docs/sdk/#take-over) and the
[project calls](saved-city.md).

## Build a viewer or share a report

For a custom viewer, follow the variant pointer to the root. Select
layers by their facts. Draw continuous ramps and class legends separately.
Read each layer's legend and use the SDK's readers for
[ground values](platforms/itwin.md#read-ground-values).

Use `client.storage` for read links or a hosted page. Choose a short
link for temporary access. Rotate or revoke long links as needed.
For a report, select a template, projects and access settings. Check the
review status before sharing the URL.

See [Build your own viewer](https://infrared.city/docs/sdk/#own-viewer),
[Report pages](https://infrared.city/docs/sdk/#report-pages) and
[sharing examples](sharing-and-report-pages.md).

## Check warnings and resume

Read `result.warnings` even when the run succeeds. A weather file
far from the site or a local wind fallback (`WEATHER_FILE_FAR_FROM_SITE`,
`LOCAL_WIND_DIRECTION_MISSING`, `LOCAL_WIND_UNAVAILABLE`) can change the answer.
Check the site and inputs before you interpret the map.

For an interrupted area run, keep the partial schedule and original
outline. Resume one payload with `retry_from` (`retryFrom`). The SDK
keeps matching jobs and sends failed or changed tiles as new jobs.
Use `on_accepted(job_id, tile_key)` to record accepted jobs. Check them
before you start a fresh run. For a saved edit, [repair gaps](saved-city.md#recover-a-save)
instead of applying the same move twice.

See [Warning codes](https://infrared.city/docs/sdk/#warning-codes) and
[Errors and refusals](https://infrared.city/docs/sdk/#errors-and-refusals).

## Choose a runtime

Python 3.9 or later supports notebooks, servers and Rhino. Keep simulation
work off the host UI thread. In Node.js 18 or later, call
`await initializeCore()` once in each thread (main thread and each Web Worker). Node 22 or later supports a thread pool.
In a browser, put large runs in a Web Worker and keep the API key in
a server proxy.

See [Where it runs](https://infrared.city/docs/sdk/#where-it-runs),
the [Python reference](https://infrared.city/docs/sdk/python/) and
the [TypeScript reference](https://infrared.city/docs/sdk/api/typescript/).
