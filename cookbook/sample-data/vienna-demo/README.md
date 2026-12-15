# Vienna Karlsplatz sample data

Use the four designs to study Karlsplatz and Resselpark in Vienna.
In the [Infrared platform](https://platform.infrared.city), select **New project** and **Bring your own data**.
Follow the [platform upload guide](../platform-upload/README.md) for file formats and limits.

![Four Vienna Karlsplatz scenarios and their site boundaries](preview.png)

## What's in each scenario

| Scenario | Buildings | Trees | Surfaces | Change |
|---|---|---|---|---|
| `01-baseline` | 123 (real heights) | 362 (real species) | 84 (streets as asphalt, park, pond, plazas) | Baseline from open data |
| `02-towers` | 123, **8 towers ×3 height** (up to 66 m) | 362 | 84 | Eight buildings are taller |
| `03-green` | 123 | **500** (dense new planting, varied species) | 84, **all paved squares and plazas → vegetation** (streets stay asphalt) | squares and plazas turn to park, plus many new trees |
| `04-redevelopment` | **66** (eastern third cleared) | 362 | 154 (cleared footprints → park) | Green space replaces buildings |

All four designs use the same site boundary.

## Open a design

1. For the baseline, upload the three GeoJSON files from [01-baseline](scenarios/01-baseline/).
2. To compare building designs, start a project with the files in [create-with-variants](create-with-variants/).
   Check that the two variant files appear as separate designs.
3. For a change to trees or paving, add the layers from [03-green](scenarios/03-green/) as a separate scenario.
   Check the buildings, trees and ground together before you compare the results.
4. To change only the climate, [download the weather files](weather/README.md).
   Use the Vienna file for the baseline. Use the Madrid file with the same geometry for the second run.

## Data sources & attribution

| Layer | Source | Licence |
|---|---|---|
| Buildings | OpenStreetMap via [Overpass API](https://overpass-api.de) | © OpenStreetMap contributors, [ODbL](https://opendatacommons.org/licenses/odbl/) |
| Ground surfaces | Infrared SDK ground fetch (OSM road surfaces, Overture land cover, land use and water), dissolved per material; named plazas, park and pond from OSM | © OpenStreetMap contributors, [ODbL](https://opendatacommons.org/licenses/odbl/); Overture Maps Foundation (ODbL / CDLA-Permissive-2.0 per theme) |
| Trees (species, height, crown) | [Stadt Wien – Baumkataster](https://www.data.gv.at/) (`ogdwien:BAUMKATOGD`) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) — *Datenquelle: Stadt Wien – data.wien.gv.at* |
| Weather (EPW) | [climate.onebuilding.org](https://climate.onebuilding.org) TMYx | see [weather/README.md](weather/README.md) |

If you redistribute derivatives, keep the OSM/ODbL and Stadt Wien attributions.

## Snapshot

The files are a snapshot of open data, taken on 2026-07-03. They were checked
against the platform upload: every building, tree and surface was accepted, with
no fallbacks and no defaulted materials.
