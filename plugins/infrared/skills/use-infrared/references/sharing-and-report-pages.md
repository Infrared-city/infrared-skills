# Share a saved city

Use a report page for a reader who wants a map. Use a read link for
someone who has a viewer. Both use a [saved city](saved-city.md) in
Infrared storage and the [1.3 preview](versions-and-preview.md).

## Create a report page

A report opens at `https://<name>.infrared.report`. Choose an available
name with lower-case letters, digits and hyphens. The default access is
public. For a private page, set access and password together when you
create it. The free plan supports private reports only.

```python
report = client.storage.report_from_template(
    "city-centre", "twin-viewer", projects=["city/centre"],
    page={"title": "City centre", "subtitle": "Solar radiation in July"},
    access="private", password=report_password)
```

Read the password from a secret store. Give it to the reader separately.
TypeScript uses `reportFromTemplate`. The page loads the first project
when it opens, so a new variant needs no new publication.

Check `review` with `client.storage.reports()` before you share the page.

| State | What the reader sees |
|---|---|
| `review` | The check is still running. Check again later. |
| `held` | The previous version stays online. Read `reasons`. |
| `None` or `null` | The new version is online. |

If all analyses disappear, check every layer in the project. One ground
layer without a tile index can fail validation for the whole city.
Changing the selected variant leaves the broken layer in place.

Use `edit_report_page` for labels and titles, `update_report_projects`
for the list of cities and `rollback_report` for a previous version.
For a custom design, download the template with `report_template`,
edit its files and use `publish_report`. Read project data under
`/_data/<site>/<project>/` on the page host. Keep API keys on the server.

## Give read access

Anyone with the URL can read the shared data. Limit the scope and
duration. Save the returned URL securely and keep it out of logs.
The response shows the token once.

```python
link = client.storage.share("city", "centre", kind="long",
                            ttl_seconds=7 * 86400, label="review")
```

Long links appear in `shares()` and have no expiry unless you set one.
Short links are unlisted and last one day by default, up to seven days.
After `rotate_share`, check `oldTokenRevocation`. If it is `pending`,
use `revoke_share` with the old ID and check for `revoked`.

## Build your own viewer

1. Start at `project.json`. Follow the variant pointer to the root,
   then the layer links to the tiles. File names change with content.
2. Select one layer by `kind` and `facts` across all parts. Check the
   analysis, period, unit and [legend](saved-city.md#the-legend-ramp-or-classes).
   If `facts.tiles` is missing, show the reason. Keep links inside the store.
3. For ground, check the index `format` string (`infrared-ground-tiles/1`)
   and `encoding`. Stop on an unknown format or encoding. At the finest
   zoom, read each tile's byte range and decode the lossless WebP.
4. For `value_u16_webp`, use `code = R * 256 + G` (no data = 65535).
   For `value_u8_webp`, use `code = R` (no data = 255). Mask missing cells
   first. Use `value = lo + step * code` with `lo` and `step` from
   `facts.values`. Zero can be valid. Sample the nearest pixel so that
   interpolation cannot change a value or class.
5. For facades and roofs, follow the 3D Tiles 1.1 links. If the viewer
   needs plain GLB, decode meshopt and expand quantised coordinates in
   the backend. Even `export_surfaces` writes compressed GLB. Keep leaf
   contents only where parents repeat the geometry. Load each shared
   layout once. Use the root height to align the tiles with the model.
   See [the iTwin example](platforms/itwin-tiles-and-frame.md#place-facades-and-roofs).
6. Check byte-range requests. For cross-origin storage, allow `GET`
   and `HEAD` and the `Range` request header.
