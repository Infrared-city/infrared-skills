# Saved city: run a city once, then pay only for changes

A saved city keeps the results of your area as a project. You run the city once. Then you change one
thing (a tree, a building, a material). Only the tiles that the change reaches run again. The other
tiles cost 0 tokens. Every change is a named variant. The live city stays as it is until you promote
the variant.

Use it when the user compares design options on one site, updates a city over time, or wants a
viewer or a report page with the results. For a single one-off study, a plain `run_area_and_wait` is
enough.

## Five steps (Python)

```python
project = client.project("out/vienna")                       # a folder; or site=, project= of your storage
project.update(payloads=[svf, utci], city=polygon, buildings=buildings, trees=trees)  # builds "live"
park = [{"op": "add", "layer": "trees", "points": [[16.3705, 48.2098]], "height_m": 10}]
project.update(variant="park", base="live", edits=park)      # only the tiles the trees reach run
project.promote("park")                                      # "park" becomes live
```

Always give `variant=` for an edit. An edit with no `variant` changes `live` itself.

Price on request: `project.price(variant="park", base="live", edits=park)` is a fast estimate. It
is free and sends no job. `exact=True` gives the exact plan (slow on a large city). Give its tokens
as `max_tokens=` to `update` to stop an update that would cost more.

## TypeScript

The TypeScript SDK has the same saved city. The calls take one options object with the same names
in camelCase:

```ts
const project = client.project("out/vienna");                // a folder (Node); in a browser: { site, project }
await project.update({ payloads: [svf, utci], city: polygon, buildings, trees });
await project.update({ variant: "park", base: "live", edits: park });
await project.promote("park");
```

## What you can build

- **Design variants.** Compare `live` and `park` side by side. `project.variants()` lists them.
- **A city that stays up to date.** Edit buildings, trees, ground or installations when they change.
  You pay only for the changed tiles.
- **GIS files.** `project.export_geotiff(...)` writes a GeoTIFF with QGIS and SLD styles.
- **A 3D viewer.** The project holds 3D Tiles of every variant. Show them in your own viewer.
- **A report page.** Publish the project as a small web page that you can share.
- **Clean up.** `project.prune(dry_run=True)` lists the files that no variant uses.

## Read more

- Guide, "Edit a project" and "What a saved city is": <https://infrared.city/docs/sdk/>
- Edits (the `op` list for buildings, trees, ground and installations): the guide, "Materials".
