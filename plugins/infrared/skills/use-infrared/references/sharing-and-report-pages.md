# Share results: report pages, share links, your own viewer

**Preview:** `client.storage` (report pages and share links) is in 1.3 builds only. See [versions-and-preview](versions-and-preview.md). The full guide is on the docs site: <https://infrared.city/docs/sdk/>. This page gives the shape and the traps.

Contents: Report pages · Change a report · Your own page design · Share links · Build your own viewer · Pitfalls

All three ways read a [saved city](saved-city.md) in your Infrared storage. Making and changing a report page or a share link costs no tokens.

## Report pages

A report page is a hosted website at `https://<name>.infrared.report`. People open a link, see the city in 3D, pick an analysis and a variant, and read the value under the pointer. You run no server.

You need a saved city in your Infrared storage (`client.project(site="vienna", project="centre")`; a folder on your computer or your own bucket is not read) and a free name (lower-case `a-z`, digits, `-`: it is the address).

```python
report = client.storage.report_from_template(
    "vienna-centre", "twin-viewer", projects=["vienna/centre"],
    page={"title": "Vienna inner city", "subtitle": "Solar radiation, July"},
    access="private", password=report_password)   # read it from your secret store
print(report["url"], report["review"])
```

```ts
const report = await client.storage.reportFromTemplate(
  "vienna-centre", "twin-viewer", ["vienna/centre"],
  { page: { title: "Vienna inner city", subtitle: "Solar radiation, July" },
    access: "private", password: reportPassword });   // read it from your secret store
console.log(report.url, report.review);
```

- `projects` are the saved cities the page may read, as `"<site>/<project>"`. The page shows the first one with its list of variants.
- The page reads the saved city when it opens. A new variant needs NO new publish.
- `report_templates()` (TypeScript `reportTemplates()`) lists the templates. `twin-viewer` is the ready viewer.
- Every new version gets an automatic check of its page text before it goes online. `review` is `None` (TypeScript `null`): online. `{"status": "review"}`: the check still runs; look again with `reports()`. `{"status": "held", "reasons": [...]}`: the check stopped this version, and the version that was online before stays online.
- Pass `access="private"` and the `password` in the SAME call, so the page is never public, not even for a moment. The free plan has private reports only. The default is public.
- The name must be free, must not end in `-stg`, and must not contain a reserved word (for example `infrared`).
- After the call, `review` is `{"status": "review"}` for about 15 seconds, then `None`: poll `client.storage.reports()`.
- `update_report_projects` and `edit_report_page` (title, subtitle, variant, `variantLabels`, `analysisLabels`, camera, places, kpis) cost no tokens. When two analyses share a name (the same analysis for different windows), rename them with `analysisLabels`.

## Change a report

All are calls on `client.storage` (TypeScript: the same name in camelCase).

| You want | Python |
|---|---|
| A new title, subtitle, description or logo | `edit_report_page("vienna-centre", {"title": "..."})` |
| The page before the last change | `rollback_report("vienna-centre")` |
| Only people with a password | `set_report_access("vienna-centre", "private", "a-long-password")` |
| Other saved cities on the page | `update_report_projects("vienna-centre", ["vienna/centre", "vienna/north"])` |
| Take it offline, and back | `retire_report(name)`, `restore_report(name)` |
| List your reports | `reports()` |

Keep a report password out of code, logs and screenshots. Send it to the reader in a separate message.

## Your own page design

A template is a folder with an `index.html`.

```python
client.storage.report_template("twin-viewer", "my-report/")   # the files into my-report/
# change my-report/: colours, texts, key figures, your logo
client.storage.publish_report("vienna-centre", "my-report/", projects=["vienna/centre"])
```

In TypeScript `reportTemplate(id)` gives the files and `publishReport(name, files, { projects })` puts them online. Each publish is a new version; the two before it are kept for `rollback_report`.

- A page reads the files of a saved city at `/_data/<site>/<project>/...` on its own address. It holds no API key.
- A page loads scripts only from its own files and a few public script hosts (the template README names them).
- Put a `preview.png` (1200 x 630) at the top of the folder: a link to the report then shows this picture.

## Share links

A share link gives read-only access to a site, a project or one file, with no account.

```python
link = client.storage.share("vienna", "centre", kind="long", ttl_seconds=7 * 86400, label="council")
print(link["url"])          # link["token"] is shown ONLY here
client.storage.shares()     # the long links (never the token)
new = client.storage.rotate_share(link["tid"])
client.storage.revoke_share(link["tid"])
```

```ts
const link = await client.storage.share("vienna", { project: "centre", kind: "long", ttlSeconds: 7 * 86400, label: "council" });
console.log(link.url);      // link.token is shown ONLY here
await client.storage.shares();
const next = await client.storage.rotateShare(link.tid);
await client.storage.revokeShare(link.tid);
```

- `kind: "long"` (the default): listed, can be rotated and revoked, no expiry unless you set `ttl`. `kind: "short"`: not listed; 24 hours by default, 7 days at most.
- **The token is a secret.** It is shown once, in the answer of `share`. Never log it, print it into a ticket or commit it. Anyone with the link can read.
- `rotate_share` gives a new link and stops the old one. If `oldTokenRevocation` is `"pending"`, the old link still opens: call `revoke_share(old tid)` until its `state` is `"revoked"`.

## Build your own viewer

A saved city is a folder of static files in the open 3D Tiles 1.1 format. A viewer reads it with no Infrared code and no key.

```text
vienna/
  project.json      the name and the frame
  v/live.json       pointer of the variant "live" (its root file); v/index.json lists the variants
  r/<sha>.json      a root file: every layer of one version
  c/ g/ n/ ...      tiles and data
```

1. Read the pointer `v/<variant>.json`. Its `root` is the root file path, relative to the pointer.
2. Read the root. Its `layers` list each layer with `id`, `kind` (`facades`, `walls`, `ground`, `grey`, `installations`, `view-target`, `trees`, `terrain`, `indoor`) and `facts` (`tiles`, `analysis`, `label`, `unit`, `legend`, `shown_by_default`). Pick a layer by `kind` and facts, not by the exact id.
3. Load `facts.tiles` as a normal 3D Tiles tileset (a ground layer is web-mercator map tiles, not 3D Tiles). Facade cells carry the value (property `value`): colour them with the legend. A cell with no value is shown as "no value", never as a result.

- **Never build a store path.** File names come from content. Follow the links from pointer to root, root to layer, layer to tiles.
- The host must answer `Range` requests (`python -m http.server` does not). A bucket needs `GET`, `HEAD` and `Range` in its CORS rules.
- A strict host (no WebAssembly, no custom shaders): the facade tiles are meshopt compressed and carry values only. Decode and colour in a worker or the backend, or write plain GLB files with `export_surfaces` (`exportSurfaces`). See [surface-results-integration](surface-results-integration.md) and [platforms/itwin](platforms/itwin.md).
- Check the `format` string of an index before you decode it and refuse a version you did not test.

## Pitfalls

- A report page needs the saved city in Infrared storage. A local folder is not enough.
- **A report page validates the WHOLE saved city.** One leftover ground layer without a tile index (for example a part layer that has no cells) makes the page say the saved city is not valid and show NO analysis. Choosing another `variant` does not help. Publish a clean project, or keep the published city clean.
- `storage.sites()` and `projects(site)` can list nothing while `storage.project(site, name)` finds the city: use exact names.
- Keep the report password in a git-ignored local file or a secret store. Never print it.
- A held version does not replace the online one. Read `review` before you tell the client the page is live.
- A free plan cannot make a public report.
- Provenance: put the source model and version in the page title or description, so a reader knows what the page shows.
