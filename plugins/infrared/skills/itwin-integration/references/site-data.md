# Get the site data (a step of its own, before the translator)

Levels: **MUST** (with an ID), **SHOULD**, **MAY**.
The translator ([translator](translator.md)) turns the model into SDK inputs. It does not fetch the world around the model. Fetch first, check it, then hand it to the translator as surroundings and far terrain.

## Keep local values in a site pack (**SHOULD**)

A site pack is a versioned set of app data for one site. Keep it separate from the simulation code.
Load it by site and model ID. Check the revision and the schema before use.

| Group | Data |
|---|---|
| Model | Mapping profile, site boundary, zones, stable asset IDs and labels |
| Location | Project units, georeference, vertical datum and any measured offset |
| Terrain | Bare-earth grid, extent, spacing, row order, missing value code, source and licence |
| Climate | Time zone, station or weather file, local study hours and source of any design rain |
| View | Camera positions, points of interest, base map and default layer |

Start with the model datum. Check known points before you apply an offset. Check terrain coverage and row order at the join.
Show the selected station and time zone. Check forecast time against the site time zone.
Keep credentials and service settings outside the pack. Save the pack revision with each result.
When the model changes, clear the previous site data. Load a matching pack or open the [generic profile](translator.md).

## 1. What to get and from where  (**SHOULD**)

| Data | Recommended source | Goes to |
|---|---|---|
| Buildings around the site | The SDK geodata: `client.buildings.getBuildingsInArea(polygon, { analysisType })` (TypeScript), `client.buildings.get_area(polygon)` (Python) | `buildings` for ground analyses (**M10**). See [surroundings](translator.md) for facade shade. |
| Trees around the site | `client.vegetation.getArea(polygon, { analysisType })` (Python: `client.vegetation.get_area`) | `trees`, and low-poly copies in `layers.context` |
| Ground materials | `client.groundMaterials.getArea(polygon, { analysisType })` (Python: `client.ground_materials.get_area`) | `ground`, where the model has no ground |
| Bare-earth terrain | An open or licensed bare-earth DTM (for example DeltaDTM, CC BY 4.0, about 30 m) | `layers.terrain` for the far ring, and experimental flood or 3D wind studies that use terrain |

- Pass `analysisType`. The SDK then uses the read margin of that analysis (it differs by reader: for buildings 256 m for the wind analyses and 384 m for the others; trees and ground materials use larger values; read the margin from the SDK result and check it for your version). Omit it for the widest margin, which fits every analysis.
- Read the area GROWN by that margin around your site box.
- Some regions have no Infrared city data. There the SDK reads Overture Maps. In TypeScript this needs `hyparquet`. In Python it needs the `[geodata]` extra.
- A read can fail for some tiles. The result lists `failedTiles`. Their data is MISSING: show a warning and count the tiles. (**MUST M18**: missing data must be shown.)

## 2. Terrain: bare earth, never a surface model  (**MUST M14**)

- Use a BARE-EARTH model (DTM). Never use a surface model (DSM, for example Copernicus GLO-30) as bare earth. A DSM includes buildings and trees (up to tens of metres in a city) and has pits of several metres.
  A flood service that falls back to a surface model gave deep pits that were most likely terrain artefacts. (Observed in our runs; we did not run a controlled A/B test.)
- Check the licence. Some bare-earth products are non-commercial (for example FABDEM, CC BY-NC-SA).
- Vertical datum: some open DEMs use EGM2008 orthometric heights. A national datum can differ. Check the offset before you mix a DEM with local heights.
- Resolution: 30 m cannot show a 3 m canal or a 0.15 m kerb. Use it for the far ring and large slopes. On a flat site a 1 m error is as large as the whole relief: say that depths are indicative.
- A pattern for far terrain (**MAY**): take the relief about a reference level in the model (the plaza), set it to 0 inside the city box, fade it in with a smoothstep over a ramp (for example 200 m) outside the box, and leave out triangles fully inside the box.
  The model's own terrain then meets it with no step.

## 3. Checks (do them before you use the data)

1. **Overlay on the model.** (**MUST M20**) Draw the fetched building outlines, trees and ground polygons over the model's top view, and over a satellite image if you have one. LOOK at it.
2. **Alignment number.** (**MUST M9**) The residual offset must be below the pixel of your image (below 10 m for a 10 m image). A fetched polygon is framed at ITS south-west corner. A mesh without its `origin` sits about 25 m off.
   Shift each mesh by the difference of the two corners (an equirectangular shift with `R * cos(lat0)`), and test with a known building.
3. **No double buildings.** (**SHOULD**) Remove duplicates where the model supplies buildings. Check actual coverage along a route. A box can include gaps in the survey. Count the removed buildings.
4. **Heights.** (**SHOULD**) Many public buildings have no height. Use floors times 3 m or a district default, and MARK those buildings. A footprint can cover only a podium. Check the roof height separately.
5. **Terrain.** (**SHOULD**) Compare the DTM with the model's ground at a known point. Check for a step at the box edge (look from the side). Check water lies below land.
6. **Trees.** (**SHOULD**) Compare the count and the sizes with the model's plants. Map tree points have no height or crown: size them by a rule and say so.
7. **Licences.** (**MUST**, legal) Write the source and licence of every layer into the report. Show attributions in the app.

## 4. When the SDK data is not enough  (**MAY**)

Other open sources can check the SDK data or fill a gap: building footprints (Overture, OpenStreetMap), tree points, land cover (ESA WorldCover), imagery (Sentinel-2). Keep the source in your manifest.
Drainage networks, canal sections and tide boundaries are usually NOT open: flood results need them. Say what is missing.
