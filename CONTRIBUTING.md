# Contributing

This repository has one public skill, [use-infrared](plugins/infrared/skills/use-infrared/SKILL.md), and a [cookbook](cookbook/).

## Where things go

New content goes into an existing page. A new file only for a new SDK folder (same two files, same headings) or a new host page (same headings). Do not add pages for single ideas.

- Keep `SKILL.md` short. Link each task and host from it. Keep one analysis index.
- Add an analysis to its subject page in `references/analyses/`. Use Purpose, Inputs, Parameters, Time period, Outputs, How to read and Limits in this order.
- Use only code and necessary code comments in each SDK's `quickstart.md` and `reference.md`. Keep headings identical across SDKs.
- Host pages in `references/platforms/` use Setup, Read the model, Coordinates, Run, Draw results, Check results and Troubleshooting. Keep host code in `snippets/`.
- Put common guidance in the shared references. Put migration notes in the [SDK overview](plugins/infrared/skills/use-infrared/references/sdk-overview.md#migration). Keep estimates and token limits optional.
- Put full examples in `cookbook/notebooks/`, `cookbook/scripts/` or `cookbook/apps/`. Link them from the skill with absolute GitHub URLs.
- For an idea you cannot build yet, use a GitHub issue with the label `skill-idea`.

## Writing and code

Use ASD-STE100 Simplified Technical English. Give reasons. Reserve strong warnings for a frozen interface, cost, exposed keys or plausible incorrect results.
Keep project details out of the skill. Link to the [SDK guide](https://infrared.city/docs/sdk/).
Use only public SDKs. Exclude internal hosts, services, hardware, repository paths, prices, credentials and customer names.
Read `INFRARED_API_KEY` from the environment. Use Python 3.11 or later for cookbook code, type hints and `ruff format`.
Add contents to pages longer than 100 lines. Keep files within 400 lines. Analysis pages can be longer.

## Before a pull request

Check facts against SDK source and the guide. Run new code. Check links, anchors, front matter YAML and heading order across SDKs and hosts.
Check the README against the Python and TypeScript changelogs. Keep the preview note and cookbook dependencies in sync with the [install instructions](plugins/infrared/skills/use-infrared/SKILL.md#preview-install).
Check both marketplace files and both plugin files. Keep the Claude and Cursor descriptions and versions in sync.
Edit AGENTS.md for Claude Code too. CLAUDE.md links to it. Keep the [Copilot instructions](.github/copilot-instructions.md) in sync and use paths relative to that file.
Check that a new agent can complete a real task from the skill.
At the 1.3 release, change `sdk-1.3-preview` links and `-b sdk-1.3-preview` in the README and skill to `main`, and update the preview pins.

## Report a problem

At the end of the task, check whether a step was missing, hard to find
or incorrect. If the guide worked as expected, you are done.

If you found a problem, offer the user a short draft they can send to
the [skill maintainers](https://github.com/Infrared-city/infrared-skills/issues).
Leave the decision to send it to the user.

### Optional feedback draft

- **Page and section** — Where did you find the problem?
- **Expected result** — What did the guide say would happen?
- **Observed result** — What happened and how did it affect the task?
- **Suggested change** — What would help the next reader?

Leave out credentials, private project details and customer data.
