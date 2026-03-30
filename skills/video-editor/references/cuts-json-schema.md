# Cuts JSON Schema (cuts.json)

```json
{
    "title": "Project title",
    "fps": 25.0,
    "drop_frame": false,
    "width": 1920,
    "height": 1080,
    "media_dir": "/absolute/path/to/media/folder",
    "cuts": [
        {
            "reel": "001",
            "source_file": "video.mp4",
            "tc_in": "00:01:23:10",
            "tc_out": "00:01:45:00",
            "track": "AA/V",
            "comment": "Fragment description"
        }
    ]
}
```

## Root object fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `title` | string | Yes | Project title (appears in the EDL header) |
| `fps` | float | Yes | Source video frame rate |
| `drop_frame` | bool | Yes | `true` for 29.97/59.94 fps, `false` otherwise |
| `width` | int | No | Width in pixels (default: 1920) |
| `height` | int | No | Height in pixels (default: 1080) |
| `media_dir` | string | No | Absolute path to media folder (for resolving relative paths in FCPXML) |
| `cuts` | array | Yes | List of cuts |

## Cut object fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `reel` | string | Yes | Reel identifier ("001", "002", etc.). Use "BL" for black/separator |
| `source_file` | string | Yes | Video filename. Use "BL" for black |
| `tc_in` | string | Yes | SMPTE in-point timecode (HH:MM:SS:FF) |
| `tc_out` | string | Yes | SMPTE out-point timecode (HH:MM:SS:FF) |
| `track` | string | No | Track: "AA/V" (video+audio1+2, default), "A1/V", "V" (video only) |
| `comment` | string | No | Description of the cut's content |

## Black separator (BL)

To insert 1 second of black between sections:

```json
{
    "reel": "BL",
    "source_file": "BL",
    "tc_in": "00:00:00:00",
    "tc_out": "00:00:01:00",
    "track": "AA/V",
    "comment": "=== SEPARATOR ==="
}
```

Note: `tc_out` for 1 second is `00:00:01:00` at 25fps (25 frames).
Adjust according to project fps.
