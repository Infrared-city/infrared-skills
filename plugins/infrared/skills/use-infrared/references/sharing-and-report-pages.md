# Share a saved city

Use a report page for a reader who wants a map. Use a read link for
someone who has a viewer. Both use a [saved city](saved-city.md) in
Infrared storage.

## Contents

- [Create a report](#create-a-report-page) · [Find a project](#find-a-project) · [Read access](#give-read-access)
- [Build a viewer](#build-your-own-viewer) · [Read the legend](#read-the-legend)

## Create a report page

A report opens at `https://<name>.infrared.report`. Choose an available
name with lower-case letters, digits and hyphens.

New reports default to public access. The free plan permits only
private reports. On that plan, set `access="private"` and supply
a password when you create the report.

```python
report = client.storage.report_from_template(
    "city-block", "twin-viewer", projects=["city/block"],
    page={"title": "City block", "subtitle": "Solar radiation"},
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

## Find a project

The first save to Infrared storage lists the site and project in
`client.storage.sites()` and `client.storage.projects(site)`. If a
listing fails, check the update warnings. The save can still succeed.
Use `project_target(site, project, scope="r")` or
`projectTarget(site, project, "r")` for temporary read access.
The default scope allows writes.

## Give read access

Anyone with the URL can read the shared data. Limit the scope and
duration. Store the URL securely. The response contains a secret token.
Do not log or paste it.

```python
link = client.storage.share("city", "block", kind="long",
                            ttl_seconds=7 * 86400, label="review")
url = link["url"]
```

Long links appear in `shares()` and have no expiry unless you set one.
Short links are unlisted and last one day by default, up to seven days.
After `rotate_share`, check `oldTokenRevocation`. If it is `pending`,
call `revoke_share` with the old ID until the state is `revoked`.

## Build your own viewer

1. Start at `project.json`. Follow the variant pointer to the root,
   then the layer links to the tiles. File names change with content.
2. Use `role` to distinguish analysis, part, inputs and context. Follow
   `parent` from a part to its analysis. For view-out, read `target` and `column`.
   Select one layer by `kind` and `facts` across all parts. Check the
   analysis, period, unit and [legend](#read-the-legend).
   If `facts.tiles` is missing, show the reason. Keep links inside the store.
3. Ground maps use Web Mercator. Use the SDK's readers for values.
   See [saved map export](saved-city.md#read-and-export). Preserve
   missing values. Zero can be a valid result.
4. For facades and roofs, follow the 3D Tiles links. Use the layer
   legend to show values. Show cells with no value as missing.
   See [the iTwin example](platforms/itwin.md#place-facades-and-roofs)
   and the [public viewer guide](https://infrared.city/docs/sdk/#own-viewer).

## Read the legend

Branch on `legend.kind`. A class legend has no `stops`.
Accessing `legend.stops[0]` on it fails.

| Kind | How to draw |
|---|---|
| `ramp` | Use `min`, `max` and `stops` for continuous colour. Read `mode`, `fixed`, `dataMin` and `dataMax` for the scale and data range. |
| `ramp` with `classes` | Use one colour per bin. It is still a numeric ramp. |
| `classes` | Use `from <= value < to` and `color`. Count by `id` and display `label`. |

`colour_range="data"` uses rounded limits around the 2nd and 98th
percentiles. It is the default for UTCI, wall temperature, solar radiation,
sun hours, daylight availability and wind speed. Other scales default to
`fixed`. Classes need no range. Edits keep the scale of their layer
(`COLOUR_RANGE_NOT_USED`). For comparisons, colour the values on one scale.
