#!/usr/bin/env bash
# check-deps.sh — Verify that video-edl-ai plugin dependencies are installed.

EXIT_CODE=0

# FFmpeg / ffprobe
if ! command -v ffmpeg &>/dev/null; then
    echo "WARNING: ffmpeg not found. Install it from https://ffmpeg.org/download.html"
    EXIT_CODE=1
fi

if ! command -v ffprobe &>/dev/null; then
    echo "WARNING: ffprobe not found. It is included with ffmpeg."
    EXIT_CODE=1
fi

# faster-whisper (Python)
if ! python -c "import faster_whisper" &>/dev/null 2>&1; then
    echo "WARNING: faster-whisper not found. Install it with: pip install faster-whisper"
    EXIT_CODE=1
fi

if [ $EXIT_CODE -eq 0 ]; then
    echo "video-edl-ai: all dependencies OK"
fi

exit $EXIT_CODE
