# Direct sun hours (`direct-sun-hours`)

The hours of direct sun that a cell gets over the time window, with shade from buildings.
It needs a time period and a location. It needs no weather array. The unit is hours.

Use the Python [site inputs](../python/quickstart.md#site-inputs) and the client from the quick start.

```python
from infrared_sdk import SolarModelRequest
from infrared_sdk.analyses.types import AnalysesName
from infrared_sdk.models import TimePeriod

request = SolarModelRequest(
    analysis_type=AnalysesName.direct_sun_hours,
    latitude=lat, longitude=lon,
    time_period=TimePeriod(start_month=6, start_day=1, start_hour=9,   # check daylight at your site
                           end_month=6, end_day=30, end_hour=16),
)
```

Use this request in the [preview and run](../python/quickstart.md#preview-and-run) example.

## What the number is

The default `accuracy` is `standard`. The result includes the selected
hours of each day in the date span. See [hours per day](../interpretation/solar-results.md#direct-sun-hours).

## Keep the window inside daylight

On a ground grid, night hours count as sun. Check that the sun stays
above the horizon between `start_hour` and `end_hour` on each date.

## Pitfalls

- For long shadows, include tall buildings beyond the site. On ground
  maps, supply terrain for [far shade](11-terrain-and-context.md).
- Do not compare raw hour grids of different windows.
- A high summer value can be a heat-stress driver and not an amenity.

Read the result: [../interpretation/solar-results.md](../interpretation/solar-results.md)
