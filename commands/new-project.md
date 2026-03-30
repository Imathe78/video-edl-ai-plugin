---
description: Create a new video editing project folder structure
argument-hint: <project-name> [--base-dir <path>]
allowed-tools: [Bash]
---

# New Project

Creates the folder structure for a new video editing project.

## Arguments

$ARGUMENTS

## Instructions

Run the project creation script:

```bash
python ${CLAUDE_PLUGIN_ROOT}/skills/video-editor/scripts/new_project.py $ARGUMENTS
```

If the user didn't provide a project name, ask for one before running.

After creating the project, show the created structure and display paths as clickable links.
