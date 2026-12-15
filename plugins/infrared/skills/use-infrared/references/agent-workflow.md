# Agent workflow: design variants, step by step

Use this checklist when a user asks "what cools this place?", "compare A and B", "where do we
put PV?" or "which floors need air-con first?". Each step links to the page with the code.

Make each snippet complete so the reader can copy it and run it.

1. **Check the setup.** Use production unless Infrared supplied a different
   endpoint (see [run-model](run-model.md)). Which site polygon? Whose geometry (their model, or public
   data)? Which period (a hot afternoon, a summer, a year)? Which costs, if they want a cost
   table?
2. **Plan the variants.** One baseline and one change per variant. Write them as a dict:
   name -> request fields and layers. This helps isolate the effect of each change.
3. **Build the inputs** with the examples in [design-variants](design-variants.md).
   Pass `installations=` on the call (or on the request, not both). Check for ground overlaps and missing tree sizes.
4. **Preview** each request with the same payload and layers. Check cost and job count.
   Use `exact=True` and set `max_tokens` for the run.
5. **Run** the baseline and the variants. Same polygon, same weather, same time.
6. **Check the warnings** of every result ([warnings-and-refusals](warnings-and-refusals.md)).
   A warning that an input was removed means the variant did not test what you planned.
   Fix it or report it.
7. **Look at a picture** of the baseline and of each delta. Buildings on buildings, cooling
   under the measure. Only then compute numbers.
8. **Compare** with [recipes/compare-and-derive](recipes/compare-and-derive.md): polygon
   mean, area above a threshold, best cell, cost per kelvin, PV kWh, air-con rank.
9. **Report** in plain words:
   - the numbers with units, the polygon, the period and the station;
   - "screening grade": good to rank variants, not a certified result;
   - what the model does not do (wind under a sail, the reflected sun of a light facade);
   - every warning that changed an input;
   - costs are the user's numbers.

For an independent check, inspect the inputs and the map. A
[repeat](saved-city.md#price-cache-and-repeats) can return the original result.
Report the effect over the area. A single cell can hide warmer spots.
Light surfaces can reflect sun onto people. Check the time of day too.
The main effect of advanced thermal physics appears after sunset.
