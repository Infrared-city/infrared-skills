# Daylight availability (`daylight-availability`)

The result is the percentage of the selected time with enough daylight at each cell.
It needs a time period and a location. It needs no weather array.

Use the Python [site inputs](../python/quickstart.md#site-inputs) and the client from the quick start.

```python
from infrared_sdk import SolarModelRequest
from infrared_sdk.analyses.types import AnalysesName
from infrared_sdk.models import TimePeriod

request = SolarModelRequest(
    analysis_type=AnalysesName.daylight_availability,
    latitude=lat, longitude=lon,        # required: they set the sun position
    time_period=TimePeriod(start_month=6, start_day=1, start_hour=9,
                           end_month=6, end_day=30, end_hour=17),
    accuracy="standard",                      # or "precision": finer rays, slower
)
```

Use this request in the [preview and run](../python/quickstart.md#preview-and-run) example.

`SolarModelRequest` is shared with direct sun hours. Only `analysis_type` differs. The default `accuracy` is `standard`.

## Pitfalls

- Short windows (one day) are valid but rarely useful. Use a season.
- A year hides winter and summer differences. Pair it with direct sun hours.
- Daylight availability removes night hours itself. Direct sun hours does not.
- Facades, roofs, own sensor points and `context_geometry` work here
  ([../python/surfaces-and-sensors.md](../python/surfaces-and-sensors.md)). In a leaf-off season,
  trees let more light through.
- Do not confuse it with the daylight **factor** (an indoor overcast-sky model).

Read the result: [../interpretation/solar-results.md](../interpretation/solar-results.md)
