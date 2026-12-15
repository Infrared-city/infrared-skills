# Designing an app with Infrared results

Read this before you build an app, plugin, dashboard or report that shows
Infrared results to people. It is platform-neutral. For a host, also read
its page in `references/platforms/` (iTwin, Grasshopper, SketchUp, Blender).

## Contents
1. Workflow
2. App parts
3. Studies: which simulations to run
4. Result dimensions
5. Ways to organise results
6. Run state
7. Invariants to test
8. Before you show the app

There is no single correct layout. A climate app answers a decision ("Is
the bedroom too hot in 2050, and what fixes it?", "Which gate is unsafe in
the next 36 hours?"). Choose from the user's decision. Firm rules are only
the invariants in section 7.

## 1. Workflow

```
- [ ] Users and decisions written down (2–4 user stories)
- [ ] App parts chosen (section 2)
- [ ] Studies chosen, lean, every sensible variant run (section 3)
- [ ] Dimensions classified for THIS app (section 4)
- [ ] Layout and state chosen, with reasons (section 5)
- [ ] One-page mock-up with real labels and numbers at two widths, agreed
- [ ] Invariants tested on a real saved project (section 7)
- [ ] Every mode inspected with real results (section 8)
```

If several agents build the app, give each one this skill and the agreed
mock-up; in our projects, agents without them invented structure.

## 2. App parts

Pick only what a user story needs.

| Part | Answers | Pays off when | Skip when |
|---|---|---|---|
| Site risk report | What threatens this place today and in 2050? | First visit; risk managers | The user only compares designs |
| Studies | Which questions we simulate, with which weather and time; price; run | Several studies; users start runs | One fixed, read-only study |
| Results | How bad, where, when? | Always | — |
| Design options and operations | What helps? | A decision between measures | Monitoring only |
| Comparison | How much better is B than A? | Adaptation decisions | One design |
| Live (forecast or replay) | What happens in the next hours? | Operators, events | Planning only |
| Story or tour, report export | Show findings to others | Meetings, approvals | Daily tools |
| Input check | Is the model placed, scaled and mapped right? | Before every paid run | — |
| Provenance | Can I trust this number? (analysis, weather file, assumptions) | Any verdict | Sketches |
| Alerts, portfolio, cost and carbon | Thresholds; worst site; payback | Operators; owners of many sites; investment | One site, comfort only |
| Agent commands | The same flows for an AI agent | Automation | Cheap if the UI already uses commands |

Link the parts: a report finding opens the study that tests it; a study
opens its results; a map caption names the study, condition and option.

## 3. Studies: which simulations to run

A study is a question with fixed conditions (weather, time) and a set of
analyses. Start with the studies that answer the user's decision, and run
every sensible variant of them: missing combinations make comparisons hard
to read. Drop invalid combinations (AC with windows open). Price first; these recipes
support screening and design comparison, not code-compliant assessment.

| Study | Analyses and time | Variants worth running | Show | Limits |
|---|---|---|---|---|
| Overheating | [`energy-balance`](analyses/12-interior-energy-balance.md) with a full weather year. Use the same week in a future file | Designs × operations. Use heat-wave `solar_shading` for blinds and shutters and `installations` for fixed shading | Hottest room peak, air Kelvin-hours above 26 and 31 °C, hot nights, room chart | A typical year's hottest week is not an extreme heatwave. Name how the future file was made. For a verdict use an adaptive-comfort method (EN 16798-1, CIBSE TM52/TM59) |
| Annual energy | `energy-balance`, full year, today and future | Designs; operations only as fixed schedules | Heating and cooling separately, monthly bars | Schedules are assumptions; say so |
| Daylight | `daylight-factor`, no weather | Only what changes daylight (glazing, shading) | Mean per room, grid on the floor | Says nothing about direct sun, glare or annual autonomy |
| Outdoor heat | `thermal-comfort-index` (UTCI) for a hot window; `thermal-comfort-statistics` for hours | Trees, shade, surfaces | Map and zone values | Include the buildings and trees that shade the area |
| Sun and shade | `direct-sun-hours` summer and winter day | Massing, trees | Hours map | Cheap context for heat and gardens |
| Pedestrian wind | `pedestrian-wind-comfort` (Lawson) over a year, or `wind-speed` per direction | Building massing and trees | Comfort classes at entrances and corners | Wind analyses remove installations, including screens. |
| Solar | `solar-radiation` on roofs and facades | Roof layout | kWh/m² per roof | — |

Before you compare options, check that the maps line up. Use the same
area, period, units and scale. Explain the uncertainty in the results.

Grid sizes and dates in past projects were choices, not standards. Read
each analysis page for the supported settings. Future weather (2050 and
similar) is not generated by the SDK: bring a morphed or generated weather
file and show its source and method in the app.

## 4. Result dimensions

One value depends on many choices. Classify each once for this app and
use the same names in data, storage keys and UI. Which SDK inputs each
design option or operation can change: [design-parameters](design-parameters.md).

| Dimension | Examples | Usually | New run? | Changed by |
|---|---|---|---|---|
| Site and context | Location, terrain, neighbours, existing trees | Fixed | Yes | Project |
| Model version | Changeset, CAD revision | Hidden, stored with the run | Yes | Edits |
| Design option | Extension, canopy, new trees, roof insulation, solar glass | Design option | Yes | Planner |
| Operation | Blinds, night ventilation, window opening, AC setpoint | Operation, nested under a design | Yes | Occupant, daily |
| Climate and event | Today, 2050, hottest week, design storm | Condition (part of a study) | Yes | Study author |
| Time window | Hour, week, year, forecast hours | Condition | Yes | Study author |
| Analysis and statistic | UTCI p90, room peak, annual kWh | Analysis | Often shares a run | Reader |
| Scope | Whole house, room, zone, ground, facade, hour | Scope | Usually no | Reader |
| Provenance | SDK version, weather file, units, time zone | Hidden, in details | — | Run |

For each design option, call `price` and `update` on a [saved-city variant](saved-city.md#compare-sub-areas),
then call `compare` on the same sub-area.

Items that can sit on more than one axis; decide from the user stories:

- **2050.** A condition for a planner who compares; the fixed context for
  an investor who only looks at 2050.
- **Window opening, blinds, night air.** Input changes, so some tools call
  them design variants. They cost nothing to build, change daily and
  combine with every design: treat them as operations under a design.
  A built item (automatic shutters) is a design option.
- **AC.** An operation when it is a setting; a design option when the
  question is whether to install it.
- **Trees.** Design option when planned, context when existing.
- **Occupancy.** Context when fixed by use; operation when the user can
  change it.

By default one control changes one dimension. Merge on purpose only (a
preset such as "Summer night, blinds closed") and label what it sets.

## 5. Ways to organise results

| Choice | Options | Trade-off |
|---|---|---|
| Navigation | Workflow tabs (Site · Studies · Results · Live); one scroll dashboard; map first with a floating inspector; a question wizard | Tabs suit many studies; a dashboard suits readers; map-first suits "where"; a wizard suits one decision |
| Results layout | Sections per study with one card per metric; options × analyses grid; ranked comparison table; topic groups | Study sections keep the project's own structure; a grid compares but is dense; a ranking hides maps; topic groups invent a second structure |
| What-if choices | Side rail with a value per row; pill bar; drop-down; grid columns | A rail shows many values but needs width; pills wrap and mix with other rows; drop-downs suit long lists (rooms) |
| Moving between results | Back to overview; previous/next and a jump list in the detail view; tabs per result | Previous/next keeps the reader in place |
| Selection state | One shared selection object; a route or URL; per-component state; auto-jump to the first result | One object or a route is restorable and agent-friendly; per-component state causes jumps; auto-jump changes the user's question |

Choose by primary user:

| User | Often works |
|---|---|
| Homeowner, one decision | Question first, one results page, options with values |
| Planner comparing measures | Studies + results with options and A/B difference maps |
| Venue operator | Live first: forecast, alerts, time scrubber |
| Risk manager | Site report first, hazards linked to studies |
| Engineer | Results with inspector, room and surface scope, export |

## 6. Run state

Runs move `draft → priced → queued → running → done | failed | cancelled`.
Save the model revision, design, weather file, time window and analysis
settings with each result. When a user opens a run or changes an input,
compare the current inputs with the saved ones. Mark the result as
outdated if they differ and show what changed. For imported daylight,
also check [the layer status](saved-city.md#import-a-finished-run).

Show the cost to update missing or outdated results. Show a missing
result, a failed run and a zero value separately.

## 7. Invariants to test

These held in every layout users accepted. Test them as transitions on a
real saved project, not on mocks.

1. When the user changes a design, operation or comparison, keep the
   study, metric, room, scroll position and open detail.
2. A missing run says what is missing and offers Run. It does not blank
   other studies or switch to another study.
3. Navigation and header do not move between modes.
4. Every editor has a visible Back that restores view and scroll.
5. Reopening a project shows the same values, whatever order the data
   arrives in.
6. Caption, legend and chart name the same study, option, metric and time.

## 8. Before you show the app

- Overlay the inputs on the model and look: placement, scale, height,
  north, context, rooms.
- Run every promised study and variant; reopen; read the values.
- Inspect every mode with real results at a narrow and a wide width.
- Show the app with real results only; a test value shown as real costs trust.
