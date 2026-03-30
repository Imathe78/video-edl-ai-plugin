# Video EDL AI — Claude Code Plugin

AI-assisted video editing plugin for Claude Code. Analyzes video footage, selects the best fragments, and generates EDL/FCPXML files ready to import into Premiere Pro, DaVinci Resolve, or Final Cut Pro.

## Prerequisites

- **FFmpeg** (includes ffprobe): https://ffmpeg.org/download.html
- **Python 3.8+**
- **faster-whisper**: `pip install faster-whisper`

## Installation

The plugin installs automatically when placed in:
```
~/.claude/plugins/video-edl-ai/
```

## Available Commands

| Command | Description |
|---------|-------------|
| `/edit-video` | Full workflow: onboarding, probe, transcription, cuts, EDL |
| `/new-project <name>` | Create project folder structure |
| `/probe <video>` | Extract technical metadata from a video |
| `/transcribe <video>` | Transcribe audio with SMPTE timecodes |

## Quick Start

1. Open Claude Code in any directory
2. Type: "I want to edit a video for Premiere"
3. The plugin guides you step by step: working folder, video, structure, type of edit
4. An EDL with straight cuts is generated, ready to import

## Output Formats

- **CMX 3600** (.edl) — Premiere Pro, DaVinci Resolve, Avid
- **FCPXML 1.11** (.fcpxml) — Final Cut Pro
