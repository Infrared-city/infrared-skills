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
2. Select by `kind` and `facts`. Check the index format, `facts.tiles`,
   unit and [legend](saved-city.md#the-legend-ramp-or-classes).
   Show missing cells as unavailable. Zero can be a valid result.
3. Ground uses map tiles. Facades and roofs use compressed 3D Tiles 1.1.
   If a host cannot decode meshopt, decode on the server or export
   plain GLB files with `export_surfaces`. See [BIM hosts](platforms/itwin.md).
4. Check byte-range requests. For cross-origin storage, allow `GET`
   and `HEAD` and the `Range` request header.
