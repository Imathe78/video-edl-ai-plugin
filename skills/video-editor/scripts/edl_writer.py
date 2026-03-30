#!/usr/bin/env python3
"""
edl_writer.py — Generates CMX 3600 EDL and FCPXML from a cuts JSON file.

Usage:
    python edl_writer.py <cuts_json> <output_base_path> [--format cmx|fcpxml|all]

The cuts_json follows this format:
{
    "title": "Project title",
    "fps": 25.0,
    "drop_frame": false,
    "width": 1920,        (optional, default 1920)
    "height": 1080,       (optional, default 1080)
    "media_dir": "/path/to/media",  (optional, for resolving relative paths)
    "cuts": [
        {
            "reel": "001",
            "source_file": "video.mp4",
            "tc_in": "00:01:23:10",
            "tc_out": "00:01:45:00",
            "comment": "Fragment description",
            "track": "AA/V"   (optional: "AA/V"=video+audio1+2 [default], "A1/V", "V"=video only)
        }
    ]
}
"""

import argparse
import json
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.dom import minidom


# --- Timecode helpers ---------------------------------------------------------


def _df_count(fps_int: int) -> int:
    """Frames to skip per minute in drop-frame (2 for 30fps, 4 for 60fps)."""
    return 2 * (fps_int // 30)


def tc_to_frames(tc: str, fps: float, drop_frame: bool = False) -> int:
    """Convert SMPTE timecode (HH:MM:SS:FF or HH:MM:SS;FF) to total frame count.

    Implements correct SMPTE drop-frame arithmetic for 29.97 and 59.94 fps.
    """
    is_drop = drop_frame or ";" in tc
    parts = tc.replace(";", ":").split(":")
    if len(parts) != 4:
        raise ValueError(f"Invalid timecode: {tc}")
    h, m, s, f = int(parts[0]), int(parts[1]), int(parts[2]), int(parts[3])
    fps_int = int(round(fps))

    if is_drop and fps_int in (30, 60):
        df = _df_count(fps_int)
        total_minutes = 60 * h + m
        return (
            fps_int * 3600 * h
            + fps_int * 60 * m
            + fps_int * s
            + f
            - df * (total_minutes - total_minutes // 10)
        )

    return ((h * 3600 + m * 60 + s) * fps_int) + f


def frames_to_tc(total_frames: int, fps: float, drop_frame: bool = False) -> str:
    """Convert frame count to SMPTE timecode (HH:MM:SS:FF).

    Implements correct SMPTE drop-frame arithmetic for 29.97 and 59.94 fps.
    """
    fps_int = int(round(fps))
    if fps_int == 0:
        fps_int = 25

    if drop_frame and fps_int in (30, 60):
        df = _df_count(fps_int)
        f_per_min_nodrop = fps_int * 60
        f_per_min_drop = fps_int * 60 - df
        f_per_10min = f_per_min_nodrop + 9 * f_per_min_drop

        blocks_10min, remainder = divmod(total_frames, f_per_10min)

        if remainder < f_per_min_nodrop:
            mm_in_block = 0
            frames_in_min = remainder
        else:
            remainder -= f_per_min_nodrop
            mm_in_block, sub = divmod(remainder, f_per_min_drop)
            mm_in_block += 1
            frames_in_min = sub + df

        total_minutes = 10 * blocks_10min + mm_in_block
        hh, mm = divmod(total_minutes, 60)
        ss, ff = divmod(frames_in_min, fps_int)
        return f"{hh:02d}:{mm:02d}:{ss:02d};{ff:02d}"

    ff = total_frames % fps_int
    total_seconds = total_frames // fps_int
    ss = total_seconds % 60
    total_minutes = total_seconds // 60
    mm = total_minutes % 60
    hh = total_minutes // 60

    return f"{hh:02d}:{mm:02d}:{ss:02d}:{ff:02d}"


def frames_to_seconds(frames: int, fps: float) -> float:
    """Convert frame count to seconds."""
    if fps == 0:
        return 0.0
    return frames / fps


def format_duration(seconds: float) -> str:
    """Format duration as MM:SS."""
    m = int(seconds // 60)
    s = int(seconds % 60)
    return f"{m:02d}:{s:02d}"


# --- CMX 3600 EDL ------------------------------------------------------------


def generate_cmx3600(data: dict) -> str:
    """Generate EDL in CMX 3600 format."""
    title = data.get("title", "Untitled")
    fps = data.get("fps", 25.0)
    drop_frame = data.get("drop_frame", False)
    cuts = data.get("cuts", [])

    fcm = "DROP FRAME" if drop_frame else "NON-DROP FRAME"

    lines = []
    lines.append(f"TITLE: {title}")
    lines.append(f"FCM: {fcm}")
    lines.append("")

    rec_offset = 0  # accumulated frames on record/timeline

    for i, cut in enumerate(cuts, start=1):
        reel = cut.get("reel", "001")
        source_file = cut.get("source_file", "UNKNOWN")
        tc_in = cut.get("tc_in", "00:00:00:00")
        tc_out = cut.get("tc_out", "00:00:00:00")
        comment = cut.get("comment", "")

        src_in_frames = tc_to_frames(tc_in, fps, drop_frame)
        src_out_frames = tc_to_frames(tc_out, fps, drop_frame)
        duration_frames = src_out_frames - src_in_frames

        rec_in = frames_to_tc(rec_offset, fps, drop_frame)
        rec_out = frames_to_tc(rec_offset + duration_frames, fps, drop_frame)

        event_num = f"{i:03d}"

        # Main event line (reel max 8 chars — CMX3600 limit)
        track = cut.get("track", "AA/V")
        lines.append(
            f"{event_num}  {reel[:8]:8s} {track:<5s} C        "
            f"{tc_in} {tc_out} {rec_in} {rec_out}"
        )
        # Clip name
        clip_name = Path(source_file).stem
        lines.append(f"* FROM CLIP NAME: {clip_name}")
        # Comment
        if comment:
            lines.append(f"* COMMENT: {comment}")
        lines.append("")

        rec_offset += duration_frames

    return "\n".join(lines)


# --- FCPXML -------------------------------------------------------------------


def resolve_asset_uri(source_file: str, base_dir: str = None, media_dir: str = None) -> str:
    """Resolve the file:// URI for a media asset.

    Priority: absolute path > media_dir from JSON > base_dir from JSON > placeholder.
    """
    p = Path(source_file)
    if p.is_absolute():
        return p.as_uri()

    for search_dir in filter(None, [media_dir, base_dir]):
        candidate = Path(search_dir) / source_file
        if candidate.is_file():
            return candidate.resolve().as_uri()

    return f"file:///REPLACE_WITH_FULL_PATH/{source_file}"


def generate_fcpxml(data: dict, base_dir: str = None) -> str:
    """Generate FCPXML version 1.11.

    Args:
        data:     Contents of the cuts JSON.
        base_dir: Directory of the cuts JSON, used for resolving relative paths.
    """
    title = data.get("title", "Untitled")
    fps = data.get("fps", 25.0)
    drop_frame = data.get("drop_frame", False)
    cuts = data.get("cuts", [])
    width = str(data.get("width", 1920))
    height = str(data.get("height", 1080))
    media_dir = data.get("media_dir")

    fps_int = int(round(fps))
    # Exact fraction timebase: 29.97 -> 1001/30000s, 25 -> 1/25s
    if abs(fps - round(fps)) > 0.01:
        timebase_num = fps_int * 1000
        timebase_den = 1001
    else:
        timebase_num = fps_int
        timebase_den = 1

    frame_duration = f"{timebase_den}/{timebase_num}s"
    tc_format = "DF" if drop_frame else "NDF"

    # Collect unique assets
    unique_sources = {}
    for cut in cuts:
        sf = cut.get("source_file", "unknown.mp4")
        if sf not in unique_sources:
            unique_sources[sf] = f"r{len(unique_sources) + 1}"

    # Build XML
    fcpxml = ET.Element("fcpxml", version="1.11")

    resources = ET.SubElement(fcpxml, "resources")

    # Format with actual resolution from JSON (or 1920x1080 default)
    ET.SubElement(resources, "format", id="r0",
                  frameDuration=frame_duration,
                  width=width, height=height)

    # Assets with resolved paths
    for source_file, asset_id in unique_sources.items():
        uri = resolve_asset_uri(source_file, base_dir, media_dir)
        ET.SubElement(resources, "asset", id=asset_id,
                      name=Path(source_file).stem,
                      src=uri,
                      format="r0")

    # Library > Event > Project > Sequence > Spine
    library = ET.SubElement(fcpxml, "library")
    event = ET.SubElement(library, "event", name=title)
    project = ET.SubElement(event, "project", name=title)

    # Calculate total duration
    total_frames = 0
    for cut in cuts:
        src_in = tc_to_frames(cut.get("tc_in", "00:00:00:00"), fps, drop_frame)
        src_out = tc_to_frames(cut.get("tc_out", "00:00:00:00"), fps, drop_frame)
        total_frames += src_out - src_in

    total_duration = f"{total_frames * timebase_den}/{timebase_num}s"

    sequence = ET.SubElement(project, "sequence",
                             format="r0",
                             duration=total_duration,
                             tcStart="0/1s",
                             tcFormat=tc_format)

    spine = ET.SubElement(sequence, "spine")

    # Asset clips
    rec_offset_frames = 0
    for cut in cuts:
        source_file = cut.get("source_file", "unknown.mp4")
        tc_in = cut.get("tc_in", "00:00:00:00")
        tc_out = cut.get("tc_out", "00:00:00:00")
        comment = cut.get("comment", "")

        asset_id = unique_sources[source_file]
        src_in_frames = tc_to_frames(tc_in, fps, drop_frame)
        src_out_frames = tc_to_frames(tc_out, fps, drop_frame)
        duration_frames = src_out_frames - src_in_frames

        clip_start = f"{src_in_frames * timebase_den}/{timebase_num}s"
        clip_duration = f"{duration_frames * timebase_den}/{timebase_num}s"
        offset = f"{rec_offset_frames * timebase_den}/{timebase_num}s"

        clip_name = Path(source_file).stem

        clip_elem = ET.SubElement(spine, "asset-clip",
                                  ref=asset_id,
                                  name=clip_name,
                                  offset=offset,
                                  start=clip_start,
                                  duration=clip_duration)

        if comment:
            note = ET.SubElement(clip_elem, "note")
            note.text = comment

        rec_offset_frames += duration_frames

    # Format XML with indentation
    rough = ET.tostring(fcpxml, encoding="unicode", xml_declaration=False)
    parsed = minidom.parseString(rough)
    pretty = parsed.toprettyxml(indent="  ", encoding=None)

    lines = pretty.split("\n")
    lines[0] = '<?xml version="1.0" encoding="UTF-8"?>'
    lines.insert(1, '<!DOCTYPE fcpxml>')

    return "\n".join(line for line in lines if line.strip())


# --- Main ---------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="Generate CMX 3600 EDL and/or FCPXML from a cuts JSON file."
    )
    parser.add_argument("cuts_json", help="Path to the cuts JSON file")
    parser.add_argument("output_base_path", help="Base path for output files (without extension)")
    parser.add_argument(
        "--format",
        default="all",
        choices=["cmx", "fcpxml", "all"],
        help="Output format (default: all)",
    )
    args = parser.parse_args()

    # Read JSON
    if not os.path.isfile(args.cuts_json):
        print(f"Error: file not found: {args.cuts_json}", file=sys.stderr)
        sys.exit(1)

    with open(args.cuts_json, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Directory of the cuts JSON, for resolving relative media paths
    cuts_base_dir = os.path.dirname(os.path.abspath(args.cuts_json))

    fps = data.get("fps", 25.0)
    drop_frame = data.get("drop_frame", False)
    cuts = data.get("cuts", [])

    if fps <= 0:
        print(f"Error: invalid fps in JSON: {fps}", file=sys.stderr)
        sys.exit(1)

    # Calculate total duration
    total_frames = 0
    for cut in cuts:
        src_in = tc_to_frames(cut.get("tc_in", "00:00:00:00"), fps, drop_frame)
        src_out = tc_to_frames(cut.get("tc_out", "00:00:00:00"), fps, drop_frame)
        total_frames += src_out - src_in

    total_seconds = frames_to_seconds(total_frames, fps)

    os.makedirs(os.path.dirname(os.path.abspath(args.output_base_path)) or ".", exist_ok=True)

    # Generate CMX 3600
    if args.format in ("cmx", "all"):
        edl_content = generate_cmx3600(data)
        edl_path = args.output_base_path + ".edl"
        with open(edl_path, "w", encoding="utf-8") as f:
            f.write(edl_content + "\n")
        print(f"=== CMX 3600 EDL ({edl_path}) ===")
        print(edl_content)
        print()

    # Generate FCPXML
    if args.format in ("fcpxml", "all"):
        fcpxml_content = generate_fcpxml(data, base_dir=cuts_base_dir)
        fcpxml_path = args.output_base_path + ".fcpxml"
        with open(fcpxml_path, "w", encoding="utf-8") as f:
            f.write(fcpxml_content + "\n")
        print(f"=== FCPXML ({fcpxml_path}) ===")
        print(fcpxml_content)
        print()

    # Summary
    print(f"--- Summary ---")
    print(f"Cuts: {len(cuts)}")
    print(f"Total duration: {format_duration(total_seconds)} ({total_seconds:.1f}s)")
    print(f"FPS: {fps}")


if __name__ == "__main__":
    main()
