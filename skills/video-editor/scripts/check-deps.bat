@echo off
REM check-deps.bat — Verify that video-edl-ai plugin dependencies are installed.

set EXIT_CODE=0

where ffmpeg >nul 2>&1
if errorlevel 1 (
    echo WARNING: ffmpeg not found. Install it from https://ffmpeg.org/download.html
    set EXIT_CODE=1
)

where ffprobe >nul 2>&1
if errorlevel 1 (
    echo WARNING: ffprobe not found. It is included with ffmpeg.
    set EXIT_CODE=1
)

python -c "import faster_whisper" >nul 2>&1
if errorlevel 1 (
    echo WARNING: faster-whisper not found. Install it with: pip install faster-whisper
    set EXIT_CODE=1
)

if %EXIT_CODE%==0 (
    echo video-edl-ai: all dependencies OK
)

exit /b %EXIT_CODE%
