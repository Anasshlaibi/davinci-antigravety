---
name: resolve-timeline-assembly
description: Idempotent, batched timeline assembly, beat-snap cutting, and timeline style learning in DaVinci Resolve using core/resolve_bridge.py, core/timeline_builder.py, core/beat_detect.py, and core/style_learner.py.
---

# Resolve Timeline Assembly

Use the `core/` modules rather than writing one-off scripts.

## Exact Functions & Classes
1. **`ResolveBridge` (`core/resolve_bridge.py`):**
   - `get_live_state(force_refresh=False)`: Cached (1.5s TTL) summary of active project, timeline, FPS/resolution, and Media Pool bins.
   - `backup_active_timeline(prefix="Timeline_AI_Backup")`: Duplicates the active timeline before edits, keeping the original active and untouched.
   - `run_locked(fn, *args, **kwargs)`: Serializes all Resolve API calls through a single `RLock`.
2. **`TimelineBuilder` (`core/timeline_builder.py`):**
   - `build_from_plan(plan, backup_first=True)`: Idempotent via `plan_hash` timeline marker (`rebuild: true` clears and rebuilds). Filters out audio-only/timeline clips when auto-generating from a bin, converts in/out frames using each clip's own `FPS`, and batches all shots into one `AppendToTimeline` call.
3. **`BeatDetector` (`core/beat_detect.py`):**
   - `detect_beats(audio_path)` and `detect_silences(audio_path)`: Local `librosa` or `numpy` + `ffmpeg` PCM beat/silence detection.
   - `snap_shots_to_beats(shots, beats_sec, tl_fps, tl_start_frame=0, max_snap_sec=0.25)`: Enabled in `build_from_plan` when `plan["snap_to_beat"]` is true and `plan["music_path"]` exists.
4. **`StyleLearner` (`core/style_learner.py`):**
   - `analyze_active_timeline()` and `merge_into_profile(client_id, metrics)`: Extracts V1 pacing, track layout, grade/Fusion counts, and audio offsets into `clients/<client_id>/profile.json`.
