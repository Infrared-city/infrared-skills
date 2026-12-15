# Contributing

One public skill, `use-infrared`, plus a cookbook. Treat every change as a release.

## Where things go

| Add | Where |
|---|---|
| A host (Revit, Rhino, ArcGIS, ...) | `references/platforms/<host>.md`, one or two pages; link it from the host row in `SKILL.md` |
| Code for a host page | `references/platforms/snippets/` (key from `INFRARED_API_KEY`, run it first) |
| A pattern several hosts share | `references/recipes/<name>.md` |
| An analysis | `references/analyses/NN-<id>.md` and a row in `SKILL.md` |
| A longer example | `cookbook/`, linked with an absolute GitHub URL |
| An idea you cannot build yet | a GitHub issue with the label `skill-idea` |

A page that no link reaches does not exist for an agent.

## Rules

- Describe the SDK as it is now. Older versions live only in `references/migrating.md`.
- A guide with battle scars, not a list of rules. A firm "never" only for a frozen UI, money, keys or a plausible wrong result, with the reason.
- Nothing internal: no hardware, engines, internal services, prices, keys or customer names.
- Check facts against the SDK source and guide.
- `SKILL.md` stays a router. Files stay under 400 lines.

## Before a pull request

Links resolve, the `SKILL.md` YAML parses, new code ran with a price first, and a fresh agent can do one real task with the skill.
