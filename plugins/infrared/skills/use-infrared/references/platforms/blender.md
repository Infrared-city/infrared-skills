# Blender

**Contents**

- [Setup](#setup) · [Read the model](#read-the-model) · [Coordinates](#coordinates)
- [Run](#run) · [Draw results](#draw-results) · [Check results](#check-results)
- [Troubleshooting](#troubleshooting)

## Setup

Use the [Blender scripts](https://github.com/Infrared-city/infrared-skills/tree/sdk-1.3-preview/cookbook/scripts/blender/).
Run `export_buffers.py` functions in the SDK environment.
Use Blender LTS for `blender_facade_results.py` and Pillow for `legend_overlay.py`.

## Read the model

Use the same buildings and surface grid for all the analyses.
In the context OBJ, use the building IDs as object names. The script
excludes the analysed buildings by name. Give each tree as
`[x, y, height, crown_diameter]` in the tree JSON file.

## Coordinates

Use metres with x east, y north and z up for the OBJ and the trees.
The result starts at the south-west corner of the polygon bounds.
Give this corner in model metres as `frame_offset`. The script adds
the offset when it builds the vertices.

## Run

Run each [surface analysis](../python/reference.md#surfaces-terrain-and-sensors)
in the SDK environment. Save one NPZ file per result. The third argument
must contain the building IDs that you sent in that run.

```python
from export_buffers import save_buffers

# Use the completed sky view and solar results for the same surfaces.
sw = (sw_x, sw_y)
building_ids = list(buildings.keys())  # Input meshes keyed by building ID
save_buffers(svf, "svf.npz", building_ids, frame_offset=sw)
save_buffers(solar, "solar.npz", building_ids, frame_offset=sw)
```

## Draw results

Render the facades and roofs from the saved buffers. The script scales
both camera offsets by the larger of the result width and depth in metres.
The close view targets the tallest surface. The aerial view targets the
centre of the result vertices.

```bash
Blender -b --factory-startup --python-exit-code 1 --python blender_facade_results.py -- \
  --analysis "svf.npz|Sky view factor (%)|0|100" \
  --analysis "solar.npz|Solar radiation (kWh/m2)|0|140" \
  --context model.obj --trees trees.json --out renders/
python legend_overlay.py renders/
```

For 1,843 buildings and 3.2 million cells, four analyses with two views
each took 24 s to render.

**Facade texture layout**

| Array | Shape | Use |
|---|---|---|
| `frames` | `(S, 9)` | `corner`, `u_step`, `v_step`, relative to `anchor` |
| `dims` | `(S, 3)` | `nu`, `nv`, start of the frame's cells in `values` |
| `outline` | `(T, 3, 2)` | `(s, t)` in cell units, `0..nu` and `0..nv` |
| `outline_offsets` | `(S + 1,)` | frame `f` owns triangles `offsets[f]:offsets[f+1]` |
| `values`, `valid` | `(C,)` | cell `k = start + j * nu + i` |

Compute each vertex as `anchor + corner + s * u_step + t * v_step` plus the model offset.
For the atlas block at `(px, py)`, set UV to
`((px + s) / W, (py + t) / H)`. Pad each block by 1 texel and copy the border cells into it.
Build meshes with `foreach_set`.

In Blender, pack the frames into one texture atlas
with one texel per cell. Use `Closest` sampling. Build one mesh from the outline triangles.
Reuse the mesh and atlas layout for matching grids. Add an atlas image and material
for each analysis. The script checks each layout and stops on a mismatch.

**Existing mesh**

Give each face corner one RGBA colour in mesh loop order.
This method works in Blender 4.5.

```python
# mesh is a Blender mesh. rgba is a NumPy array with one row per loop.
layer = mesh.color_attributes.new("svf", "FLOAT_COLOR", "CORNER")
layer.data.foreach_set("color", rgba.astype("float32").ravel())
```

For a mesh with one value per face, you can also keep a `FLOAT` face
attribute per run. Select that attribute in the shader and apply a
colour ramp. This shader method is not yet tested in a real run.

Blender 4.5 cannot import the [compressed SDK GLB](../saved-city.md#read-and-export)
directly. Decode it first with `gltf-transform` or `gltfpack`, or use the
render buffers. Convert 3D Tiles first.

**Interior daylight**

In the SDK process, save [sensor positions and RGB colours](../results.md#rooms-and-points)
with `np.savez("df.npz", pos=pos, rgb=rgb)`. Keep the daylight factor
in percent for labels. Room code `65535` means no room. For a horizontal
grid at 0.5 m spacing, build one quad per sensor in Blender.

```python
import bpy
import numpy as np

data = np.load("df.npz")
offsets = np.array([[-1,-1,0], [1,-1,0], [1,1,0], [-1,1,0]]) * 0.25
vertices = (data["pos"][:, None, :] + offsets).reshape(-1, 3)
faces = np.arange(len(vertices)).reshape(-1, 4)
mesh = bpy.data.meshes.new("Daylight")
mesh.from_pydata(vertices.tolist(), [], faces.tolist())
mesh.update()
obj = bpy.data.objects.new(mesh.name, mesh)
bpy.context.scene.collection.objects.link(obj)
layer = mesh.color_attributes.new("df", "FLOAT_COLOR", "CORNER")
rgba = np.column_stack((data["rgb"] / 255, np.ones(len(faces))))
layer.data.foreach_set("color_srgb", np.repeat(rgba, 4, axis=0).astype("float32").ravel())
```

Connect the `df` Color Attribute node to Emission, then to Material
Output. Hide the ceiling and show the walls as lines.

**Annual energy**

Read the [zone arrays and EUI](../results.md#rooms-and-points). The
result has no room meshes. For one zone per storey, use the input mesh
for each `zone_building_id`. Place a band at
`base_z + zone_storey * zoning.storey_height`. Split walls that cross
storeys. For each triangle within a band, look up the zone colour by
building ID and storey. Give roof faces the top storey colour. For a
triangle mesh, repeat each face RGBA three times in loop order instead
of four. Use a separate attribute for energy and show annual kWh/m².

```python
# Use the zones from the annual example. Each face has a building ID and storey.
by_storey = {(bid, s): colour for _, bid, s, _, colour in zones if s >= 0}
face_rgb = np.array([by_storey.get(key, (128, 128, 128)) for key in face_keys])
rgba = np.column_stack((face_rgb / 255, np.ones(len(face_rgb))))
layer = mesh.color_attributes.new("eui", "FLOAT_COLOR", "CORNER")
layer.data.foreach_set("color_srgb", np.repeat(rgba, 3, axis=0).astype("float32").ravel())
```

**Ground grid**

Read `result.physical_grid()` and [the grid bounds](../results.md#ground-grids).
Apply the legend to valid cells and make missing cells transparent.
Write the rows from north to south for a PNG. This method was tested
in Blender 4.5. Convert the bounds to metres in the SDK process.

```python
from infrared_sdk import lon_lat_to_local, polygon_origin

origin = polygon_origin(polygon)
west, south, east, north = result.bounds
x0, y0 = lon_lat_to_local(origin, west, south)
x1, y1 = lon_lat_to_local(origin, east, north)
```

Add the same model offset as for the buildings. Put one plane between
these corners. Give its south-west, south-east, north-east and north-west
corners UVs (0,0), (1,0), (1,1) and (0,1). Use straight alpha and
`Closest` on the Image Texture node. Connect Color to Emission and Alpha
to the Mix Shader factor. Connect Transparent BSDF to the first shader
input and Emission to the second. Connect the mix to Material Output.

## Check results

Check orientation with back-face culling. Check that the ground image
matches the building footprints. Compare a cell colour with the raw value
and the legend. Use the same scale for all views of one analysis.

## Troubleshooting

| Trap | Symptom | Do this |
|---|---|---|
| Invalid cells hold `0` | Gaps have the lowest colour | Test `valid`. Use neutral grey for gaps. |
| Filmic / AgX view transform | The colour scale shifts | `view_transform = "Standard"` |
| Results are in the polygon-SW frame | Results sit off your model | Add `frame_offset` to every vertex |
| Analysed buildings also in the context | Z-fighting | Remove them from the context mesh |
| A tall tower fills the close view | The camera distance uses the horizontal extent | Increase the offset from `hero` for this view. |
| Camera `clip_end` is 100 m | Half the city is missing | `clip_end = 20000` |
| Script error, exit code 0 | A failed build looks green | `--python-exit-code 1` |
| Non-planar faces | Saw-tooth stripes | Real data: one frame per triangle |
| Auto-scaled colours | Renders cannot be compared | One fixed domain per analysis ([rendering](../results.md#legends-and-colour-scales)) |

For open meshes, the SDK keeps the original vertex order. A tool that
uses signed volume to reverse open shells can turn parts inside out.
A whole building can then read 0. Check with back-face culling on.
Close the holes before you use such a tool.
