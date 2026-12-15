# Weather files for Vienna and Madrid

Download a ZIP file. Extract the EPW file and use the name in the first column.
The [Vienna example](../README.md#open-a-design) uses the same site with two climates.

| File | Station | URL (zip → extract the `.epw`) |
|---|---|---|
| `vienna.epw` | Wien-Schwechat AP (LOWW), 48.12 N / 16.58 E | [Download ZIP](https://climate.onebuilding.org/WMO_Region_6_Europe/AUT_Austria/NO_Lower_Austria/AUT_NO_Wien-Schwechat.AP.110360_TMYx.zip) |
| `madrid.epw` | Madrid-Barajas AP (LEMD), 40.47 N / -3.56 E | [Download ZIP](https://climate.onebuilding.org/WMO_Region_6_Europe/ESP_Spain/MD_Madrid/ESP_MD_Madrid-Barajas-Suarez.AP.082210_TMYx.zip) |

## Use the files

Select the weather file for the scenario. Check the station in the `LOCATION` header.
Keep the same dates and hours for both designs. See [weather and time periods](../../../../plugins/infrared/skills/use-infrared/references/inputs.md#weather-and-time-periods).

## Licence

TMYx data from [climate.onebuilding.org](https://climate.onebuilding.org),
derived from ISD (NOAA) hourly records. Free for any use; attribution to
onebuilding.org / Lawrie & Crawley appreciated. See the site's
[terms](https://climate.onebuilding.org) and the `.stat` files in each zip for
provenance.
