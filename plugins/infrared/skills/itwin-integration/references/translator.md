# The translator: model to Infrared SDK inputs

Levels: **MUST** (with an ID), **SHOULD**, **MAY**. Site data around the model is a step before this one: [site-data](site-data.md).
Contents: 1 Input shapes · 2 Pipeline · 3 Size rules · 4 Profile · 5 Generic profile · 6 Memory budget · 7 Ground, terrain, decks · 8 Surroundings · 9 Zones · 10 Checks

The translator is the hardest part. A wrong input gives a confident, wrong result. Prove it with pictures before you run anything paid.

## 1. Input shapes (**MUST M9**, **M12**)

These are [saved city](../../use-infrared/references/saved-city.md) layer names (preview).
For an area request, map them to the installed SDK types. Check the [coordinate rules](../../use-infrared/references/geospatial-crs.md).

| Layer | Shape | Notes |
|---|---|---|
| `city` | GeoJSON Polygon `[lon, lat]` | A closed site boundary in WGS84 degrees. |
| `buildings`, `installations` | `{ id: { coordinates: [x, y, z, ...], indices: [...], material?, "roof-material"? } }` | Metres in the SDK frame. One `material` per entry and one `roof-material`. No material per triangle. |
| `trees` | `{ id: GeoJSON Feature }`, Point `[lon, lat]` | Properties `height`, `crownDiameter`, `modelId`, `tree-type`, `genus`. Give height and crown. |
| `ground` | `{ material: FeatureCollection }` | Polygons in lon/lat. Names `asphalt`, `concrete`, `soil`, `vegetation`, `water`. `building` is refused. |
| `layers.terrain` | Terrain meshes in the frame | Use measured heights. Check gaps and record any fill (section 7). |
| `layers.context` | Meshes | Low-poly copies for the context zone (section 8). |

**Frame (MUST M9).** `x = R * dLon * cos(lat0)`, `y = R * dLat`, with R = 6,371,000 m (a sphere, NOT Web Mercator). The origin is the south-west corner of the bounding box of the city polygon. z is metres up.
Convert from the model once, in one place:

```ts
const R = 6_371_000, rad = Math.PI / 180;
// origin = [lon0, lat0] = south-west corner of the bounding box of the city polygon
const toLocal = ([lon, lat]: [number, number]) =>
  [R * (lon - lon0) * rad * Math.cos(lat0 * rad), R * (lat - lat0) * rad] as const;
```
Chain from model coordinates: project coordinates, then ECEF through the model's `ecefLocation` transform, then longitude and latitude (`Cartographic.fromEcef`), then this formula.

## 2. The pipeline step by step  (the ORDER is **SHOULD**; module names are **MAY**)

1. **Get the model.** (**MUST M4**) Read it in the backend through the host's public API. In a test harness you may open a COPY of a model file. Never open a model file inside the host.
2. **Read the elements by ECSQL in pages**, with a yield between pages. Columns: element id, model code, category code, `UserLabel`, origin, bounding box low and high, yaw.
   ```sql
   SELECT g.ECInstanceId id, g.ECClassId classId, g.Model.Id modelId, c.CodeValue cat, p.CodeValue model, g.UserLabel label,
          g.Origin.X ox, g.Origin.Y oy, g.Origin.Z oz, g.BBoxLow.X lx, g.BBoxLow.Y ly, g.BBoxLow.Z lz,
          g.BBoxHigh.X hx, g.BBoxHigh.Y hy, g.BBoxHigh.Z hz, g.Yaw yaw
   FROM bis.GeometricElement3d g
   JOIN bis.Category c ON c.ECInstanceId = g.Category.Id
   JOIN bis.Element p ON p.ECInstanceId = g.Model.Id
   ORDER BY g.ECInstanceId
   ```
   Page with `limit` and `offset`. Resolve class IDs to schema and class names. Query the properties in each rule for the applicable classes.
   Inspect sample geometry, labels, units and extents. Record the active iTwin, iModel and changeset. Discard a partial read if the source changes.
3. **Choose a profile** (section 4): a special profile when the model has its elements, else a generic one.
4. **Map each element to a layer** with an ordered rule list. First match wins. Layers: `building`, `installation`, `tree`, `ground`, `ignore`.
   A building or installation rule gives a MERGE KEY: elements with the same key become ONE input per material. The key matches `^[a-z0-9][a-z0-9._-]*$`. Count elements no rule maps and show the count.
5. **Define the site** (section 4). Keep a separate margin for objects that affect the site.
6. **Filter detail** by role before export. Apply size limits only to parts that the decision does not need (section 3).
7. **Export geometry in batches** with the host's ASYNC export (**MUST M4**): batches of about 2,000 elements, a yield after each batch, chord tolerance about 0.1 m. The async call can return pieces in any order.
   Keep them and replay them in the order of the batch's element list, so the inputs are the same from read to read.
8. **Merge and cut.** Merge pieces by group and material into entries `"<group>.<preset>"`. Clip to the input extent, including the margin. Keep the study polygon separate. Close cut solids where required. Convert to the SDK frame.
9. **Materials.** Look up the render-material name first, then the category. No match gives "unmapped": the entry has NO `material`. Never invent a material. (**MUST M18**)
10. **Simplify** each group with the SDK: `weldMeshes`, then `simplifyMeshes` (`maxErrorM`, `lockBorder`). Do not write your own decimation. Run it in the SDK worker. (**SHOULD**)
11. **Prepare the budget check** (section 6). Include the final layers in step 16. (**MUST M11**)
12. **Trees.** One feature per plant element, from its origin and bounding box. No mesh read. Unknown species get a size archetype and are not dropped. (**SHOULD**)
13. **Ground, terrain, decks** (section 7).
14. **Zones** (section 9).
15. **Surroundings** (section 8). (**MUST M10**)
16. **Check the final inputs** (section 10). Return the layers, frame, manifest and `elementToInput` map for each profile. Include source IDs for every piece. Save the map with the run.
Run polygon unions and other heavy work in a worker. (**MUST M4**)

## 3. Size and level-of-detail rules  (**SHOULD**; every number is **MAY**)

Use separate settings for ground and facade analyses. Exempt required paths, barriers, rails, pipes and screens from size filters (**MUST M26**).
Test these example limits on the input overlay before you use them.

| Rule | Example value | Drops |
|---|---|---|
| Thin members | second-largest side under 0.6 m | minor rods and cables |
| Small parts | bounding-box diagonal under 3 m (ground analyses), under 1 m (facade analyses) | signs, bolts, small fixtures |
| Shells | simplify a roof or canopy to its outer shell, 0.3 to 0.5 m error | roof skins with thousands of parts |
| Default | simplify error 0.2 m for ground analyses, 0.05 m for facade analyses | everything else |

## 4. The profile as data  (**SHOULD**; the JSON schema is **MAY**)

Keep the rules in a versioned profile. Validate it on load. Reject unknown keys, invalid patterns, empty groups and conflicting site options.
The following JSON is an example of app data. Use the names and property types from the open iModel.

```json
{
  "version": "profile/1", "id": "route", "preset": "generic",
  "site": { "corridor": { "points": [[0, 0], [200, 0], [260, 40]], "bufferM": 25 } },
  "categories": [
    { "ecClass": "Bridge:Deck", "to": "installation", "group": "deck-west" },
    { "ecClass": "Road:Deck", "property": { "name": "Level", "equals": 0 }, "to": "ground", "ground": "asphalt" },
    { "category": "Footway", "to": "ground", "ground": "concrete" },
    { "category": "^Tree", "regex": true, "to": "tree" },
    { "model": "Warehouses", "userLabel": "West", "to": "building", "group": "warehouse-west" },
    { "category": "Fasteners", "to": "ignore" }
  ],
  "ground": { "openingCells": 0 },
  "zones": [{ "id": "path-west", "pc": [[[0,0],[10,0],[10,2],[0,2],[0,0]]] }],
  "simplify": [{ "group": "^warehouse-west$", "maxErrorM": 0.2 }]
}
```

### Match elements

- Use an ordered list. Put specific rules before broad rules and profile rules before defaults. The first match wins.
- Match **all** fields in one rule. Match category, ECClass, model code or `modelId`, user label and typed property values. Use exact text unless the rule enables a regular expression.
- Treat a missing property as a failed match. Check units and the meaning of each value. Verify that level zero is at grade.
- Give each asset that needs its own reading a stable group. Keep the same IDs across reads. If several elements share a piece, report a group value.
- Show match counts by rule, ignored elements and fallback matches. A category list needs only a grouped query. Read the effective profile if a saved override hides an edit.
- Include the profile revision in the cache key. Read the model again after a change. Mark results from the previous profile as outdated.

### Choose one site shape

- **Box.** Use the centre of selected elements and a size in metres. Check the limits against the model extents.
- **Polygon.** For example, use `{"polygon":[[[0,0],[70,0],[40,30],[0,0]]]}` as the site. Use closed rings in project metres, outer ring first. Check holes and intersections.
- **Corridor.** Buffer a line in project metres on both sides. Check bends and ends. Divide a long route into sections. Keep enough surroundings for shade and wind at each end. Assign each reporting cell to one section to avoid double counts.

Transform the boundary to WGS84 before the SDK request. Use the southwest corner of its bounding box for the mesh origin.
Keep a map from each section or zone to its source elements. Apply the polygon mask when the result covers a larger box.

## 5. The generic profile (**SHOULD**)

Use it to inspect a new model. A possible fallback groups physical elements by model as buildings (`m-<model-slug>`), maps plants to trees and skips small hardware.
It has no ground rule. Check all fallback groups before use. A road or deck can become a building by mistake.
Let the user draw zones if none exist.

For a default box, try the 2nd to 98th percentiles of element origins plus a margin. Limit the size and round it to a grid.
Check both route ends. A distant element must not stretch the box. An explicit corridor or polygon takes precedence.
Test on a second model with different codes and extents.

## 6. Memory budget per tile  (**MUST M11**)

The SDK cuts the city into 512 m tiles. A thermal job can run out of memory when a tile holds too much geometry. A WebAssembly out-of-memory ends the worker, after you paid.
Estimate before you price, and refuse a tile that is over:
- An estimate that fitted our tests (confirm the current figures with Infrared): about 0.5 GB + 0.032 GB per 1,000 installation triangles + 0.005 GB per 1,000 building triangles per tile, against a limit of 8 GB. We used a stricter 4 GB. (The limit and our margin are **MAY**.)
- Count triangles per tile from the FINAL meshes: each triangle goes to the tile of its centroid (`floor(x / 512)`, `floor(y / 512)`).
- Facade analyses have their own limit on sensors per building (about 290,000 in our tests).

## 7. Ground, terrain, decks  (**SHOULD**; rule values **MAY**)

- Ground: take the TOP faces of ground elements. The highest surface wins; at equal height the strongest material wins (for example asphalt, soil, vegetation, concrete, water). Clip to the city polygon.
  Snap input to 1 cm and retry a failed polygon operation at 1 mm: polygon clipping is not robust on raw floats.
- Terrain uses the top faces at their measured heights. Check the vertical datum. Inspect gaps before you fill them. Record the source, extent and method of each correction. Check pits before a flood study (beta).
- **MUST M26** Preserve the clearance under elevated decks, ramps and shelters. Use a separate structure for the deck. Check the [analysis inputs](../../use-infrared/references/analyses-at-a-glance.md). A ground cell below a deck gives no reading on the deck.
- Build the footprint mask from mapped ground inside the site. Exclude fill, base planes and cells inside buildings. Use this mask for display and ground statistics.
- **MUST M26** Footprint thinning can erase a path or split a route. Disable erosion and morphological opening for linear features (for example `openingCells: 0`). Check the complete route and the narrowest crossing after rasterisation. If the grid cannot resolve the feature, report the limit. Do not widen it silently.

## 8. Surroundings: buildings, low-poly context, far terrain  (**MUST M10**)

This is where tile seams come from.
- A tile job sees full geometry only in its detail zone: the 512 m tile plus a margin. Outside it, only `buildings` get far copies, within a reach of about `min(height / tan 5 degrees, 2,500 m)` (a figure from the SDK team's notes: confirm it). Trees and installations get none.
- In our tests the SDK removed `context` triangles inside the detail zone (warning `CONTEXT_IN_DETAIL_ZONE`). Surroundings given as `context` vanished near every tile: shadows stopped at tile edges.
- So for ground analyses: **MUST** put the surrounding buildings in `buildings`. Remove duplicate buildings where the model has coverage. Keep nearby buildings in gaps.
- **SHOULD** also give trees and installations once more as LOW-POLY copies in `layers.context` (a closed 6-sided bipyramid per tree; a copy of each installation; reach about 600 m). Inside the detail zone the SDK cuts them and uses the full items. They complement each other.
- Seams are reduced, not removed. One can stay at the lowest-sun hour (trees and installations a little beyond a tile; low buildings beyond the 5 degree rule). Look at that hour.
- For facade analyses, check the selected sensor surfaces and the shade from nearby buildings. Keep obstructions inside the detail zone in the active geometry. Use `context` for distant shade only.
- `update` and `price` of a saved city refuse `contextBufferM`. Only plain area runs accept it.
- Far terrain: see [site-data](site-data.md) section 2.

## 9. Zones  (**SHOULD**; kinds and names **MAY**)

A ground zone is a plan outline in longitude and latitude. Clip it to the site polygon. Useful rule kinds: by category (a capture group names the zone), by compass side of the element centre seen from a centre point,
from an installation entry (for example a buffer around a shelter), or a manual ring. A point lies in the FIRST zone that holds it, so list the most specific first. Add a `site` zone last.
Cards, annotations and alerts read statistics per zone ([widget-queries](widget-queries.md)).

## 10. Check each profile before pricing (**MUST M20**, **M11**, **M25**, **M26**)

- Overlay the inputs on the model top view and LOOK ([tests-and-checks](tests-and-checks.md) section 1).
- Parity (**SHOULD**): the sync export and the async export give the same element ids, triangle counts and geometry hash.
- Read the manifest: elements, mapped, unmapped, kept, dropped by category, dropped by size, buildings, installations, trees. Read the unmapped list: a long one is a missing rule. `budget.worst.over` must be false.
- Count usable site inputs after clipping, filtering and simplification. Exclude ignored items, terrain fill, surrounding data and empty meshes.
- If neither ground nor buildings remain, stop with "No site elements mapped to ground or buildings." List unmatched classes, categories and models. Show the effective rules.
- Check the layers that the decision needs. For a path study, require mapped ground and a continuous mask. For a roof study, require a mapped building with the target roof. Verify each required zone or piece.
- On failure, return the reason to the UI and agent. Do not request a quote or start a run. Correct the profile and inspect the new overlay first.
