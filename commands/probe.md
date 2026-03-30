---
description: Extract technical metadata from a video file
argument-hint: <video> [output.json]
allowed-tools: [Bash, Read]
---

# Video Probe

Extracts technical metadata from a video file using ffprobe.

## Arguments

$ARGUMENTS

## Instructions

Run the probe script:

```bash
python ${CLAUDE_PLUGIN_ROOT}/skills/video-editor/scripts/probe.py $ARGUMENTS
```

If the user didn't provide the video path, ask for it before running.

After running, show a summary of the relevant metadata: fps, duration, resolution, codec, audio tracks.
