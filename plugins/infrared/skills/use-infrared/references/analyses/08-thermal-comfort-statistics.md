# Thermal comfort statistics (`thermal-comfort-statistics`, TCS)

For each cell, the **percent of the time window** that the UTCI is in one band.
You choose the band for each call with `subtype`.

Use the site, terrain, period and weather rows from the [UTCI example](07-thermal-comfort-utci.md#the-weather-path).

```python
from infrared_sdk.analyses.types import AnalysesName, TcsModelBaseRequest, TcsModelRequest, TcsSubtype
from infrared_sdk.models import Location

request = TcsModelRequest.from_weatherfile_payload(
    payload=TcsModelBaseRequest(
        analysis_type=AnalysesName.thermal_comfort_statistics,
        subtype=TcsSubtype.heat_stress,        # thermal_comfort, heat_stress or cold_stress
        physics="advanced",
    ),
    location=Location(latitude=lat, longitude=lon),
    time_period=tp, weather_data=rows,         # as in the UTCI page
)
# Omit the next two lines for a flat site.
request.ground_geometry = {"terrain": terrain}   # your terrain mesh
request.terrain_alignment = "auto-align"
```

Use this request in the [preview and run](../python/quickstart.md#preview-and-run) example. Pass
`vegetation=trees` and `ground_materials=ground` to both calls.

## Subtypes

| `TcsSubtype` | Counts the hours with |
|---|---|
| `thermal_comfort` | UTCI from 9 to 26 C |
| `heat_stress` | UTCI of 26 C or more |
| `cold_stress` | UTCI of 9 C or less |

For all three, run three requests. Each call is one subtype.

## Compare results

Keep the weather and time window fixed. Check the distribution on your
site. If one class covers the whole site, use the [UTCI class hours](07-thermal-comfort-utci.md#physics-tiers-and-class-hour-layers)
to check other thresholds. Check the [thermal inputs](07-thermal-comfort-utci.md#parameters)
and `result.warnings`.

Read the result: [../interpretation/thermal-results.md](../interpretation/thermal-results.md)
