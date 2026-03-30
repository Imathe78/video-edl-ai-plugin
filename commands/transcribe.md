---
description: Transcribe video audio with SMPTE timecodes
argument-hint: <video> [output.txt] [--model base] [--language es]
allowed-tools: [Bash, Read]
---

# Transcribe Video

Transcribes video audio using faster-whisper with per-segment and per-word SMPTE timecodes.

## Arguments

$ARGUMENTS

## Instructions

Run the transcription script:

```bash
python ${CLAUDE_PLUGIN_ROOT}/skills/video-editor/scripts/transcribe.py $ARGUMENTS
```

If the user didn't provide the video path, ask for it before running.

Available options:
- `--model`: tiny, base (default), small, medium, large-v3
- `--language`: ISO 639-1 code (e.g., es, en). Auto-detects if not specified.
- `--words` / `--no-words`: Show/hide per-word timecodes (default: on)

After running, show a summary of the transcribed content.
