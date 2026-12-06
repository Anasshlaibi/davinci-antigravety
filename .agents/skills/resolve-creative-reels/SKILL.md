---
name: resolve-creative-reels
description: >-
  End-to-end creative reel production, 1:1 reference poster-to-animation
  segmentation, individual multi-track motion graphics (V2-V5), 3D speaker
  rotoscoping (text-behind-person), frame-accurate speech/clap beat analysis,
  sidechain-ducked music + procedural synced SFX (A2-A3), and cinema
  before/after color grading showcases in DaVinci Resolve.
---

# DaVinci Resolve Creative Reel & Motion Engine

## Overview
Automates professional short-form reel finishing in DaVinci Resolve: inspecting trimmed timeline speech and hand-clap beats on the Edit page, converting static designer posters into multi-layered spring-animated overlays with 1:1 pixel fidelity, building individual transparent `qtrle` `.mov` hook/prize cards across tracks `V2`–`V5`, rotoscoping speakers for 3D depth typography behind the torso, generating frame-locked procedural SFX (`A2`) and clap-drop sidechain music (`A3`), and exporting 4K Before/After color grading showcases.

## Dependencies
- Requires `ffmpeg` on `PATH` and Python packages `numpy`, `Pillow` (plus optional `rembg` / `onnxruntime` for AI speaker rotoscoping).
- Connects to a running DaVinci Resolve instance via `fusionscript.dll` (`DaVinciResolveScript`).

## Quick Start
```bash
python "c:/Users/HELIOS NEO 16/Documents/ChatGPT/da/davinci-resolve-mcp/src/utils/creative_reels/cli.py" analyze-timeline-speech \
  --scratch-dir ./scratch \
  --track-index 1 \
  --output ./scratch/speech_analysis.json
```

## Utility Scripts (`src/utils/creative_reels/cli.py`)

All subcommands write structured JSON results to `--output`:
- `analyze-timeline-speech`: Slices trimmed `V1` clip audio (`LeftOffset`) and detects exact frame numbers of speech phrases, pauses, and hand-clap transients.
- `animate-poster`: Segments a designer reference poster into halo-free RGBA layers + seamless reconstructed background and renders a multi-layer spring animation (`qtrle` `.mov` + 6-frame preview sheet).
- `build-hook-cards`: Renders individual transparent `qtrle` `.mov` hook cards and banners with automatic emoji/glyph sanitization.
- `roto-speaker`: Runs AI human segmentation (`u2net`) to produce `base_*.mov` (`V1`) and alpha `person_*.mov` (`V3`) so `V2` typography sits behind the speaker's torso while keeping the face unobstructed.
- `build-sound-design`: Generates full-timeline procedural stereo SFX (`A2`) and low-pass intro → clap beat-drop sidechain-ducked BGM (`A3`).
- `build-color-showcase`: Composites 4K (`3840×2160`) Before/After `LOG` vs. `GRADED` split comparison stills.
- `assemble-and-verify`: Places individual `.mov` overlays (`V2`–`V5`) and audio tracks (`A2`–`A3`) onto the active timeline on the **Edit page** and exports a 6-panel verification contact sheet via `ExportCurrentFrameAsStill()`.

## Common Mistakes
1. **Switching to the Color page (`OpenPage("color")`) or calling `GrabStill()` during edit verification:** Never do this—always stay on `OpenPage("edit")` and use `proj.ExportCurrentFrameAsStill()`.
2. **Flattening all animations into a single overlay video:** Always render and place each graphic element as its own separate `.mov` clip on `V2`–`V5`.
3. **Leaving dark silhouette holes or missing interior outlines when animating a poster:** Always reconstruct the background from the poster's outer textured/comic columns and use morphological closing (`MaxFilter` → `MinFilter`) inside each object's polygon mask.
4. **Ending Fusion `Loader` PNG filenames with digits (`digit_6.png`):** Always spell out trailing digits (`digit_six.png`) and set `Loop = 1`.
5. **Passing emojis (`🔥`, `🎁`, `👇`) to display fonts like `Impact`:** Always sanitize via `sanitize_display_text()` so empty boxes (`□`) never appear.
