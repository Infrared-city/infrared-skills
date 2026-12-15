# Infrared SDK overview

Infrared simulates wind, sun, daylight and heat in and around buildings.
Use Python or TypeScript to describe the site. The SDK divides the area
into tiles, submits the jobs and joins the results.

## Contents

- [Workflow](#choose-a-workflow) · [Model](#choose-a-model) · [Site](#prepare-the-site)
- [Weather](#choose-weather-and-climate) · [Design changes](#test-a-design-change) · [Rooms](#model-rooms-and-energy)
- [Cost](#plan-the-cost-and-run) · [Results](#read-the-results) · [Saved city](#keep-a-saved-city)
- [Sharing](#build-a-viewer-or-share-a-report) · [Recovery](#check-warnings-and-resume) · [Runtime](#choose-a-runtime)

## Choose a workflow

[Install the SDK](install.md) in the environment that will run it.
For existing work, check the [migration notes](migrating.md).

| Goal | Start here |
|---|---|
| Run one study | Use the [Python](python/quickstart.md) or [TypeScript](typescript/quickstart.md) quick start. |
| Compare designs over time | [Build a saved city](saved-city.md#build-the-city). Keep a baseline and name each variant. |
| Reuse a completed study | [Import the result](saved-city.md#import-a-finished-run). Keep the original schedule for a ground grid. |
| Build a tool for other people | [Plan the app](app-design.md). Decide who can start a run and who can see the results. |
| Exchange files without code | Check the [platform formats](platform-byo-upload.md). |

## Choose a model

Use the [simulation table](../SKILL.md#simulations) to find the unit
and sensor locations. Then check the [inputs and request classes](analyses-at-a-glance.md).
Use the analysis ID as `analysis_type` in Python or `analysisType` in
TypeScript. Beta and experimental models can change in a minor release.

Some questions need different models even when the maps look similar.

- For wind around a building, choose a speed and direction. For
  [pedestrian comfort](analyses/02-pedestrian-wind-comfort.md), use a
  series of hourly wind values. Check the safety layer separately.
- To compare shade, decide whether you need the hours of direct sun,
  the share of time with enough daylight or the energy that reaches a
  surface. See [solar results](interpretation/solar-results.md).
- To compare heat, decide whether you need the temperature people
  feel, the time they spend in a stress class or the temperature of
  a wall. See [thermal results](interpretation/thermal-results.md)
  and [wall temperature](analyses/14-wall-surface-temperature.md).

## Prepare the site

Start with the [site checks](essentials.md). If the user has a model,
[convert its data](shaping-data.md) and keep the original object IDs.
An edit needs the ID of the object it changes. Use [public layers](byo-inputs.md#mix-your-model-with-public-data)
to fill gaps. Record which heights you had to estimate.

Draw the outline, footprints, trees and terrain together. Check a
known building in plan and in section. If a layer moves when you change
the outline, check the [coordinate origin](geospatial-crs.md).

For a sloping site, decide whether the buildings already sit on the
terrain. If a tall building or a distant hill can shade the site,
check the [terrain and context settings](analyses/11-terrain-and-context.md).

## Choose weather and climate

Use the [model inputs](analyses-at-a-glance.md) to check which weather
fields you need. Select a station or supply an EPW file. Record the
source, site, dates and local standard time.

- For a daily window, check [which hours the SDK selects](03-time-period.md).
- For a station or file, follow the [weather example](python/weather-and-time.md).
- To compare future climates, supply weather for each climate. A
  `climate` name identifies a saved layer. The name alone cannot
  change the weather.

## Test a design change

Check [which inputs affect each analysis](design-parameters.md) before
you make a variant. For example, a canopy can shade a street while the
wind calculation stays the same.

Use the [design examples](design-variants.md) for a building finish,
tree, lawn or shade sail. For thermal comfort, select the
[physics level](analyses-at-a-glance.md#physics-tiers-for-utci-and-tcs)
that includes the effect you want to measure.

For [panel yield](analyses/06-solar-radiation.md#pv-yield-from-panels),
give each panel or array a separate ID. Check which side of a panel
supplies energy before you add the values.

## Model rooms and energy

For [indoor daylight](analyses/10-interior-daylight-factor.md), inspect
the openings and room boundaries. A sealed room can give zero. Decide
where to place the sensors.

For [energy balance](analyses/12-interior-energy-balance.md), choose
how to represent the rooms. You can derive zones from storeys, supply
room geometry or [import gbXML](https://infrared.city/docs/sdk/#gbxml).
Check the construction and use settings against the building.

For annual need, check whether you want a zone value per square metre
or the total for a building. For overheating, use [heat-wave mode](analyses/12-interior-energy-balance.md#heat-wave-mode).
Keep the same weather period when you compare changes to ventilation,
shading or cooling.

## Plan the cost and run

[Preview the request](run-model.md) with the polygon and all layers.
A change to sensor spacing can add jobs without changing the site.
Check the job count and token estimate for each analysis.

Use `max_tokens` or `maxTokens` to limit the cost of initial submissions.
For a list of analyses, earlier jobs can start before a later analysis
reaches the limit. Check [limits and retries](throughput-and-limits.md).

For one area, use `run_area_and_wait` or `runAreaAndWait`. For a long
study, [record accepted jobs](async-and-jobs.md) so you can check their
state if the connection fails.

## Read the results

| Result | What to keep |
|---|---|
| Ground | The [grid, bounds and legend](interpretation/grid-conventions.md). Use the same extent for the image and the data. |
| Facades and roofs | The [columns and matching layout](surface-results-integration.md). You need the outline to draw the cells. |
| Custom points | The [points in input order](python/surfaces-and-sensors.md#your-own-sensor-points) and their values. |
| Rooms | The [room or zone IDs](python/interior.md) and the unit of each measure. |

Inspect the map before you report numbers. When you [compare designs](recipes/compare-and-derive.md),
use the same colour scale and check that both results cover the
same locations.

## Keep a saved city

Choose a [store](saved-city.md#choose-a-store) that your app can reopen.
Use `project.price` to check a build or edit and `project.update` to
save it. Check [repeat billing](saved-city.md#price-cache-and-repeats)
before you submit the same work again.

A variant can hold several climates and periods. Use a
[sub-area](saved-city.md#compare-sub-areas) to compare designs on one
outline. Check for gaps before you combine designs.

## Build a viewer or share a report

For a custom viewer, [follow the layer links](sharing-and-report-pages.md#build-your-own-viewer).
Use the [drawing guide](recipes/rendering-results-well.md) for colours,
textures and terrain.

For a reader who needs a map, [create a report](sharing-and-report-pages.md#create-a-report-page).
For someone with a viewer, [give read access](sharing-and-report-pages.md#give-read-access)
to the required data.

## Check warnings and resume

Read [warnings](warnings-and-refusals.md) even when a run succeeds.
A distant station, an ignored material or a missing wind direction
can change the answer.

For an interrupted area run, keep the partial schedule and original
outline. [Resume the run](python/errors-and-retries.md#retry-a-partial-run)
with `retry_from` or `retryFrom`. For a saved edit, [repair gaps](saved-city.md#recover-a-save).
A second move can apply the change twice.

## Choose a runtime

- Use Python for notebooks, [server apps](recipes/python-fastapi-app.md)
  and [Grasshopper](platforms/grasshopper.md).
- In TypeScript, initialise the SDK once in each [worker](typescript/threads-and-workers.md).
  Keep long operations off the user interface thread.
- For a browser app, keep the key in a [server proxy](typescript/cloudflare-proxy.md).
  Plan [storage and user access](recipes/persistence-and-users.md) before
  you accept uploads.

See the [SDK guide](https://infrared.city/docs/sdk/), the
[Python reference](https://infrared.city/docs/sdk/python/) and the
[TypeScript reference](https://infrared.city/docs/sdk/api/typescript/).
