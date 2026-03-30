#!/usr/bin/env python3
"""
probe.py — Extracts technical metadata from a video file using ffprobe.

Usage:
    python probe.py <video_path> [output_json_path]

Output: JSON with full video metadata (fps, duration, codec, resolution, audio tracks, etc.)
"""

import argparse
import json
import os
import subprocess
import sys


def parse_frame_rate(r_frame_rate: str) -> float:
    """Parse r_frame_rate as a fraction (e.g., '24000/1001') or direct number."""
    if "/" in r_frame_rate:
        num, den = r_frame_rate.split("/")
        num, den = float(num), float(den)
        if den == 0:
            return 0.0
        return num / den
    return float(r_frame_rate)


def format_fps_display(fps: float) -> str:
    """Format fps for human display (e.g., 23.976, 25, 29.97)."""
    if abs(fps - round(fps)) < 0.005:
        return str(int(round(fps)))
    return f"{fps:.3f}"


def seconds_to_timecode(seconds: float) -> str:
    """Convert seconds to HH:MM:SS format."""
    total = int(seconds)
    h = total // 3600
    m = (total % 3600) // 60
    s = total % 60
    return f"{h:02d}:{m:02d}:{s:02d}"


def probe_video(video_path: str) -> dict:
    """Run ffprobe and extract structured metadata."""
    if not os.path.isfile(video_path):
        print(f"Error: file not found: {video_path}", file=sys.stderr)
        sys.exit(1)

    cmd = [
        "ffprobe",
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        video_path,
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    except FileNotFoundError:
        print("Error: ffprobe not found. Please install FFmpeg first.", file=sys.stderr)
        sys.exit(1)
    except subprocess.CalledProcessError as e:
        print(f"Error running ffprobe: {e.stderr}", file=sys.stderr)
        sys.exit(1)

    data = json.loads(result.stdout)
    streams = data.get("streams", [])
    fmt = data.get("format", {})

    # Find video stream
    video_stream = None
    for s in streams:
        if s.get("codec_type") == "video":
            video_stream = s
            break

    if not video_stream:
        print("Error: no video stream found.", file=sys.stderr)
        sys.exit(1)

    # FPS
    r_frame_rate = video_stream.get("r_frame_rate", "0/1")
    fps = parse_frame_rate(r_frame_rate)

    # Duration — ffprobe may return "N/A" if the container doesn't report it
    duration_seconds = 0.0
    for _src in (video_stream, fmt):
        try:
            v = float(_src.get("duration", "N/A"))
            if v >= 0:
                duration_seconds = v
                break
        except ValueError:
            pass

    # Resolution
    width = int(video_stream.get("width", 0))
    height = int(video_stream.get("height", 0))

    # Total frames
    total_frames = int(round(duration_seconds * fps))

    # Audio tracks
    audio_tracks = []
    for s in streams:
        if s.get("codec_type") == "audio":
            tags = s.get("tags", {})
            audio_tracks.append({
                "index": s.get("index"),
                "codec": s.get("codec_name", "unknown"),
                "channels": s.get("channels", 0),
                "sample_rate": s.get("sample_rate", "0"),
                "language": tags.get("language", "und"),
            })

    # Container tags
    container_tags = fmt.get("tags", {})

    # File size — ffprobe may return "N/A" for non-seekable inputs
    try:
        file_size_bytes = int(fmt.get("size", 0))
    except (TypeError, ValueError):
        file_size_bytes = 0

    metadata = {
        "filename": os.path.basename(video_path),
        "filepath": os.path.abspath(video_path),
        "duration_seconds": round(duration_seconds, 3),
        "duration_timecode": seconds_to_timecode(duration_seconds),
        "fps": round(fps, 6),
        "fps_display": format_fps_display(fps),
        "total_frames": total_frames,
        "width": width,
        "height": height,
        "video_codec": video_stream.get("codec_name", "unknown"),
        "pixel_format": video_stream.get("pix_fmt", "unknown"),
        "audio_tracks": audio_tracks,
        "container_format": fmt.get("format_name", "unknown"),
        "container_tags": container_tags,
        "file_size_bytes": file_size_bytes,
    }

    return metadata


def main():
    parser = argparse.ArgumentParser(
        description="Extract technical metadata from a video file using ffprobe."
    )
    parser.add_argument("video_path", help="Path to the video file")
    parser.add_argument(
        "output_json_path",
        nargs="?",
        default=None,
        help="Path to save the metadata JSON (optional)",
    )
    args = parser.parse_args()

    metadata = probe_video(args.video_path)

    # Print to stdout
    output = json.dumps(metadata, indent=2, ensure_ascii=False)
    print(output)

    # Save to file if specified
    if args.output_json_path:
        os.makedirs(os.path.dirname(os.path.abspath(args.output_json_path)), exist_ok=True)
        with open(args.output_json_path, "w", encoding="utf-8") as f:
            f.write(output + "\n")
        print(f"\nMetadata saved to: {args.output_json_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
