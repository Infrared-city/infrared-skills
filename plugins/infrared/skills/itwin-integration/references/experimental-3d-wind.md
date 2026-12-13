# Experimental: 3D wind service

> **Experimental.** This service is not part of the Infrared SDK. Access is on request from Infrared. The API and the outputs may change. Follow the service documentation you receive first. This page holds the rules we found when we drew its results in a BIM viewer.

Levels: **MUST** (with an ID from `SKILL.md`) breaks correctness. **SHOULD** is the pattern we found best. **MAY** is our choice.

## 1. What it computes

- A volume simulation of wind around the buildings of one window on a regular grid. It is slower and gives more than the SDK ground wind analysis.
- Outputs: wind speed and direction on the ground grid at pedestrian height; horizontal slices at heights such as 1.75, 5, 15, 25, 35 and 45 m; streamlines (lines with a height); a facade pressure coefficient (Cp) per surface in a second model; a volume file for custom slices.
- A run takes one wind speed and one direction. For other speeds, scale a field (the speed is a linear scalar on a wind-factor field: a maintainer note, test it). For other directions, run each direction as its own case.
- Use the SDK wind analysis when a ground map is enough. It is faster and priced by the SDK.

## 2. Flow of a call

1. Send the request with the model name, the window, the wind and the buildings. You get a `call_id`.
2. Poll the job until it is done. Do not retry on your own after a failure: show the error.
3. Read the result manifest. It lists each file with its kind, variable, unit, height and time. **SHOULD** let the display follow the manifest: a new height needs no code.
4. Download the files you keep. The service keeps them for a few days only.
5. The token stays in the backend (**M6**). Send an explicit `User-Agent` on every request to the service and its result host.

## 3. The request

- **MUST M9** The window origin is the CENTRE of the window. Building metres are measured from the same centre. Never use the SDK south-west frame here. A wrong origin put every result half a window away.
- **MUST M13** Every building is ONE closed manifold mesh: every edge in exactly two triangles. An open mesh is refused. Roofs are part of the building solid.
- **MUST M13** Do not put two overlapping shells in ONE entry: the service refuses them. The same shells as two entries give their union.
- **MUST M13** A thin sheet (a roof plate, a deck, a screen) is not solid for the model. Do not send per-triangle slabs: they vanish. Sample the sheet into cells of the model's cell size, make it a few cells thick, and turn each face-connected group of cells into ONE closed mesh. "Worked" means cell counts and a picture. It is not a validation.
- **MUST M13** For a facade pressure run send the building solids unchanged. Cell solids and added installations gave a false pressure peak from their edge faces.
- The model has no trees. Do not send them. Say so on the card. Nothing goes below z = 0.
- **MAY** Window size: use the limits of the service catalogue. The facade pressure model has a smaller limit: ask.
- The output slices above the pedestrian height are on a coarser grid than the model cells. A thin object can show in a high slice and a thinner one may not. Say it when you read a thin feature from a high slice.
- **SHOULD** Run each case only after a per-case approval (section 7).

## 4. Converting results

- Ground field: cut it into coloured tiles with the legend of the manifest and draw it as a ground result (`result-converter.md`, `visualisation.md` section 1). Check the corners and the flip first (**M17**).
- Use one textured plane for the selected height. Read the heights and reference level from the manifest. Show both on the layer.
- If the result includes streamlines, draw polylines in world space, coloured per vertex with the wind ramp. Build the static lines once. The result has no vertical component, so lines stay level at their height. Say so.
- **SHOULD** Stop streamlines at walls. The slices above the pedestrian height have coarse cells, so a thin roof or wall is empty only where a cell centre falls in it, and a line steps through the gaps and is drawn through the facade. Trace against the request solids: cut every solid at the line height, draw the segments into a 1 m grid with the inside filled (one solid at a time, so overlapping solids do not cancel), and stop a line at such a cell.
- The volume file cannot be drawn directly in a BIM viewer. Read it in the backend for a sample at x, y, z or for a custom slice.
- Arrows: use a coarse grid on the active slice. Take the direction from the nearest streamline vertex at that height.
- Facade Cp: dots or small quads on the facade, coloured with the legend, are fine. Read the reference speed and height that Cp used.

## 5. Where to look

- Use pedestrian height for paths. For a bridge, check the slice height against the deck elevation and the reference level. A ground slice cannot give a deck reading.
- **MUST M19** A speed read back from the colours of a slice (through the ramp) is for a picture, not for a number. Numbers come from the value files.

## 6. Card honesty

- **MUST M19** State the reference. Lead with the peak speed in m/s. Name the reference speed AND its height. A factor alone misleads: a factor against the inflow speed at the slice height is not a factor against the storm speed. Say which one you used.
- Show the absolute peak first.
- **MUST M19** Do not headline an outlier. A single face or cell can give a peak (a pressure coefficient far above the rest). Check how many faces carry it. Use a high percentile (area-weighted), drop slab faces and compare the headline with a second method. A pressure coefficient far above 1 on a mean field is a red flag.
- Say what the run did not model: no trees, a fixed wind speed and direction, a steady field.

## 7. Approval and cost

- **MUST M5** A run needs a per-case approval. Until the user confirms, a command returns `needs_approval` and nothing starts. An AI agent never holds an approval. Never start a run in a loop.
- Show what runs (speed, direction, window) before the user presses Run.
- The service has a daily start limit. Count your starts and show the limit.
- Real calls run only when the feature is on (a switch in your backend). Run states: queued, running, done, failed.

## 8. Checks

- The service accepts the request. Cell counts and a picture of the solids over the model.
- Look at the slice and the streamlines over the model from above and from the side before you claim a result (**M20**).
- Check that a known sheltered place is slower and a known gap between two buildings is faster.

## 9. Traps we met (trap, why, do this)

| Trap | Why | Do this |
|---|---|---|
| The request is refused: "open or degenerate mesh". | The service needs a closed manifold shell per building entry. A model mesh from a BIM has open parts. | Weld, split into connected parts, keep the closed parts, treat an open low part as ground, and close other open parts as prisms over their plan outline. Check every edge sits in two triangles. |
| A roof or deck vanishes from the result. | A thin sheet is not solid for a grid model. Many overlapping per-triangle slabs cancel each other. | Make each sheet watertight cell solids of the model cell size, a few cells thick, one closed mesh per face-connected group. Count solid cells before and after, and look at a picture. |
| Two boxes in one entry are refused. | Overlapping shells in one entry are invalid. | Send overlapping parts as separate entries: the result is their union. |
| A thin object shows at one height and not at another. | The output slices above the pedestrian height are on a coarser grid than the cells. | Do not read a thin feature from a high slice. Say so on the card. |
| Slices exist only at a few heights. | The volume output has tiers. A low tier gives few slices. | Ask for the full volume tier when you need slices every 5 m. Take the heights from the manifest. |
| Results sit half a window away. | The service window origin is the centre. The SDK frame is the south-west corner. | One conversion in one place. Look at the result over a known building (**M9**). |
| Facade pressure headline is an outlier. | Cell solids and added installations made edge faces. Single roof-rim cells gave the peak. | Send the building solids unchanged for facade pressure. Headline an area-weighted high percentile of Cp, not the maximum. Drop slab faces. |
| The card shows a factor and users read it as a speed. | The factor was against the inflow speed at the slice height, not against the storm reference wind. | Lead with the peak in m/s. Name both references and both heights (the inflow speed at the slice height, and the storm reference wind at its own height). Show the absolute peak first. |
| Pedestrian speeds look extreme. | The inflow had little or no ground layer (a uniform or open-terrain profile), so the wind at pedestrian height is too strong. | Check the inflow profile and the roughness you send. Use a city profile that agrees with the 2D wind model. Compare the upwind speed at pedestrian height with a log-profile estimate. |
| A streamline runs through a facade. | The coarse slice cannot show a thin wall, so the line steps through the gaps. | Trace against the request solids and stop the line at a solid cell (section 4). |
| The first request after a code change gets HTTP 403 "error code: 1010". | The edge protection blocks the default Node user agent, sometimes after the job is paid. | Send an explicit `User-Agent` on every call, including the result downloads. |
| A restart of the host loses a running job and its money. | The job id lived only in memory. | Save the job id when you submit. After a restart, resume polling by that id. A case with no saved id is marked lost, with a plain message. Stop the poller when the backend is disposed. |
| "Not kept" shows for a result that exists. | An early read (files not yet written) cached its null. | Never cache a miss. Read again next time. |
| A facade-pressure job times out. | It can run much longer than a wind job. | Use a long poll limit for that model. Show the elapsed time. |
| A run starts by accident, or in a loop. | A paid job from a loop or an AI call. | Per-case approval (section 7). One job at a time. A daily start limit in your backend. |
| The result is called validated because the job ran. | "It ran" is not a check. | Report cell counts and pictures. Compare a sheltered place and a gap with what you expect. |

Download the files you keep right after the job: the service keeps them only a few days.

## 10. Inflow rules

- Send the MEAN wind speed with the height it belongs to. Never send a gust as the mean. State the gust separately on the card.
- The service inflow profile may be open country. Check the pedestrian-height inflow against a log-profile estimate before you trust the speeds.
