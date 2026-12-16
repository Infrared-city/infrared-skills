# View-out (`view-out`)

What each facade cell sees: the share of the view that each area (water, a park) and each landmark
that you name takes. Beta. 5 tokens per job. Facades only: a roof has no horizontal view.
Use the result for screening. It does not assess a view through a window.

## Inputs

The inputs of sky view (buildings, trees, terrain, context, the facade grid), and two layers:

- `areas`: GeoJSON Polygon or MultiPolygon features in `[lon, lat]`, one area per feature
  (id: the feature `id`, else the property `name`). It lies on the ground, or `height` metres above it.
- `landmarks`: one mesh per id, in the metres of the buildings. A landmark that is a building of the
  city stays in `buildings`: give the landmark the SAME id as the building.
- `outputs`: `["composition", "areas", "landmarks"]`. Unset: the areas and landmarks you give.
  `composition` adds the share of sky, terrain, buildings and vegetation, and the median view distance.

A run with no area, no landmark and no `outputs` is refused before any job.

## Reach and limits

- `feature_reach_m` (default 2,500 m): a tile sees each area and landmark within this distance.
  An area or landmark that no tile gets is named in `VIEW_TARGET_OUT_OF_REACH`.
- One job takes at most 16 areas and landmarks together. A tile with more is refused before any job:
  join small areas of one kind, or give a smaller `feature_reach_m`.
- Each landmark makes a job take fewer sensors (about 48,800 with 3 areas and 1 landmark,
  17,200 with 3 areas and 3 landmarks), so the same site needs more jobs.
- To let far buildings block the view of a far area, give them as `context_geometry`.
- The fast price estimates jobs from the mesh area. Use `exact=True` for the real plan.

## Code

```python
from infrared_sdk import ViewOutModelRequest

view = ViewOutModelRequest(analysis_type="view-out",
                           outputs=["composition", "areas", "landmarks"])
result = client.run_area_and_wait(view, polygon, buildings=buildings,
                                  layers={"areas": areas, "landmarks": landmarks})
sky = result.named_columns["sky-percent"]
park = result.named_columns["feature-view-percent:park"]   # measure:targetId
```

TypeScript: `namedColumns`. A missing value is NaN. Zero means no visible share.
The model samples a 120 by 90 degree view. It can miss narrow gaps and thin targets.
