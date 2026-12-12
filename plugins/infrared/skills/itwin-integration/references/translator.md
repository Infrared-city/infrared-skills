# The translator: model to Infrared SDK inputs

Levels: **MUST** (with an ID), **SHOULD**, **MAY**. Site data around the model is a step before this one: [site-data](site-data.md).
Contents: 1 Input shapes · 2 Pipeline · 3 Size rules · 4 Profile · 5 Generic profile · 6 Memory budget · 7 Ground, terrain, decks · 8 Surroundings · 9 Zones · 10 Checks

The translator is the hardest part. A wrong input gives a confident, wrong result. Prove it with pictures before you run anything paid.

## 1. The SDK input shapes  (**MUST**: the SDK contract)

| Layer | Shape | Notes |
|---|---|---|
| `city` | GeoJSON Polygon `[lon, lat]` | The site box. |
| `buildings`, `installations` | `{ id: { coordinates: [x, y, z, ...], indices: [...], material?, "roof-material"? } }` | Metres in the SDK frame. One `material` per entry and one `roof-material`. No material per triangle. |
| `trees` | `{ id: GeoJSON Feature }`, Point `[lon, lat]` | Properties `height`, `crownDiameter`, `modelId`, `tree-type`, `genus`. Give height and crown. |
| `ground` | `{ material: FeatureCollection }` | Polygons in lon/lat. Names `asphalt`, `concrete`, `soil`, `vegetation`, `water`. `building` is refused. |
| `layers.terrain` | Terrain meshes in the frame | Real z. Fill gaps with z 0: a gap shows as flat full sun. |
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
   SELECT g.ECInstanceId id, c.CodeValue cat, p.CodeValue model, g.UserLabel label,
          g.Origin.X ox, g.Origin.Y oy, g.Origin.Z oz, g.BBoxLow.X lx, g.BBoxLow.Y ly, g.BBoxLow.Z lz,
          g.BBoxHigh.X hx, g.BBoxHigh.Y hy, g.BBoxHigh.Z hz, g.Yaw yaw
   FROM bis.GeometricElement3d g
   JOIN bis.Category c ON c.ECInstanceId = g.Category.Id
   JOIN bis.Element p ON p.ECInstanceId = g.Model.Id
   ORDER BY g.ECInstanceId
   ```
   About 200,000 elements read in about 1.5 s in one test. Page with `limit` and `offset`.
3. **Choose a profile** (section 4): a special profile when the model has its elements, else a generic one.
4. **Map each element to a layer** with an ordered rule list. First match wins. Layers: `building`, `installation`, `tree`, `ground`, `skip`.
   A building or installation rule gives a MERGE KEY: elements with the same key become ONE input per material. The key matches `^[a-z0-9][a-z0-9._-]*$`. Count elements no rule maps and show the count.
5. **Place the site box.** The centre of the focus elements plus a size, clipped to the model's extents and rounded to a grid. With no focus rule, use the trimmed extent (section 5).
6. **Drop what does not count before you export geometry.** Rules by category first, then by size: drop an element when its bounding-box diagonal or its second-largest side is under a limit.
7. **Export geometry in batches** with the host's ASYNC export (**MUST M4**): batches of about 2,000 elements, a yield after each batch, chord tolerance about 0.1 m. The async call can return pieces in any order.
   Keep them and replay them in the order of the batch's element list, so the inputs are the same from read to read.
8. **Merge and cut.** Merge pieces by group and material into entries `"<group>.<preset>"`. Cut each triangle to the site box (Sutherland-Hodgman). Convert to the SDK frame.
9. **Materials.** Look up the render-material name first, then the category. No match gives "unmapped": the entry has NO `material`. Never invent a material. (**MUST M18**)
10. **Simplify** each group with the SDK: `weldMeshes`, then `simplifyMeshes` (`maxErrorM`, `lockBorder`). Do not write your own decimation. Run it in the SDK worker. (**SHOULD**)
11. **Budget check** (section 6). (**MUST M11**)
12. **Trees.** One feature per plant element, from its origin and bounding box. No mesh read. Unknown species get a size archetype and are not dropped. (**SHOULD**)
13. **Ground, terrain, decks** (section 7).
14. **Zones** (section 9).
15. **Surroundings** (section 8). (**MUST M10**)
16. **Return** `{ buildings, installations, trees, ground, frame, manifest }`. Keep `elementToInput`: Bentley element id to input key. Results map back to elements with it. (**SHOULD**)
Run the heavy post-steps (13 and 14: polygon unions took 13 s on a large model) in a worker, not on main. (**MUST M4**)

## 3. Size and level-of-detail rules  (**SHOULD**; every number is **MAY**)

Dropping small parts is a **SHOULD**: the memory budget (M11) forces some reduction. Keep the numbers as data in a profile and tune them per site. Examples that worked on one large venue model:

| Rule | Example value | Drops |
|---|---|---|
| Thin members | second-largest side under 0.6 m | rods, columns, beams, railings, cables |
| Small parts | bounding-box diagonal under 3 m (ground analyses), under 1 m (facade analyses) | seats, signs, bolts, small fixtures |
| Shells | simplify a dome or canopy to its outer shell, 0.3 to 0.5 m error | roof skins with thousands of parts |
| Default | simplify error 0.2 m for ground analyses, 0.05 m for facade analyses | everything else |

## 4. The profile as data  (**SHOULD**; the JSON schema is **MAY**)

Keep the rules in a profile: a plain JSON object a user can edit, validated on load. **MUST:** validate it and refuse an unknown key (a typo must not be dropped silently).
An example shape:

```json
{
  "version": "profile/1", "id": "my-site", "label": "My site", "preset": "generic",
  "site": { "focusCategory": "^Zone", "sizeM": [1200, 1380], "marginM": 50, "maxSizeM": 1500, "roundM": 10 },
  "categories": [
    { "category": "^Tree", "regex": true, "to": "tree" },
    { "category": "Roads", "to": "ground", "ground": "asphalt" },
    { "category": "Railing", "to": "ignore" },
    { "category": "Roof", "to": "installation", "group": "roof" }
  ],
  "zones": [ { "id": "plaza", "pc": [[[0,0],[10,0],[10,10],[0,10],[0,0]]] },
             { "id": "gate-$1", "category": "^Gate_(.*)$", "bufferM": 10 } ],
  "minDiagonalM": 3, "minCrossSectionM": 0.6,
  "simplify": [ { "group": "^dome$", "maxErrorM": 0.5 } ], "simplifyDefaultM": 0.2
}
```
- User category rules come BEFORE the preset rules. User zones are added on top of the preset zones and are sampled first.
- A saved profile belongs in the read cache key: a new profile forces a new read. Results pin the profile they were made with, and a profile change marks earlier results outdated.
- A category list for a Setup screen needs one `GROUP BY` query on categories. No geometry read.

## 5. The generic profile  (**SHOULD**; the numbers are **MAY**)

Use it when no special profile matches. It knows nothing about the site:
- Every physical element is a building piece, one merged input per model (key `m-<model-slug>`). Plant categories are trees. Hardware (`Nut|Bolt|Washer|Rivet|Screw|Handle|Anchor|Weld`) is skipped.
- Site box = the 2 % to 98 % extent of the element origins (cuts outliers) plus a margin (50 m), at most 1,500 m per side, clipped to the extents, rounded to 10 m. A stray element 50 km away must not stretch the box. Test it.
- No ground rules, so no terrain from the model. No zones: the user draws areas.
- Run it on a second real model and look at the overlay before you rely on it. We could not do that.

## 6. Memory budget per tile  (**MUST M11**)

The SDK cuts the city into 512 m tiles. A thermal job can run out of memory when a tile holds too much geometry. A WebAssembly out-of-memory ends the worker, after you paid.
Estimate before you price, and refuse a tile that is over:
- An estimate that fitted our tests (confirm the current figures with Infrared): about 0.5 GB + 0.032 GB per 1,000 installation triangles + 0.005 GB per 1,000 building triangles per tile, against a limit of 8 GB. We used a stricter 4 GB. (The limit and our margin are **MAY**.)
- Count triangles per tile from the FINAL meshes: each triangle goes to the tile of its centroid (`floor(x / 512)`, `floor(y / 512)`).
- A venue model with 1.6 M building triangles and 630,000 installation triangles in one tile was refused. After removing railings, seats and cables and reducing the dome to its shell, about 60,000 triangles ran fine.
- Facade analyses have their own limit on sensors per building (about 290,000 in our tests).

## 7. Ground, terrain, decks  (**SHOULD**; rule values **MAY**)

- Ground: take the TOP faces of ground elements. The highest surface wins; at equal height the strongest material wins (for example asphalt, soil, vegetation, concrete, water). Clip to the city polygon.
  Snap input to 1 cm and retry a failed polygon operation at 1 mm: polygon clipping is not robust on raw floats.
- Terrain: the top faces at real z plus a z 0 fill of every gap. No hole.
- Decks: a horizontal face of a deck building that lies above the terrain becomes terrain, so a pedestrian stands on it and the ground result is drawn on it.
- Footprint: a grid of cells that hold model ground. The SDK computes on the WHOLE city box, also where the model has nothing (across a river). Show a result only inside the footprint.
  A fill plane or base terrain that covers most of the box must not count.

## 8. Surroundings: buildings, low-poly context, far terrain  (**MUST M10**)

This is where tile seams come from.
- A tile job sees full geometry only in its detail zone: the 512 m tile plus a margin. Outside it, only `buildings` get far copies, within a reach of about `min(height / tan 5 degrees, 2,500 m)` (a figure from the SDK team's notes: confirm it). Trees and installations get none.
- In our tests the SDK removed `context` triangles inside the detail zone (warning `CONTEXT_IN_DETAIL_ZONE`). Surroundings given as `context` vanished near every tile: shadows stopped at tile edges.
- So for ground analyses: **MUST** put the surrounding buildings in `buildings`. Drop a fetched building whose centre is inside the model box.
- **SHOULD** also give trees and installations once more as LOW-POLY copies in `layers.context` (a closed 6-sided bipyramid per tree; a copy of each installation; reach about 600 m). Inside the detail zone the SDK cuts them and uses the full items. They complement each other.
- Seams are reduced, not removed. One can stay at the lowest-sun hour (trees and installations a little beyond a tile; low buildings beyond the 5 degree rule). Look at that hour.
- For facade analyses the surroundings stay a `context` layer. Whether a building in `buildings` would get facade sensors is an open question: test it.
- `update` and `price` of a saved city refuse `contextBufferM`. Only plain area runs accept it.
- Far terrain: see [site-data](site-data.md) section 2.

## 9. Zones  (**SHOULD**; kinds and names **MAY**)

A zone is the plan outline of ground elements of a category set, cut to the city box, in lon/lat. Useful rule kinds: by category (a capture group names the zone), by compass side of the element centre seen from a centre point,
from an installation entry (for example station decks, with a buffer), or a manual ring. A point lies in the FIRST zone that holds it, so list the most specific first. Add a `site` zone last.
Cards, annotations and alerts read statistics per zone ([widget-queries](widget-queries.md)).

## 10. Check the translator  (**MUST M20**, **M11**)

- Overlay the inputs on the model top view and LOOK ([tests-and-checks](tests-and-checks.md) section 1).
- Parity (**SHOULD**): the sync export and the async export give the same element ids, triangle counts and geometry hash.
- Read the manifest: elements, mapped, unmapped, kept, dropped by category, dropped by size, buildings, installations, trees. Read the unmapped list: a long one is a missing rule. `budget.worst.over` must be false.
