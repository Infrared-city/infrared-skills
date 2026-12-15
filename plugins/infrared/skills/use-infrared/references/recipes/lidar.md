# From LiDAR points to site geometry

Use a reconstruction tool to make surfaces from the points. The SDK
needs meshes for buildings and terrain. It cannot use a LAS file directly.

## Check one tile first

Open the point cloud with your building footprints. Check the coordinate
reference system and units. Look at a plan view and a vertical section.
Check that roof edges match the footprints and that the ground is below
the roofs.

If the source stores small offsets and a large origin, restore the survey
coordinates in double precision. With single precision, close points can
fall on the same line. The [MALiBU3D example](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook/scripts/malibu)
writes a LAS file and keeps the original land cover labels.

## Make the layers

- **Buildings.** A building label can cover several roofs. Use footprints
  to separate buildings. For a simple model, [extrude each footprint](../byo-inputs.md#extrude-a-footprint-in-python)
  by the roof height above the local ground. Give each closed mesh its own ID.
- **Terrain.** Use verified ground points to make a surface that covers
  the site. Roof and tree points in the surface can put buildings on
  false hills. For sky view, pass the surface as
  `ground_geometry={"terrain": mesh}` on the [request](../python/surfaces-and-sensors.md#terrain-and-context-shade).
- **Trees.** A canopy label can cover several trees. Use a tree inventory
  or separate the crowns first. Supply [one point per tree](../byo-inputs.md#trees).

## Check the fit before a run

[Reproject](../geospatial-crs.md#getting-to-wgs84) the horizontal coordinates
to WGS84. Keep tree points in `[lon, lat]`. For each mesh vertex, use
`lon_lat_to_local(origin, lon, lat)` or `lonLatToLocal(origin, lon, lat)`
with the [same site origin](../geospatial-crs.md#the-sdk-projection).
Use one height reference in metres for buildings and terrain.

Draw the meshes together. If buildings look too tall, check whether you
used roof elevation as building height. If they float above the ground,
check [terrain alignment](../analyses/11-terrain-and-context.md#terrain_alignment)
before you [preview the area](../python/quickstart.md#preview-and-run).
