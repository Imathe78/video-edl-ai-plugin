# Final Report Template

Use this format for the summary shown to the user after generating files:

```
EDIT SUMMARY
============

Project: [name]
Videos processed: [N]
Source duration: [MM:SS]
Edited duration: [MM:SS]

SELECTED CUTS:

  #1  [00:02:15:10 -> 00:02:45:00]  (29s)
      Introduction: the initial impact of AI

  #2  [00:08:33:05 -> 00:09:45:20]  (1m12s)
      Concrete industry use cases

  ... etc.

GENERATED FILES:
  - EDL:    <project>/exports/<name>.edl
  - FCPXML: <project>/exports/<name>.fcpxml
  - JSON:   <project>/exports/<name>_cuts.json

IMPORT:
  Premiere/DaVinci: Import the .edl file
  Final Cut Pro:    Import the .fcpxml file
```

Notes:
- Show paths as clickable `file:///` links when possible
- Include each cut's individual duration in parentheses
- Include NLE-specific import instructions for the user's chosen editor
