# Recipe: Infrared in Rhino and Grasshopper (one command line)

Run an Infrared analysis on Rhino objects with one call: `ir_rhino.entry.run("svf")`. It reads the selected objects, previews or runs the analysis with the SDK, and adds the result to the document as a coloured mesh on the layer `Infrared`. No plugin. In Grasshopper (Rhino 7, 8 and 9) one script component takes the same command line: see [Grasshopper component](#grasshopper-component).

Use it from the Rhino ScriptEditor (Python 3), from the Rhino 9 AI panel, or from Claude Code connected to Rhino with `MCPConnect` (the Rhino MCP tool `run_python`). Do not write your own SDK code in Rhino for these analyses: the library already handles units, the site frame, true north, ground sheets, foundations, terrain rules, the platform colours and the warnings. It is the Rhino twin of the Revit app ([`revit-dynamo.md`](revit-dynamo.md)) and takes the same command line.

Status (December 2026): first version, SDK 1.3.0. The call below is for Rhino 9 (CPython 3.13); the component is for Rhino 7, 8 and 9 on Windows. The library refuses another SDK version. It runs from a clone of this repo: [`cookbook/apps/rhino-grasshopper`](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook/apps/rhino-grasshopper) and the shared core `ir_dynamo` in `cookbook/apps/revit-dynamo`.

## 1. Install (development)

1. Rhino 9: open `ScriptEditor` once and run any Python 3 script. That installs Rhino's Python (`~/.rhinocode/py313-rh9`).
2. Install the SDK into the libs folder with Rhino's own Python:

   ```text
   "%USERPROFILE%\.rhinocode\py313-rh9\python.exe" -m pip install --target "%APPDATA%\Infrared\rhino-grasshopper\py313" "infrared-sdk[geodata]==1.3.0"
   ```

3. The API key: `~/.infrared/api_key.txt` (shared with the Revit app) or the `INFRARED_API_KEY` environment variable. Never put the key in code, in the log or in the chat.

## 2. The call

Run this with `run_python` (or in the ScriptEditor). Change only `REPO` (the clone of infrared-skills) and `COMMAND`:

```python
import contextlib, os, sys
REPO = r"C:\path\to\infrared-skills"
COMMAND = "svf"
LIBS = os.path.join(os.environ["APPDATA"], "Infrared", "rhino-grasshopper", "py313")
APPS = os.path.join(REPO, "cookbook", "apps")
for p in (os.path.join(APPS, "revit-dynamo"), os.path.join(APPS, "rhino-grasshopper"), LIBS):
    if p not in sys.path:
        sys.path.insert(0, p)
for m in [m for m in sys.modules if m.split(".")[0] in ("ir_rhino", "ir_dynamo", "ir_revit")]:
    del sys.modules[m]  # load the current code on each call
from ir_rhino import entry
with contextlib.redirect_stderr(sys.stdout):  # see the note below
    print("\n".join(entry.run(COMMAND)))
```

- Keep the `redirect_stderr` line. The Rhino MCP `run_python` returns no printed output when the script also writes to stderr (a Python warning is enough), and then the agent does not see the cost.

- It sends the **selected** objects (solids, polysurfaces, extrusions, SubDs, meshes) as SDK `buildings`. Nothing else of the model is sent; the surroundings come from `context`. Select first, with the Rhino tools of the MCP server or by asking the user.
- The word `model` sends every object of the model.
- Every call writes its lines to `~/.infrared/rhino-runs.log`, with live progress lines.

### Grasshopper component

Open the ready file for your Rhino in [`grasshopper/`](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook/apps/rhino-grasshopper/grasshopper): `infrared-rhino7.gh`, `infrared-rhino8.gh` or `infrared-rhino9.gh`. It has the component, a `run` button, a panel with example commands, and notes. The libs zip for each Rhino comes from `build_libs.py`.

| Input | What |
|---|---|
| `geometry` | Solids or meshes: the SDK `buildings`. Leave it empty with the word `radius`. |
| `command` | The command line of section 3, without `run`. |
| `run` | A Button. One press starts one paid run. Without a press it is a free preview, or the kept result. |
| `terrain` | Surfaces or meshes. Trees and public buildings stand on it. `wind` and `pwc` do not use it. |
| `trees` | Points (6 m high, 4 m crown), circles (crown = the diameter) or solids (their size). |
| `tree_height`, `tree_crown` | Metres. One value for all trees, or one for each tree. They win over the geometry. |
| `tree_type` | `broadleaf`, `conifer`, `columnar`, `palm`, or a species (`Quercus robur`). The SDK takes the shape from the genus; an unknown genus is broadleaf. |
| `gnd_asphalt`, `gnd_concrete`, `gnd_soil`, `gnd_vegetation`, `gnd_water` | Closed curves, surfaces or meshes of that material, several in one input. Holes are filled. Only `utci` and `tcs` read them. |
| `epw` | The path of your own weather file, for `solar`, `pwc`, `utci` and `tcs`. Without it: the nearest public station. |

A component of an earlier version keeps working: `ground` + `material`, the `preview` toggle (False = run), and the word `run` in the command.

### Paid results are kept

Each paid run writes two files to `~/.infrared/results`: the result, and a CSV (x, y, z in model units, and the value). The log gives the paths and the server job ids. The same geometry, inputs, command and SDK version show the kept result again for free, also after a restart. A new `legend` or `gradient` is free too. To run the same inputs again, delete the file. `show-last` draws the last result.

### Export for the platform

The command `export` writes the files that the platform upload takes ([`../platform-byo-upload.md`](../platform-byo-upload.md)). It is free: no API call and no key.

| File | What |
|---|---|
| `<name>-buildings.obj` | The buildings in metres, one object `building_model`, and the terrain as `ground_<id>`: the same file as `export-obj` in Revit. It has no place on the map: the log gives the longitude and latitude to drag it to. |
| `<name>-buildings.geojson` | With `export geojson`, in place of the OBJ: the footprints with `height_m`. The platform places them, and each building becomes one prism. No terrain. |
| `<name>-trees.geojson` | The trees with `height` and `crownDiameter`. A tree type gives `archetype` (`conifer` is `conical`). |
| `<name>-ground.geojson` | The `gnd_*` areas with `material`. |
| `<name>-weather.epw` | A copy of the `epw` input. |

The files go to a new folder, `Documents\Infrared\<name>-<date>-<time>`; `<name>` is the name of the `.gh` or `.3dm` file. The public buildings, trees and ground are not written: the platform reads them itself. In Grasshopper the component first lists the files and the warnings (the platform keeps 500 trees and 500 ground polygons); one press of `run` writes them. The Rhino call writes them at once, from the buildings only.

## 3. Commands

The same command line as the Revit app. Words in any order:

- Analysis: `svf`, `solar`, `sun-hours`, `daylight`, `wind 5 270` (m/s, the direction it comes from), `pwc` (+ criterion), `tcs` (+ subtype), `utci`.
- Target: `ground`, `facades` or `both`. Values: `months 6-8`, `hours 8-18`, `gradient`, `legend exact` (or `trimmed`, `platform`, or your own range: `legend 0-20`), `grid 1` (metres for each facade cell, default 2).
- `radius 300`: without own buildings, the public buildings in a square of 300 m on each side of the location.
- The area is always the default: the selection and 30 m (ground) or 5 m (facades); with `context`, about 500 m wide for the same cost. `margin` is not in the Rhino version: it gives a warning and the default area.
- `context`: add the public buildings around the site. `export` (`export geojson`): files for the platform. `help`: every word.
- Location: the EarthAnchorPoint of the model (`EarthAnchorPoint` command). Without it, add `lat 48.2085 lon 16.3721` (the position of the model origin).
- **Without the word `run` it is a free preview.** It prints the cost and the warnings.

## 4. Rules for the agent

1. **Preview first.** Tell the user the cost (`Preview only: … about N tokens`) and the warnings. Add `run` only after the user agrees: it costs tokens.
2. **Check the area line** (`Area: 75 x 75 m`). An area of only `60 x 60 m` with the margin of 30 m means the selection is close to 0 m wide: the model is likely in millimetres and the object was drawn as if in metres. Ask the user.
3. **Read the warnings and say them.** They come first in the output: the location, flat ground sheets left out, a ground covered by buildings, far weather stations.
4. After a run, the mesh is on the layer `Infrared`, and earlier results of the same target are hidden. Explain the values from the lines `Result values on …` and the legend bins. Interpretation: [`../interpretation/`](../interpretation/).
5. The values are in the CSV that the log names. Read that file; do not run again to get the numbers.
6. Not in this version: `clear`, `select`, `set-key`. The Rhino call (not the component) also has no input for trees, terrain, ground materials or an EPW file. Do not offer them.

## 5. Where it runs

| Way | Skills load? | Notes |
|---|---|---|
| Rhino ScriptEditor | not needed | the snippet above |
| Rhino 9 AI panel | **no**: the panel starts Claude Code with `--disable-slash-commands` | paste a short text with the snippet and these rules into the panel's Prompt setting |
| Claude Code + `MCPConnect` | **yes**: this recipe is read | run `MCPConnect` in Rhino, paste its text into Claude Code; then use `run_python` |
