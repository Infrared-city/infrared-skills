<p align="center">
  <a href="https://infrared.city/">
    <img src="docs/assets/header.svg" alt="Infrared Skills: agent skill and cookbook for the Infrared SDK" />
  </a>
</p>

Infrared simulates wind, sun and heat in cities and buildings, and this repo gives your AI agent the skill to use it.

## Install the skill in your agent

Get an API key at [infrared.city](https://infrared.city/). Set `INFRARED_API_KEY` where your code runs. Keep the key out of chat and source code.

### Claude Code

Until the 1.3 release, run these commands one at a time in Claude Code.

```text
/plugin marketplace add Infrared-city/infrared-skills#preview/skill-13-structure
/plugin install infrared@infrared-skills
```

After release, use these commands instead.

```text
/plugin marketplace add Infrared-city/infrared-skills
/plugin install infrared@infrared-skills
```

### Cursor, Codex CLI, GitHub Copilot and Windsurf

All four read `.agents/skills/`. Run this in Bash or Zsh from your project folder to install the 1.3 preview.

```bash
src=$(mktemp -d)
git clone --depth 1 -b preview/skill-13-structure \
  https://github.com/Infrared-city/infrared-skills.git "$src"
mkdir -p .agents/skills
cp -R "$src/plugins/infrared/skills/use-infrared" .agents/skills/
```

**Other agents** that read `AGENTS.md` can use the same copy command. Add this line to your project's `AGENTS.md`.

```text
For Infrared tasks, read .agents/skills/use-infrared/SKILL.md first.
```

**Cursor** also supports plugins. After release, open **Customize → Plugins → Browse Marketplace → Add Marketplace → Import from GitHub**.
Paste this URL, select **User**, import the marketplace and install `infrared`.

```text
https://github.com/Infrared-city/infrared-skills
```

### Claude Desktop and web

In Bash or Zsh, make a ZIP file of the preview skill.

```bash
src=$(mktemp -d)
git clone --depth 1 -b preview/skill-13-structure \
  https://github.com/Infrared-city/infrared-skills.git "$src"
(cd "$src/plugins/infrared/skills" && zip -qr - use-infrared) > use-infrared.zip
```

In Claude, choose **Plugins → Add → Upload plugin** and select `use-infrared.zip`.

## Then just ask

- “Make a map of the sky view factor around Karlsplatz in Vienna.”
- “Build a small web app where I can draw an area, press Run and see thermal comfort on a map.”
- “Write a Grasshopper component that shows how much summer sun each facade gets.”
- “Save this city online. Tomorrow I want to move the trees in Rhino using the Python SDK or in my own app.”

## What's new in 1.3

- **Save your city online.** Your site, settings and results stay together. Reopen and edit the city with your agent (MCP), Python, TypeScript or your own app.
- Show facade and roof results in a 3D viewer with **3D Tiles**.
- Use the **TypeScript SDK** to compare designs in a web app.
- Check **indoor daylight and energy use** room by room.
- Run **facade simulations** faster.

Updating an existing project? See the [migration guide](plugins/infrared/skills/use-infrared/references/sdk-overview.md#migration).

## Inside this repo

- The [skill](plugins/infrared/skills/use-infrared/SKILL.md) helps your agent choose and run a simulation.
- The [cookbook](cookbook/notebooks/) has notebooks with results you can read on GitHub.
- The [host guides](plugins/infrared/skills/use-infrared/references/platforms/) cover Rhino, Grasshopper, Revit, SketchUp, Blender and Bentley iTwin.

![Eight climate maps of the same 1.5 km square in central Amsterdam](docs/assets/amsterdam-8-analyses.webp)
