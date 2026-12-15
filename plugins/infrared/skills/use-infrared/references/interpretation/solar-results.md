# Solar and daylight results

Use the [grid guide](grid-conventions.md) for missing values and colour
scales. Check the sensor position and time window before you compare sites.

## Solar radiation

Each value gives the energy that reaches a square metre during the
selected period, in kWh/m². Check the season and the length of the
period before you infer shade. For panel output in kWh, read
[PV yield](../analyses/06-solar-radiation.md#pv-yield-from-panels).

## Daylight availability

The value is the percentage of the selected time with enough daylight.
It gives no light level in lux. Compare the same dates and hours.
A yearly value can hide seasonal differences. For a room under an
overcast sky, use [daylight factor](../analyses/10-interior-daylight-factor.md).

## Direct sun hours

Each cell gives the total hours of direct sun. Divide the total by the
number of selected days to get mean hours per day. To get the fraction
of selected hours with sun, divide by the number of selected hours.

Check the [daylight window](../analyses/04-direct-sun-hours.md#keep-the-window-inside-daylight).
The model does not subtract cloud cover. Check [distant shade](../analyses/11-terrain-and-context.md)
if a low sun lights streets behind tall buildings.

## Sky view factor

The value is the percentage of visible sky. A value of 100 means the
whole sky is visible. A point with a wide view of the sky can still
be in shade when a building blocks the sun. Use
[direct sun hours](../analyses/04-direct-sun-hours.md) to check this.
