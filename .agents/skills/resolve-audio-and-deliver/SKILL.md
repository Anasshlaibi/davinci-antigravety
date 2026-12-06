---
name: resolve-audio-and-deliver
description: Audio leveling, SFX cue placement, and H.264/H.265 render queue automation in DaVinci Resolve via core/grade_and_render.py and core/timeline_builder.py.
---

# Resolve Audio & Deliver

Use `core/grade_and_render.py` to queue and monitor renders cleanly.

## Workflow
1. **Audio & SFX:**
   - Keep dialogue clear (`-14` to `-16 LUFS` target), duck BGM under speech, and align SFX cues to cut/animation timestamps.
2. **Render Queue (`core/grade_and_render.py`):**
   - Configure `mp4` / `H264` (or `H265`) with explicit `TargetDir`, `CustomName`, `FormatWidth`, `FormatHeight`, `FrameRate`, `MarkIn`, and `MarkOut`.
   - Never start a render job while `IsRenderingInProgress()` is true.
   - Save project after render completion and return to the `edit` page.
