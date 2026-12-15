# Take a Rhino model into Infrared and draw the result

Follow the [setup guide](grasshopper.md) first. Use the
[mesh and conduit helpers](../../../../../../cookbook/snippets/grasshopper_mesh.py)
in Rhino. The [texture and statistics helpers](../../../../../../cookbook/snippets/grasshopper_texture.py)
also work outside Rhino with NumPy.

## Check the model

1. Set the site origin at the south-west corner of the polygon bounds.
   Use `SiteFrame` to convert model units to metres and turn the model
   to true north. Check x east, y north and z up. Use `to_model` to
   reverse the change when you draw.
2. Use `aoi_polygon` for a rectangular site. The polygon, trees and ground
   materials use WGS84 longitude and latitude. Buildings, terrain and
   context use site metres. See [input formats](../byo-inputs.md).
3. Give each building a stable, unique ID. Combine the mesh parts of one
   Brep with `Append`. Keep buildings that touch separate. Welding them
   together can remove a wall you want to measure.
4. Call `building_entry` for each mesh. It copies whole arrays, splits
   quads, rounds site coordinates to millimetres and calls `clean_mesh`.
   Inspect open shells. Cleaning can correct the direction of a closed
   solid but cannot close a missing wall.
5. Check the triangle count. Default meshing can split a flat panel into
   many triangles. Simplify flat panels and distant hills. Keep the full
   height of neighbours that cast shade.

## Read the result

For ground, use `result.physical_grid(np.float32)`. The stored type
depends on the analysis. NaN marks missing data. Row zero is south.
Place the grid with `result.bounds`. Use a class legend for pedestrian
wind comfort. Its numeric legend limits can be `None`.

For walls and roofs, call `result.columns.render_buffers()` before
closing the client. A stored result can need the original `layout`.
Use `columns.has_value(i)` to check a cell. Zero can be a real value.

| If you need | Use |
|---|---|
| Area, mean and peak by building | `result.building_aggregates` |
| Values in a selected region | `columns.physical_values()` and `building_stats(columns, mask)`. The helper uses full cell areas, including at edges. |
| A wall scale unaffected by bright roofs | `wall_limit(buf)` on valid wall cells. Use one scale for all variants. |
| Cell positions | [Surface frames and cell centres](../surface-results-integration.md) |

## Draw large results

Repeated calls from Python to Rhino for each point can take minutes.
Use `make_mesh` to copy contiguous arrays in bulk. Check the counts.
For small models, `colour_mesh` builds the colour list once. Keep the
vertex order after you assign colours. `Compact()` can change it.

For a ground map, use one rectangle or give the terrain planar texture
coordinates. Set v = 0 at the south edge. `write_png` flips the rows
once. A second flip puts the north end of the grid in the south.

For a large facade, draw the outline and use a texture for the cells.
This avoids two triangles per cell.

1. Give `facade_atlas` the render buffers, colour table and limits.
   Use 256 RGB colours and one extra colour for missing data.
2. For each page, save the image with `write_png`. Pass its positions
   and texture coordinates to `page_mesh(frame, pos, uv)`.
3. Check a cell centre on each side of the building. If colours bleed
   across edges, check the repeated border around each surface. The
   packer groups similar orientations, uses power-of-two image sizes
   and fills empty space with the page mean colour.

## Preview and bake

Grasshopper preview shows vertex colours. For textures, use one
`IRConduit` per component and Rhino's Rendered mode. Empty and disable
the old conduit before you enable a replacement.

Keep the raw result before you bake. Store the PNG files beside the
`.gh` file so that the materials can find them later. Use one white
material per page with `SetBitmapTexture` and `MaterialFromObject`.
Tag each object with the component ID and variant. On a new bake,
replace only objects with both tags. Check the return value of `AddMesh`.
See [common drawing problems](grasshopper-pitfalls.md).
