# Blender

**Contents**

- [Setup](#setup) · [Read the model](#read-the-model) · [Coordinates](#coordinates)
- [Run](#run) · [Draw results](#draw-results) · [Check results](#check-results)
- [Troubleshooting](#troubleshooting)

## Setup

Use the [Blender scripts](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook/scripts/blender/).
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

Render the facades and roofs from the saved buffers.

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
Blender imports glTF directly. Convert 3D Tiles first.

**Ground grid**

Read `result.physical_grid()` and [the grid bounds](../results.md#ground-grids).
Apply the legend to valid cells and make missing cells transparent.
Write the rows from north to south for a PNG. Convert the bounds to
model metres and map the image onto one plane. Set UV (0, 0) at the
south-west corner. Set the Image Texture node to `Closest`.
This ground method is not yet tested in a real run.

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
| The two cameras use fixed distances for a city | The site fills only a small part of the image | Reduce the camera offsets from `hero` and `centre` in the script. |
| Camera `clip_end` is 100 m | Half the city is missing | `clip_end = 20000` |
| Script error, exit code 0 | A failed build looks green | `--python-exit-code 1` |
| Non-planar faces | Saw-tooth stripes | Real data: one frame per triangle |
| Auto-scaled colours | Renders cannot be compared | One fixed domain per analysis ([rendering](../results.md#legends-and-colour-scales)) |

For open meshes, the SDK keeps the original vertex order. A tool that
uses signed volume to reverse open shells can turn parts inside out.
A whole building can then read 0. Check with back-face culling on.
Close the holes before you use such a tool.
