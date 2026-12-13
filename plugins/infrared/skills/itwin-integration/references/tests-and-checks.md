# Tests and checks before you say "done"

Levels: **MUST** (with an ID), **SHOULD**, **MAY**.
Rule 0 (**MUST M20**): LOOK at the data before you compute any metric. A misaligned, flipped, shifted or mis-scaled input gives a confident, precise, meaningless number. Make the picture first. Then the number. Attach the picture to the report.

## 1. Inputs overlay: the translator proof  (**MUST M20**)

Goal: show that the SDK inputs sit on the model: same place, same orientation, same units.
1. Run the translator in a test harness on a COPY of a model file, outside the host. It writes the inputs, a manifest and a top-down dump of the original geometry.
2. Draw the overlay: inputs over the original. Draw ground, terrain and zones over it too.
3. LOOK at it. Buildings sit on buildings. The site box is where you expect. Trees stand on the ground. Ground polygons cover roads and lawns, not buildings. Zones are on their places. Nothing is mirrored or turned by 90 degrees. Check height at a known survey point and at roof edges.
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
| Recomputed | The same statistic from the original values by a second method |
| Plausible | A physics and weather check |
| Meaningful | Does it help a decision |
| Fix | What to change |

How:
1. **Recompute independently.** Use the native grid and exported zone rings to compute the statistics again (for example in Python). Check the store statistics for the same area. Use a float GeoTIFF only if it preserves the original grid.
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
- Run the type checks and the host lint before a build (**MUST M21**, **M23** for Studio). A bundler may write a bundle even with type errors, and then the user sees a broken panel.
- A green type check does not prove the bundle works: run the real build too.

## 5. Money  (**MUST M5**)

- For each paid run, verify the exact quote, confirmation and cap. Check recorded usage, tile progress and the layer list.
- If a completed run reports no new work, open the layer. It may be kept results (fine) or empty (a fault).
- Check the usage record against the quote. A run can contain many tile jobs. A job count does not give the total charge.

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

End your report with: what works (with the picture), what does not work, what you did not test, the usage record and the numbers table. Write plain, short sentences. Do not write "validated" for anything you only made run.

## 9. Integration checks

- **MUST M25** Test an empty profile, fill alone, surroundings alone, a path with no ground and a roof with no building. Verify that neither quote nor start ran. Correct the rule and check that the case can reach the quote step.
- **MUST M26** Use a bent corridor, a narrow path, a barrier and a bridge. Inspect the mask and section after filtering. Check the path ends, deck clearance and barrier. A ground query must not return a deck reading.
- **MUST M27** Try unknown tools, extra fields, an invalid reply, a foreign run ID and a stale quote. Reject each one. Check that `ask` cannot submit work. Repeat a confirmed start and verify that it cannot create a second job.
- **SHOULD** Test the mapping rules with overlapping category and class matches, a missing property, two model IDs and a polygon with a hole. Inspect the rule counts. Test a saved override.
- **SHOULD** Run an offline test with a small iModel and a test SDK reply. In the installed host, use a saved result or an authorised capped run. Record which path you tested.
- **MUST M20** Attach the input overlay, plan and oblique result views with a legend, and a selected element with its source ID, piece and reading. Check reverse selection, a shared group, an unmapped ID and a changed revision.
- **SHOULD** Record the host version, package, model revision and checks that remain open. On the second site, check its terrain, local hours and weather source.

## 10. Sixteen common traps (**SHOULD**)

| Trap | Prevention or test |
|---|---|
| 1. A separate viewer hides the decision. | Start with one question and follow it to a selection in the current viewport. |
| 2. A host update breaks the plugin. | Check installed declarations for `@public` and run the host lint. |
| 3. A converted image loses values. | Keep native grids, tile links and numerical values. Test a known cell. |
| 4. The model changes during a read. | Read the active model. Discard old inputs on revision change. |
| 5. A new analysis lacks an output. | Keep its descriptor, translation and display logic together. Test registry coverage. |
| 6. Different views use different settings. | Use one descriptor per analysis and one result index. Test the default card or custom view. |
| 7. A second site inherits local settings. | Load its own site pack and check the camera, rules, zones, terrain and time zone. |
| 8. Translation blocks the window. | Yield between batches. Trace the main thread during translation, tile loading and layer changes (**M4**). |
| 9. A command accepts an invalid reply. | Use one typed IPC map and test both schemas at runtime. |
| 10. A failure exposes a key. | Use one credential provider. Test logs, replies, screenshots and saved state with a fake key. |
| 11. The package uses the wrong services. | Load one host configuration. Check endpoints, storage and worker assets. |
| 12. A second sign-in duplicates handlers. | Test failed startup, failed restore, sign-out and sign-in. Check autosave, timers, workers, caches and graphics. |
| 13. Polling continues after cancellation. | Limit retries, increase the delay and test cancellation. |
| 14. A lost reply causes another start. | Interrupt a reply. Recover the original run ID and check the submission count. |
| 15. A resumed run exceeds its budget. | Price the actual bundle. Check each part and deduct prior usage from the approved cap. |
| 16. Test settings enter the package. | Scan source and package for demo flags, sample coordinates, credentials and service overrides. |
