# Thermal comfort statistics (`thermal-comfort-statistics`, TCS)

For each cell, the **percent of the time window** that the UTCI is in one band.
You choose the band for each call with `subtype`.

```python
from infrared_sdk.analyses.types import TcsModelRequest
from infrared_sdk.analyses.types import AnalysesName, TcsModelBaseRequest, TcsSubtype
from infrared_sdk.models import Location

request = TcsModelRequest.from_weatherfile_payload(
    payload=TcsModelBaseRequest(
        analysis_type=AnalysesName.thermal_comfort_statistics,
        subtype=TcsSubtype.heat_stress,        # thermal_comfort, heat_stress or cold_stress
        physics="advanced",                    # as for UTCI: afterglow after sunset, same price
    ),
    location=Location(latitude=48.208, longitude=16.371),
    time_period=tp, weather_data=rows,         # as in the UTCI page
)
# SDK 1.0.0: TcsModelBaseRequest has no terrain fields. Set them on the built request.
# (1.3 builds, preview: pass ground_geometry and terrain_alignment in the base request.)
request.ground_geometry = {"terrain": terrain}   # your terrain mesh
request.terrain_alignment = "auto-align"
result = client.run_area_and_wait(request, polygon,
                                  buildings=buildings, vegetation=trees, ground_materials=ground)
share = result.physical_grid()                 # 0 to 100 (% of the window), NaN = no value
```

## Subtypes

| `TcsSubtype` | Counts the hours with |
|---|---|
| `thermal_comfort` | UTCI from 9 to 26 C |
| `heat_stress` | UTCI of 26 C or more |
| `cold_stress` | UTCI of 9 C or less |

For all three, run three requests. Each call is one subtype.

## A statistic that is the same everywhere (SDK 1.3, preview)

The statistics model has no threshold setting. In a hot climate, `heat_stress` (UTCI of 26 C or more) can be 100 % in every cell for a whole week. Such a map says nothing. Check the spread of the result before you show it.
For a statistic that differs between shade and sun, run the UTCI model with `utci_output="histogram"` in a saved city and use the share layer of a higher edge (`facts.part` `hours-share-utci-ge-32` or `hours-share-utci-ge-38`; match on the facts, do not parse the layer id). See [07](07-thermal-comfort-utci.md) and [saved-city](../saved-city.md). In one test week in a hot climate (08 to 22 h each day) the middle 90 % of cells spanned 100 % at 26 C, 65 to 70 % at 32 C and 10 to 39 % at 38 C. Measure on your site before you pick an edge.

## Pitfalls

- The window comes only from the `TimePeriod`: months, then days, then hours.
- Percent is relative to the window. Do not compare runs with different windows without care.
- Keep the weather file fixed when you compare designs.
- Same inputs, materials, rain / `soil_moisture_init` (`include_precipitation`), 36 h `weather_history`, and `physics` default (`"advanced"` in 1.3, `physics=None` for `"standard"`) as UTCI: pass trees, ground, terrain and installations. Check `result.warnings` for input warnings.

Read the result: [../interpretation/thermal-results.md](../interpretation/thermal-results.md)
