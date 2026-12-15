# Sky view factor (`sky-view-factors`)

How much open sky each cell sees, in % (100 = open, 0 = closed). It is pure geometry:
no time period, no weather, no sun.

The [Python quick start](../python/quickstart.md) shows the full run.

## Parameters

- No other field is needed. Requests refuse unknown fields (`time_period`, weather).
- `latitude` and `longitude` are optional.
- Trees count as obstacles when you give `vegetation`. SVF always uses the leaf-on value.
- Facades, roofs, own sensor points and `context_geometry` work
  ([../python/surfaces-and-sensors.md](../python/surfaces-and-sensors.md)).

## Pitfalls

- If every cell reads 100, check the positions of the buildings.
- It does not change with season or weather. One run covers all.
- It is not shade. A high SVF point can be in shade for hours.

Read the result: [../interpretation/solar-results.md](../interpretation/solar-results.md)
