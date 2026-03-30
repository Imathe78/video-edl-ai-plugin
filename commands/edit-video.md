---
description: Edit a video — full workflow with guided onboarding
argument-hint: [path-to-video]
allowed-tools: [Read, Glob, Grep, Bash, Write, Edit, AskUserQuestion]
---

# Edit Video

The user wants to edit a video and generate an edit decision list (EDL/FCPXML).

## Arguments

$ARGUMENTS

## Instructions

Follow the onboarding flow defined in the `video-editor` skill:

1. **Working folder** — Ask where they want to work (CWD or a specific path)
2. **Video file** — If not passed as argument, ask which file to edit
3. **Folder structure** — Show the structure to be created and ask for approval
4. **Inform about output** — Explain that an EDL with straight cuts (no transitions) will be generated
5. **Type of edit** — Ask what they want to achieve (summary, highlights, thematic selection, etc.)
6. **Run workflow** — probe → transcribe → editorial analysis → cuts.json → EDL/FCPXML
7. **Show report** — Summary with cuts, durations, generated files, and import instructions

Use the plugin's Python tools:
- `python ${CLAUDE_PLUGIN_ROOT}/skills/video-editor/scripts/new_project.py`
- `python ${CLAUDE_PLUGIN_ROOT}/skills/video-editor/scripts/probe.py`
- `python ${CLAUDE_PLUGIN_ROOT}/skills/video-editor/scripts/transcribe.py`
- `python ${CLAUDE_PLUGIN_ROOT}/skills/video-editor/scripts/edl_writer.py`

Refer to the video-editor SKILL.md for editorial rules and the detailed workflow.
