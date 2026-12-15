# Thermal comfort results

Grid layout, helpers and legend rules: [grid-conventions.md](grid-conventions.md).
This file covers units and classes.

## thermal-comfort-index (UTCI)

The UTCI in degrees C per cell at about 1.5 m. It combines air temperature, mean radiant
temperature (computed inside the model), humidity and wind. The grid is one aggregate over your
`TimePeriod`. It is not one instant and not an annual mean.

| UTCI (C) | Stress class |
|---|---|
| above 38 | Strong to extreme heat stress |
| 32 to 38 | Strong heat stress |
| 26 to 32 | Moderate heat stress |
| **9 to 26** | **No thermal stress** |
| 0 to 9 | Slight cold stress |
| below 0 | Moderate to extreme cold stress |

Check the [thermal inputs](../analyses/07-thermal-comfort-utci.md#parameters).
Compare areas with the same ground material and shade.

## thermal-comfort-statistics (TCS)

Read the percentage of selected hours in the [requested band](../analyses/08-thermal-comfort-statistics.md#subtypes).
Check the time window before you compare results.

See also: [../analyses/07-thermal-comfort-utci.md](../analyses/07-thermal-comfort-utci.md),
[../analyses/08-thermal-comfort-statistics.md](../analyses/08-thermal-comfort-statistics.md).
