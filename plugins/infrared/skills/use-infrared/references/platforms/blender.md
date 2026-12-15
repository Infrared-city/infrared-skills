# Blender

**Contents**

- [Setup](#setup) · [Read the model](#read-the-model) · [Coordinates](#coordinates)
- [Run](#run) · [Draw results](#draw-results) · [Check results](#check-results)
- [Troubleshooting](#troubleshooting)

## Setup

Scripts in [`cookbook/scripts/blender/`](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook/scripts/blender/): `export_buffers.py` (SDK side), `blender_facade_results.py`
(Blender LTS, headless), `legend_overlay.py` (Pillow).

## Read the model

Load the context OBJ and tree JSON. Keep the analysed buildings out of the
context mesh. Export one NPZ file per analysis for the same surfaces.
The script checks every layout and stops on a mismatch.

## Coordinates

| Array | Shape | Use |
|---|---|---|
| `frames` | `(S, 9)` | `corner`, `u_step`, `v_step`, relative to `anchor` |
| `dims` | `(S, 3)` | `nu`, `nv`, start of the frame's cells in `values` |
| `outline` | `(T, 3, 2)` | `(s, t)` in cell units, `0..nu` and `0..nv` |
| `outline_offsets` | `(S + 1,)` | frame `f` owns triangles `offsets[f]:offsets[f+1]` |
| `values`, `valid` | `(C,)` | cell `k = start + j * nu + i` |

Vertex: `anchor + corner + s * u_step + t * v_step`. UV in the atlas block at `(px, py)`:
`((px + s) / W, (py + t) / H)`. Pad each block by 1 texel and copy the border cells into it.
Build meshes with `foreach_set`, not `from_pydata`.

Use the polygon south-west offset in model metres. Add it to the result vertices.

## Run

```python
from export_buffers import save_buffers

# Use the completed sky view and solar results for the same surfaces.
sw = (sw_x, sw_y)  # the polygon's south-west corner in YOUR model frame, metres
save_buffers(svf, "svf.npz", buildings, frame_offset=sw)
save_buffers(solar, "solar.npz", buildings, frame_offset=sw)
```

```bash
Blender -b --factory-startup --python-exit-code 1 --python blender_facade_results.py -- \
  --analysis "svf.npz|Sky view factor (%)|0|100" \
  --analysis "solar.npz|Solar radiation (kWh/m2)|0|140" \
  --context model.obj --trees trees.json --out renders/
python legend_overlay.py renders/
```

The [reported benchmark](https://github.com/Infrared-city/infrared-skills/pull/138)
used 1,843 buildings and 3.2 million cells. Four analyses with two views each took 24 s.

## Draw results

Save the render buffers. In Blender, pack the frames into one texture atlas
with one texel per cell. Use `Closest` sampling. Build one mesh from the outline triangles.
Reuse the mesh and atlas layout for matching grids. Add an atlas image and material
for each analysis. The script checks each layout and stops on a mismatch.

For an existing mesh, fill `color_attributes` (`FLOAT_COLOR`, `CORNER`)
with one `foreach_set` call from NumPy. Alternatively, keep a `FLOAT` face
attribute per run and apply a colour ramp in the shader. Select the named
attribute for that run. These alternatives are not yet tested in a real run.
Blender imports glTF directly. Convert 3D Tiles first.

## Check results

Check orientation with back-face culling. Compare a cell centre with the raw value and check the same scale on every view.

## Troubleshooting

| Trap | Symptom | Do this |
|---|---|---|
| Invalid cells hold `0`, not NaN | Gaps paint as the lowest colour | Test `valid`; paint gaps neutral grey |
| Filmic / AgX view transform | The colour scale shifts | `view_transform = "Standard"` |
| Results are in the polygon-SW frame | Results sit off your model | Add `frame_offset` to every vertex |
| Analysed buildings also in the context | Z-fighting | Remove them from the context mesh |
| Camera `clip_end` is 100 m | Half the city is missing | `clip_end = 20000` |
| Script error, exit code 0 | A failed build looks green | `--python-exit-code 1` |
| Non-planar faces | Saw-tooth stripes | Real data: one frame per triangle |
| Auto-scaled colours | Renders cannot be compared | One fixed domain per analysis ([rendering](../results.md#legends-and-colour-scales)) |

Open city meshes (no floor, holes) keep their authored winding in the SDK. A tool that flips
open shells by signed volume turns parts inside out: whole buildings then read 0. Check with
back-face culling on; close the holes first if a tool in your pipeline flips them.
