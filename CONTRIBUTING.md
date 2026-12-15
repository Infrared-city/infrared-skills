# Contributing

This repo ships one public agent skill, `use-infrared`, and a cookbook.
External developers and their AI agents (Claude, Codex, Gemini, Copilot)
read it. Treat every change as a public release.

## How the skill is built

```
plugins/infrared/skills/use-infrared/
├── SKILL.md                 router only: what Infrared is, simulations, read first, preflight, task table
└── references/
    ├── essentials.md        frames, inputs, tiles, cost, battle scars
    ├── sdk-1.3-overview.md  the whole SDK in one page
    ├── app-design.md        plan an app: users, studies, dimensions, layouts, invariants
    ├── design-parameters.md what a designer can change and what it moves
    ├── saved-city.md        projects, variants, edits, sharing
    ├── install-1.3.md, migrating-to-1.3.md
    ├── analyses/NN-*.md     one page per analysis
    ├── platforms/*.md       one page per host (iTwin, Grasshopper, SketchUp, Blender, ...)
    ├── platforms/snippets/  code the platform pages link to (ships with the skill)
    ├── python/, typescript/ language pages
    └── recipes/             patterns across hosts (backend, persistence, rendering, compare)
cookbook/                    notebooks, scripts and apps (not shipped with the plugin)
```

`SKILL.md` loads when the skill triggers. Everything else loads only when
the router or another page points to it, so a page that no link reaches
does not exist for an agent.

## Add something

| You want to add | Do this |
|---|---|
| A host platform (Revit/Dynamo, Rhino, ArcGIS, Unreal, ...) | One page `references/platforms/<host>.md`, about 1–2 pages: the shape that worked, where the SDK runs, placing the model, drawing results, battle scars, signs you are done. Put longer code in `platforms/snippets/<host>_*.py` and link it. Add one row to the router's host line in `SKILL.md`. |
| A snippet | `references/platforms/snippets/`. Self-contained, key from `INFRARED_API_KEY`, a header comment that says which page uses it and what the caller must supply. Run it before you commit. |
| A recipe (a pattern several hosts share) | `references/recipes/<name>.md`, linked from the router row it serves. |
| An idea or a request you cannot build yet | Open a GitHub issue with the label `skill-idea`. Do not add placeholder pages. |
| A cookbook example | `cookbook/notebooks/`, `cookbook/scripts/` or `cookbook/apps/`. Link to it from a page with an absolute GitHub URL: the cookbook does not ship with the plugin. |
| A new analysis | `references/analyses/NN-<id>.md` (question, inputs, request, result, traps), a row in the `SKILL.md` simulations table and in `design-parameters.md`. |
| A fix from a user or an agent | Change the page, and add the trap to the page's battle scars if it cost someone money or gave a plausible wrong result. |

## Rules

- **SDK 1.3 only.** Describe 1.3 as plain fact. Older versions appear in
  two places only: the pointer line in `SKILL.md` and
  `references/migrating-to-1.3.md`. No "on 1.0 ..." notes elsewhere.
- **Tone.** A friendly guide with battle scars: what happened, why, what
  works. Use a firm "never" only where breaking it is severe or hard to
  undo (a frozen host UI, money spent, leaked keys, a plausible wrong
  result), and give the reason. Simple English (ASD-STE100).
- **Nothing internal.** No hardware or where things run, no engine or
  solver names, no internal services, hosts, repo paths, ticket IDs,
  customer names, token prices, API keys, memory formulas, job or billing
  key mechanics, or REST route maps. Say what to call, what comes back and
  that the preview gives the price.
- **Facts come from the SDK.** Check field names, defaults and behaviour
  against the SDK source and the SDK guide for 1.3 before you write them.
  A fact you saw in one run is "we saw", not a rule.
- **Size.** `SKILL.md` stays a router (about 110–130 lines, folded YAML
  description under 1,024 characters). Every file is 400 lines or fewer;
  pages over 100 lines start with a contents list.
- **Links.** Relative links stay inside `plugins/infrared/`. Everything
  else is an absolute URL.

## Before you open a pull request

1. Link check: every relative link resolves.
2. YAML check: `ruby -ryaml -e 'YAML.load(File.read(ARGV[0]).split("---")[1])' plugins/infrared/skills/use-infrared/SKILL.md`
3. Run the code you added, price first (`preview_area` or `project.price`), with a cap.
4. Give a fresh agent one real task with only the skill and watch which
   pages it opens, where it guesses and what it gets wrong. Fix the page,
   not the agent.
5. Open the pull request against the branch of the SDK line you
   describe (today: `sdk-1.3-preview`).
