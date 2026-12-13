# Result visualisation in the viewport

Levels: **MUST** (with an ID), **SHOULD**, **MAY**. Converter details: [result-converter](result-converter.md). Most of this page is **SHOULD** or **MAY**: the look is yours.
Keep the product quiet and readable. Take data colours from the legend of the analysis, not from the brand colour.

## 1. Ground results: drape, not a map overlay

- **SHOULD:** draw a ground result as a textured mesh on the site terrain, unlit, so the model hides it correctly. Trade-off: you build the mesh yourself. A map overlay layer draws over the whole model and cannot be hidden by it.
- **MUST M17:** put the picture where the model has ground and the right way up. The corner order is SW, SE, NE, NW in lon/lat. Map lon/lat to model coordinates with the model's own conversion (for iTwin: `cartographicToSpatial`), and use the same call for ground and lines so they line up.
  Raw SDK grid row zero is south. Reverse the rows once for a north-up image. Do not flip a prepared image again. Check a known building before you read a value.
- **SHOULD:** show a result only inside the model footprint.

## 2. Facade, roof and wall results  (**SHOULD**; decoding rules **MUST M15**)

- Native tiles, converted to plain GLB files with a coloured value page ([result-converter](result-converter.md)).
- One legend for the ground picture and the facade tiles of one analysis and window: both layers carry the same legend.
- Hide the model elements under the tiles, but keep trees.
- Attach each layer once. Use the [saved element map](widget-queries.md) for selections. Check a roof edge in an oblique view. Release old graphics and textures when you replace the layer or close the view.

## 3. Colour scales: own range or shared range  (**SHOULD**; step sizes **MAY**)

- Default: each layer uses ITS OWN legend range (`facts.legend`: `ramp` with stops and `min` and `max`, or `classes`). A legend mode is `fixed` (a set range, for example 0 to 100 %) or `data` (the range of this result).
  With a `data` range the same colour means different values in two runs.
- Use a SHARED range when the user compares or scrubs:
  - A sequence (hourly steps of one day): ONE scale per analysis over ALL hours. Take the minimum and maximum of the hours' legends and round them out (step 1, or 0.1 when the span is 5 or less). Without it, colours jump from hour to hour.
  - Use one range for both options. Give the difference its own diverging ramp centred on zero.
  - For a single case, show its range at the ends of the card legend.
- Show the unit and the window next to every legend. A ramp without numbers is decoration.
- Use the ramps from the SDK (UTCI, wind, sun). They are chosen for the metric. Do not replace them with a palette of your own.

## 4. Class legends, chips and cards  (**SHOULD**; the look is **MAY**)

- Take UTCI classes from the layer legend (`classes` with limits and labels: no stress, moderate, strong, very strong, extreme). Do not keep a table of your own. The standard limits are 26, 32, 38 and 46 degrees C.
  A class chip shows the class of the NUMBER on the card, in the legend colour of that number.
- A card has: an icon, a title, a state chip (done, running, failed, outdated), one big number with its unit, one class chip, one sentence, a mini legend and a provenance line (time, run ID, usage). One card size. Click means "this result on the map".
- Chips in the 3D scene: one small chip per zone at its label point. Text = name and the zone statistic of the ACTIVE result. The dot has the legend colour of the value. Hover shows a short form; click pins the detail card.
  **MUST M18:** no value means no chip (never a dash, never an invented number). Chips must not overlap: merge crowded ones into a cluster chip, and move a chip that hits a point of interest along a longer leader.
- An alert rule can colour a chip amber or red. Evaluate it on the statistic the card shows.

## 5. Flood water (beta)  (the look is **MAY**; **MUST M19** for numbers)

- Draw calm, semi-transparent blue. Colour and opacity grow with depth. Example stops: 0.05, 0.15, 0.3, 0.5 and 1.0 m from light blue to dark blue.
- Dry cells (under 5 cm) are fully transparent with a soft 5 to 10 cm fade. No hard stair steps: upsample the depth bilinearly over the wet neighbours (2 or 3 times) before you colour it.
- Building cells stay empty with a crisp edge.
- Do this in a worker after the raster is made. Keep the values file and the legend on the original grid, so the numbers stay true.
- Show time steps on a time dock and the maximum as its own layer.
- **MUST M19:** do not print a depth as a result until the terrain is validated. Say "where water collects", not "how deep".

## 6. 3D wind (beta) slices, lines and arrows  (**SHOULD**; the look is **MAY**)

- Height slices: use the height and reference level in the manifest. Label both on the slice. One active height per layer.
- Show streamlines only if the result supplies them. Use polylines in world space, coloured vertex by vertex with the wind ramp, with optional flow dashes. Build the static lines once. Use only public iTwin.js APIs (a `Decorator` and a `GraphicBuilder`).
- Lines must STOP AT WALLS. Slices above the lowest have coarse cells, so a thin wall or roof is no-data only where a cell centre falls in it, and a line can step through the gaps and be drawn through a facade.
  Fix: trace against the solids you sent to the service. Cut each solid at the line's height, draw the cut segments into a fine grid (1 m) with the inside filled, one solid at a time (so two overlapping solids do not cancel), and stop a line where it meets such a cell.
  This pattern is used in our app; we checked it offline on one result. Verify it in your viewer before you rely on it (**MAY**, not verified in a viewer).
- If the result has no vertical component, lines stay level at their height. Say so.
- Arrows: a coarse grid (for example every 64 m) on the active slice. The direction is the tangent of the nearest streamline vertex at that height.
- **MUST M19:** reading a speed back from a colour page through the ramp is fine for a picture, NOT for a number. Numbers come from the values.
- **MUST M19:** state the reference of a factor. "x1.6 of the free stream" reads as 1.6 times the storm speed when the free stream at that height is lower. Show the absolute peak first.

## 7. Screen performance  (**SHOULD**)

- Prepare sequences once: keep sequence ground graphics uploaded to the viewer once, attach facade tiles of a sequence hidden (transparency override), and show or hide per step.
- Measure an orbit and compare. Textured facades: 58 ms (95th percentile) against 92 ms for 1 m cells as geometry, in one test.
- Keep any photoreal 3D city layer off in tests: it can cost money and time.

## Extra rules from field checks

- **MUST M24** Report HTML never reaches the renderer raw. Use an allow-list sanitiser first.
- Use the `MarkerSet` default cluster radius. A custom radius stopped all clustering in Studio. Check clustering in the live app after any change.
- Keep viewport solar shadows off by default: the result layer already carries the shade. In one Studio check shadows cost 71 ms per frame (p50) against 6 ms with them off.
- A saved-view restore in Studio overrides your camera and map state. Re-apply the site camera and base map after a restore, drop stale map overlays it restores, and keep facade tiles hidden until the user asks.
- Take time steps of an experimental flood run from the result manifest. Do not hard-code them.
- Cards read the newest finished run per (settings set, analysis), and only runs made with the current settings. (**SHOULD**)

## Share results outside the host  (**MAY**; the secret rules are **MUST M6**)

- A report page is a second viewer for the same saved city: people without your host open a link and see the city in 3D, pick an analysis and a variant. The SDK can host the report. A new variant shows without a new publish. How to make one: [sharing and report pages](../../use-infrared/references/sharing-and-report-pages.md) (preview).
- Put the provenance in the page title or description: the iTwin, the iModel and the changeset the run used. A reader then knows which model state the page shows.
- Share tokens and report passwords are secrets (**M6**). Never put them in code, logs, screenshots or the package. A share token is shown once, when the link is made: store it only where the user asked, and rotate or revoke a link that leaked.
- Do not claim the page is live before you read its review state: a held version leaves the old one online.
- Make the page private in the same call that creates it (`access` and `password` together). The free plan makes private report pages only.
- The page validates the whole saved city: a leftover layer with no tile index blanks it. Publish from a clean project.

## Newer rules from field use

- **MUST M18:** a click or pick reads the value of the surface it hit (facade, roof, deck). Fall back to the ground value only when the pick hit the ground. No data is "no value", never 0.
- **MUST M18:** a design option's result shows its design geometry in the viewport (canopies, trees, added volumes). Without it, shade appears from nowhere.
- **SHOULD:** compare follows the panel's analysis and option. Do not add a second selector for the same choice.
