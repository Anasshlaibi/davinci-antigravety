---
name: resolve-audio-and-deliver
description: Local ffmpeg LUFS loudness normalization, sidechain music ducking, cut-point SFX placement, and H.264/H.265 render queue automation via core/audio_engine.py and core/grade_and_render.py.
---

# Resolve Audio & Deliver

Never modify source media on disk; all audio processing writes working `.wav` files into `projects/<name>/audio/`.

## Exact Functions & Classes
1. **`AudioEngine` (`core/audio_engine.py`):**
   - `measure_lufs(audio_path)`: Measures integrated LUFS and true peak via `ffmpeg` `loudnorm`.
   - `normalize_lufs(input_path, output_path, target_lufs=-14.0, true_peak=-1.5)`: Writes a normalized working `.wav` (`route: "ffmpeg_working_file"`).
   - `duck_music_under_dialogue(dialogue_path, music_path, output_path, target_lufs=-14.0, music_bed_db=-16.0)`: Ducks BGM under dialogue using `ffmpeg` `sidechaincompress` + `loudnorm`.
   - `place_sfx_at_cuts(bridge, sfx_path, cut_frames, track_index=2)`: Imports an SFX file into Resolve and batches `AppendToTimeline` at V1 cut frames (`route: "resolve_api"`).
2. **`GradeAndRenderEngine` (`core/grade_and_render.py`):**
   - `queue_render(bridge, output_dir, custom_name, preset_key="reel_1080x1920_h264", start_render=False)`: Checks `IsRenderingInProgress()`, configures `SetRenderSettings` (`mp4` / `H264` or `H265`), and calls `AddRenderJob()` (plus `StartRendering` when `start_render=True`).
