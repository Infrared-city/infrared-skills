# iTwin coordinates and result tiles

Use this with the [iTwin guide](itwin.md). Start with a building you
can recognise in plan and a point whose height you know.

## Contents

- [Read the elements](#read-the-elements)
- [Set the frame](#set-the-frame)
- [Check memory per tile](#check-memory-per-tile)
- [Read ground values](#read-ground-values)
- [Place facades and roofs](#place-facades-and-roofs)

## Read the elements

Read the open iModel through the backend API. Page this ECSQL query
and yield between pages so that Studio can respond.

```sql
SELECT g.ECInstanceId id, c.CodeValue cat, p.CodeValue model,
       g.UserLabel label, g.Origin.X ox, g.Origin.Y oy, g.Origin.Z oz,
       g.BBoxLow.X lx, g.BBoxLow.Y ly, g.BBoxLow.Z lz,
       g.BBoxHigh.X hx, g.BBoxHigh.Y hy, g.BBoxHigh.Z hz, g.Yaw yaw
FROM bis.GeometricElement3d g
JOIN bis.Category c ON c.ECInstanceId = g.Category.Id
JOIN bis.Element p ON p.ECInstanceId = g.Model.Id
ORDER BY g.ECInstanceId
```

1. Map categories to buildings, installations, trees and ground. List
   unmapped elements so the user can check what is missing.
2. Set the site box around the selected elements. Without a selection,
   we used the 2nd to 98th percentile of the origins on each horizontal
   axis, plus a margin. One stray point can stretch the site for kilometres.
   Draw the box and check that all important buildings fit.
3. Export geometry in batches with the async API. Pieces can arrive in
   any order. Collect them by element ID and replay them in the original
   element order. This keeps the inputs stable between runs.
4. Look up the render material, then the category. **Never invent a
   material.** A guess can change the heat map. Leave `material` out
   and mark the entry as unmapped. Keep the element ID for picking.
5. Clip to the box. For ground polygons we snapped vertices to a 1 cm
   grid. When a polygon operation failed, we tried again at 1 mm.

## Set the frame

Transform project coordinates to Earth-centred, Earth-fixed (ECEF)
coordinates with the iModel's `ecefLocation` transform. Use
`Cartographic.fromEcef` to get longitude and latitude. Use radians
throughout the calculation. Convert GeoJSON degrees to radians first.

The SDK uses a sphere of radius 6,371,000 m. Web Mercator gives the
wrong scale. Take `lon0` and `lat0` at the south-west corner of the
city polygon's bounding box. Keep the cosine at that latitude.

```text
x east  = 6371000 * (lon - lon0) * cos(lat0)
y north = 6371000 * (lat - lat0)
z up    = height in metres relative to the model datum
```

Pass fetched buildings with their `origin` intact. The SDK can then
move them into the run frame. When we passed bare meshes without the
origin, the buildings sat about 25 m off. Overlay the inputs on the
iModel before you pay. Look for duplicate neighbours and floating roofs.

## Check memory per tile

Count triangles in the final meshes. For a first estimate on a 512 m
thermal grid, assign each triangle to the tile of its centroid
(`floor(x / 512)`, `floor(y / 512)`). We used this estimate per tile:

```text
GB = 0.5 + 0.032 * installation_triangles / 1000
         + 0.005 * building_triangles / 1000
```

This estimate came from our models. A triangle can cross a tile edge.
Allow room for neighbours, buffers and the rest of the worker below
the 4 GiB limit. Check the heaviest tile before pricing. If it exceeds
the budget, remove small fittings, simplify shells and count again.

## Read ground values

Follow the [saved city links](../sharing-and-report-pages.md#build-your-own-viewer).
Check the index `format` string and encoding before you decode. Stop if
either is unknown. For `infrared-ground-tiles/1`, each index row gives
`[z, x, y, file, offset, length]`. At the finest zoom, read `length`
bytes from `files[file]` at `offset`. Decode the lossless WebP as bytes.

| Encoding | Code | No data |
|---|---|---|
| `value_u16_webp` | `R * 256 + G` | 65535 |
| `value_u8_webp` | `R` | 255 |

Mask no data first. Use `value = lo + step * code` from `facts.values`.
Check one known value for byte order. Sample the nearest pixel. Blending
can create false values along edges.

XYZ tile rows start in the north. SDK grid row 0 is south. For a drape,
keep the corners in SW, SE, NE, NW order and check the known building.
The SDK can compute the whole city box. Mask the picture to the actual
ground footprint. Exclude the fill plane from the mask.

## Place facades and roofs

1. Start with the SDK tileset at `facts.tiles`. In Studio we kept only
   leaf contents. The parent tiles repeated the geometry with coarser
   textures, so the viewer drew the model several times.
2. In a backend worker, decode meshopt, expand quantised positions and
   UVs and write plain GLB for the renderer. Read each shared layout
   once. Inlining a copy for every tile exhausted memory.
3. Colour the value texture with the layer legend. Use nearest sampling.
   For a pick, read the stored value. Display colours can blur.
4. Read the root `height`. Use `base_m` if supplied. Otherwise add
   `h0_orthometric_m` and the geoid separation `geoid_n_m`. Shift the
   tileset root along local up by the model base height minus this SDK
   base height, both relative to the same ellipsoid. Check the known
   point in side view. We once saw an 8 m gap.
