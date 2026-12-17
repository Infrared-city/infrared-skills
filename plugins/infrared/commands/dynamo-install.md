---
description: Install the Infrared script for Revit 2026 (Dynamo) on this machine
allowed-tools: Bash(python:*), Bash(python3:*), Read
---

Install the Infrared Dynamo script for Revit 2026. The words of the user are: $ARGUMENTS

Read them, then give the installer only the options it knows: `--ref`, `--source`, `--zip`,
`--target`, `--zip-out`, `--build-only`, `--force`. Leave out every other word. Never put the
words of the user in the command line without a check.

## 1. Run the installer

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/use-infrared/scripts/install_dynamo.py" [the options above]
```

On Windows the command is `python`, not `python3`. Without `--ref`, the installer gets the
release tag of this plugin (`v` + the version in `.claude-plugin/plugin.json`). The run needs
some minutes: it downloads about 60 MB of wheels, each checked against its sha256 hash. Before you start, tell the user to close Dynamo and Revit, because an
open graph holds the files of an earlier install.

## 2. Read the result

- **Done + a path:** give the user the path of `IR_Analysis.dyn`. Go to step 3.
- **"This machine has no Windows libs folder":** this is a Mac or Linux. The zip is built and the
  message holds its path. Tell the user to copy it to the Windows machine with Revit and to unzip
  it into `%APPDATA%\Infrared\revit-dynamo`. The build is the same zip on every host.
- **"is in use":** Dynamo or Revit is open. Ask the user to close both, then run the command again.
- **"is not an Infrared install and it holds files":** the target folder is not an Infrared
  install. Ask the user before you run the command again with `--force`.
- **"GitHub has no ref":** the release tag of this plugin is not on GitHub yet. Ask the user
  which tag or branch to use, then run the command again with `--ref <tag or branch>`.
- **"The archive of \<ref\> holds no cookbook/apps/revit-dynamo":** the script is not in that ref yet.
  Run the command again with `--ref <branch>`.

## 3. The first steps in Revit

Lead the user through these, one at a time. Do not do them all in one message.

1. Revit: Manage > Dynamo. Open the `IR_Analysis.dyn` of the path above.
2. Type `set-key` in the `command` node and press Run. The user pastes the API key in the dialog.
   Never ask for the key in the chat.
3. Manage > Location: the city of the project. A new project is in the Boston area.
4. Open a Shaded 3D view, then `select` and click the buildings.
5. `svf` (free preview with the cost), then `svf run`.

Read `skills/use-infrared/references/recipes/revit-dynamo.md` for the commands, and
`revit-dynamo-pitfalls.md` when a run fails.
