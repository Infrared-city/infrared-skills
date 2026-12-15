# TimePeriod

Solar, thermal and wind-comfort analyses use a `TimePeriod` for the simulation window.
Weather-driven analyses also use it to keep the matching hourly rows.
Code and examples: [python/weather-and-time.md](python/weather-and-time.md).

```python
from infrared_sdk.models import TimePeriod

tp = TimePeriod(start_month=6, start_day=1, start_hour=9,
                end_month=8, end_day=31, end_hour=17)
```

All six fields are required ints, as keyword arguments:

| Field | Range |
|---|---|
| `start_month`, `end_month` | 1 to 12 |
| `start_day`, `end_day` | 1 to 31 |
| `start_hour`, `end_hour` | 0 to 23 |

## Daily hours

The SDK selects a date span and the same hours each day. The start
and end hours both count. Use local standard time from the weather file.
For 1 June to 20 August, 08:00 to 18:00, each day has 11 selected hours.
All of July is included.

In TypeScript, `dateFilters.period` contains `start` and `end`. Each
has `month`, `day` and `hour`. With a parsed EPW file, pass
`weather: client.weather.parseEpw(text)`. A saved-city `climate` label
alone does not change the weather.

The analysis payload has a flat `timePeriod`. Take care with the
separate `WeatherDocument.modelInputs` method. Its `timePeriod` takes
the nested `TimeFilters` object, and its location is
`site: { latitude, longitude }`.

## Winter and year windows

A window across the new year is **one** `TimePeriod`: `start_month=12 ... end_month=2` keeps
December, January and February (990 hours at 08 to 18 h). The values come in file order:
January first. Keep the winter window together. A full-year window is normal for pedestrian wind comfort.

## Which analyses use it

| Analysis | TimePeriod | Weather columns |
|---|---|---|
| wind speed, sky view factor | no | no |
| daylight availability, direct sun hours | yes | no (needs location) |
| solar radiation | yes | direct and diffuse radiation |
| UTCI, TCS | yes (dark hours allowed) | 7 columns |
| pedestrian wind comfort | yes (to cut the weather) | wind speed and direction lists |
| [Energy balance](analyses/12-interior-energy-balance.md) (1.3) | Full year | Hourly weather for the year and the site location |

## Pitfalls

- Use the same `TimePeriod` for the weather filter and for the request.
- An hour range across midnight (`start_hour` greater than `end_hour`, for example 22 to 6) is
  refused before billing for solar radiation, direct sun hours, daylight availability, UTCI and TCS.
  `TimePeriod` accepts it at construction, so check the hours yourself before you run. Use two
  requests (for example 22 to 23 and 0 to 6) or one range inside a day. A weather-only selection
  (for example for pedestrian wind comfort) accepts it.
- Direct sun hours on the ground: keep the hours inside daylight
  ([analyses/04-direct-sun-hours.md](analyses/04-direct-sun-hours.md)).
- `TimePeriod` is frozen. Build a new one to change it.
- Impossible dates (31 April, 30 February) raise at construction. A window across the new year is valid.
  29 February is accepted.
- A gap in your EPW inside the window is an error before you pay. Supply the missing readings before the run.
