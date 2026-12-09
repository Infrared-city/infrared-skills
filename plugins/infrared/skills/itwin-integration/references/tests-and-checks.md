# Tests and checks before you say "done"

Levels: **MUST** (with an ID), **SHOULD**, **MAY**.
Rule 0 (**MUST M20**): LOOK at the data before you compute any metric. A misaligned, flipped, shifted or mis-scaled input gives a confident, precise, meaningless number. Make the picture first. Then the number. Attach the picture to the report.

## 1. Inputs overlay: the translator proof  (**MUST M20**)

Goal: show that the SDK inputs sit on the model: same place, same orientation, same units.
1. Run the translator in a test harness on a COPY of a model file, outside the host. It writes the inputs, a manifest and a top-down dump of the original geometry.
2. Draw the overlay: inputs over the original. Draw ground, terrain and zones over it too.
3. LOOK at it. Buildings sit on buildings. The site box is where you expect. Trees stand on the ground. Ground polygons cover roads and lawns, not buildings. Zones are on their places. Nothing is mirrored or turned by 90 degrees. Height is plausible (plaza at z 0).
4. If an alignment proxy is off (building overlap under about 0.9, or a visible shift), STOP. Fix the frame. Run nothing paid.
5. Read the manifest: counts (elements, mapped, unmapped, kept, dropped by rule, buildings, installations, trees), the elements and triangles per rule, the unmapped categories (look at the top ten), the budget, the timings. A long unmapped list is a missing rule.

## 2. Tile lattice overlay: the result proof  (**MUST M10**, **M16**, **M20**)

1. Draw the SDK tile lattice (512 m squares from the city's south-west corner) over a result picture (ground drape or top view).
2. Look at a low-sun hour (evening) of a solar or UTCI run. A seam shows as a straight shadow edge at a tile border. Compare before and after any change of inputs.
3. Check a known place: a building shadow must lie on the side away from the sun at that hour.
4. For 3D tiles, look from the side and from above. Tiles must not float or sink, and facade colours must not smear.

## 3. Numbers check  (**MUST M19**; the table format is **MAY**)

For EVERY number a card shows, fill one row.

| Column | Meaning |
|---|---|
| Card and value | Label, statistic (mean, p90, max), unit, window |
| Source | The layer id or run id |
| Recomputed | The same number from the EXACT float grid by a second method |
| Plausible | A physics and weather check |
| Meaningful | Does it help a decision |
| Fix | What to change |

How:
1. **Recompute independently.** Export the exact float GeoTIFF of the layer (ground only; no web-tile quantisation) and compute the zone statistics yourself (for example in Python) over the exported zone rings.
   Match within one tenth of the shown digits, or 2 %. Web-tile steps cause differences of about one step. Zone rings can differ by a few metres.
2. **Plausible.** Check against the weather file and physics: air temperature, sun, wind. An hour count cannot exceed the window. A UTCI of 40 under full cloud needs a radiation check of the input.
3. **Meaningful.** The number must tell places apart. Reject:
   - identical values in every zone (a flat 100 %; the same value at dawn everywhere);
   - a "hottest zone" inside a tie (all zones within 0.5 K);
   - a p90 that saturates on a sum or a share (use the mean);
   - a ratio with a misleading reference (state it);
   - two shares of different places that read as one share (21 % in sun, 90 % in shade).
4. Rank findings, worst first. Fix or list each one. Put the table in the report.
Check physical sanity of every headline: a pressure coefficient above 1 on a mean field, a flood depth of metres on a flat plaza, and a wind factor that implies a speed above the storm speed are red flags.

## 4. Unit tests and parity  (**SHOULD**)

- Pure functions get unit tests on REAL data where you can: a rule such as "hottest day of a typical year" on a real station year. A synthetic fixture is allowed in tests ONLY. Never show a synthetic value in the UI.
- A fix gets a test that FAILS against the old code: revert, see it fail, restore.
- Parity: the sync and the async geometry export give the same element ids, triangle counts and geometry hash.
- Profile: a profile with no overrides compiles to its preset exactly. A stray far element does not stretch the generic site box.
- Layer picker (**MUST M8**): a plain analysis never returns a part layer. A part is found by name. An ambiguous match is refused.
- Payload whitelist (**MUST M12**): a wrong key is refused.
- Budget (**MUST M11**): an oversize tile is refused before the price.
- Run the type checks and the host lint before a build (**MUST M21** for Studio). A bundler may write a bundle even with type errors, and then the user sees a broken panel.
- A green type check does not prove the bundle works: run the real build too.

## 5. Money  (**MUST M5**)

- Every run: exact price first, cap, tokens logged. After a run read `tokens`, the progress (`N of M tiles`) and the layer list.
- "Done" with 0 tokens and 0 tiles: open the layer. It may be kept results (fine) or empty (a fault).
- Do not count job rows to reason about money. One run is many jobs (one per tile). Use the run's `tokens` and the price you logged.

## 6. Screenshot rules  (**MUST M20**)

- Take a screenshot of the user path: panel click to map. Studio can run with a remote debugging port, which lets a script drive and capture the window.
- LOOK at it. Compare with your concept. State what you see and what is wrong. A screenshot nobody looked at is not proof.
- Keep secrets out of screenshots, URLs and logs (**M6**). Keep photoreal city layers off in tests.
- Click the card element, not its label text.
- Open a second model (any sample iModel). It must open with the generic profile and say so in Setup.

## 7. Package and clean-install test  (**MUST M6**; the method is **SHOULD**)

- Build the package from a CLEAN copy of the source (no data folder, no key files). A clean build can reveal imports of files that were never committed.
- Inspect the package: no data folder, no key files, no key string; the packaged assets are there; the SDK worker and the pool worker are in it.
- Test an install in a profile that has no data and no keys, if your host allows a second instance. Say what you did not test.

## 8. Report format  (**SHOULD**)

End your report with: what works (with the picture), what does not work, what you did not test, tokens spent, and the numbers table. Write plain, short sentences. Do not write "validated" for anything you only made run.

## Newer rules from field use

- Check numbers against the store's own statistics, not against a resampled GeoTIFF export. A resampled export overshoots sharp peaks.
