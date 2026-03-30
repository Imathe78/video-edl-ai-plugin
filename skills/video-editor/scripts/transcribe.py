#!/usr/bin/env python3
"""
transcribe.py — Transcribes audio/video with faster-whisper and SMPTE timecodes.

Usage:
    python transcribe.py <video_path> [output_txt_path] [--model base] [--language es]

Output per line:
    [HH:MM:SS.mmm --> HH:MM:SS.mmm] TC[HH:MM:SS:FF --> HH:MM:SS:FF] Segment text
    With --words, adds below each segment:
      W: word1[TC] word2[TC] ...   <- per-word TC for precise cuts

Note: Segment start/end TCs are calculated from the first/last word
(word_timestamps=True), which avoids accumulated drift from the VAD filter.
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile


def get_fps(video_path: str) -> float:
    """Detect video fps using ffprobe."""
    cmd = [
        "ffprobe",
        "-v", "quiet",
        "-print_format", "json",
        "-show_streams",
        "-select_streams", "v:0",
        video_path,
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        data = json.loads(result.stdout)
        streams = data.get("streams", [])
        if streams:
            r = streams[0].get("r_frame_rate", "25/1")
            if "/" in r:
                num, den = r.split("/")
                return float(num) / float(den) if float(den) != 0 else 25.0
            return float(r)
    except (FileNotFoundError, subprocess.CalledProcessError, ValueError):
        pass
    return 25.0  # fallback


def seconds_to_timestamp(seconds: float) -> str:
    """Convert seconds to HH:MM:SS.mmm"""
    total_ms = int(round(seconds * 1000))
    ms = total_ms % 1000
    total_s = total_ms // 1000
    h = total_s // 3600
    m = (total_s % 3600) // 60
    s = total_s % 60
    return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"


def seconds_to_smpte(seconds: float, fps: float) -> str:
    """Convert seconds to SMPTE timecode HH:MM:SS:FF"""
    total_frames = int(round(seconds * fps))
    fps_int = int(round(fps))
    if fps_int == 0:
        fps_int = 25

    ff = total_frames % fps_int
    total_seconds = total_frames // fps_int
    ss = total_seconds % 60
    total_minutes = total_seconds // 60
    mm = total_minutes % 60
    hh = total_minutes // 60

    return f"{hh:02d}:{mm:02d}:{ss:02d}:{ff:02d}"


def extract_audio(video_path: str, wav_path: str):
    """Extract audio to mono 16kHz WAV with ffmpeg."""
    cmd = [
        "ffmpeg",
        "-i", video_path,
        "-ac", "1",
        "-ar", "16000",
        "-vn",
        "-y",
        wav_path,
    ]
    try:
        subprocess.run(
            cmd, capture_output=True, text=True, check=True
        )
    except FileNotFoundError:
        print("Error: ffmpeg not found. Please install FFmpeg first.", file=sys.stderr)
        sys.exit(1)
    except subprocess.CalledProcessError as e:
        print(f"Error extracting audio: {e.stderr}", file=sys.stderr)
        sys.exit(1)


def transcribe(video_path: str, model_size: str = "base", language: str = None,
               show_words: bool = False) -> list:
    """Transcribe video/audio and return a list of segments.

    Uses word_timestamps=True internally so that segment start/end TCs
    come from the first/last actual word (more precise than Whisper's
    segment timestamps, which can accumulate drift with vad_filter).

    Args:
        show_words: If True, adds a "W:" line under each segment with the
                    individual word TCs (useful for choosing precise cut points).
    """
    from faster_whisper import WhisperModel

    # Detect fps for SMPTE timecodes
    fps = get_fps(video_path)
    print(f"Detected FPS: {fps:.3f}", file=sys.stderr)

    # Extract audio to temporary WAV
    temp_dir = tempfile.mkdtemp()
    wav_path = os.path.join(temp_dir, "audio.wav")

    try:
        print("Extracting audio...", file=sys.stderr)
        extract_audio(video_path, wav_path)

        # Load Whisper model
        print(f"Loading model '{model_size}' (CPU, int8)...", file=sys.stderr)
        model = WhisperModel(model_size, device="cpu", compute_type="int8")

        # Transcribe with word_timestamps=True for higher TC precision.
        # condition_on_previous_text=False prevents Whisper from conditioning
        # each segment on previous text, avoiding accumulated drift and hallucinations.
        print("Transcribing...", file=sys.stderr)
        transcribe_args = {
            "vad_filter": True,
            "word_timestamps": True,
            "condition_on_previous_text": False,
        }
        if language:
            transcribe_args["language"] = language

        segments, info = model.transcribe(wav_path, **transcribe_args)

        print(f"Detected language: {info.language} (probability: {info.language_probability:.2f})", file=sys.stderr)

        lines = []
        for segment in segments:
            # Use word timestamps when available: more precise than segment
            # timestamps (which can accumulate drift with VAD).
            words = list(segment.words) if segment.words else []
            if words:
                seg_start = words[0].start
                seg_end = words[-1].end
            else:
                seg_start = segment.start
                seg_end = segment.end

            ts_start = seconds_to_timestamp(seg_start)
            ts_end = seconds_to_timestamp(seg_end)
            tc_start = seconds_to_smpte(seg_start, fps)
            tc_end = seconds_to_smpte(seg_end, fps)
            text = segment.text.strip()

            line = f"[{ts_start} --> {ts_end}] TC[{tc_start} --> {tc_end}] {text}"
            lines.append(line)

            # Per-word TC line (optional, for precise cuts)
            if show_words and words:
                word_parts = [f"{w.word.strip()}[{seconds_to_smpte(w.start, fps)}]"
                              for w in words if w.word.strip()]
                lines.append("  W: " + " ".join(word_parts))

        return lines

    finally:
        # Always clean up temp files, even on error
        try:
            os.remove(wav_path)
            os.rmdir(temp_dir)
        except OSError:
            pass


def main():
    parser = argparse.ArgumentParser(
        description="Transcribe audio/video with faster-whisper and SMPTE timecodes."
    )
    parser.add_argument("video_path", help="Path to the video/audio file")
    parser.add_argument(
        "output_txt_path",
        nargs="?",
        default=None,
        help="Path to save the transcription (optional)",
    )
    parser.add_argument(
        "--model",
        default="base",
        choices=["tiny", "base", "small", "medium", "large-v3"],
        help="Whisper model to use (default: base)",
    )
    parser.add_argument(
        "--language",
        default=None,
        help="ISO 639-1 language code (e.g., es, en). Auto-detects if not specified.",
    )
    parser.add_argument(
        "--words",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Show per-word TC below each segment (default: on). Use --no-words to disable.",
    )
    args = parser.parse_args()

    if not os.path.isfile(args.video_path):
        print(f"Error: file not found: {args.video_path}", file=sys.stderr)
        sys.exit(1)

    lines = transcribe(args.video_path, args.model, args.language, show_words=args.words)

    # Print to stdout
    output = "\n".join(lines)
    print(output)

    # Save to file if specified
    if args.output_txt_path:
        os.makedirs(os.path.dirname(os.path.abspath(args.output_txt_path)), exist_ok=True)
        with open(args.output_txt_path, "w", encoding="utf-8") as f:
            f.write(output + "\n")
        print(f"\nTranscription saved to: {args.output_txt_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
