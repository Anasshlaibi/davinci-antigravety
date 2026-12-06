---
name: resolve-timeline-assembly
description: Media pool ingest, rough cut, conform, and beat-synced timeline assembly in DaVinci Resolve using core/resolve_bridge.py and core/timeline_builder.py.
---

# Resolve Timeline Assembly

Use `core/resolve_bridge.py` and `core/timeline_builder.py` instead of writing one-off scripts.

## Workflow
1. **Connect & Backup First:**
   - Call `ResolveBridge.get_live_state()` to inspect active project, timeline, FPS, resolution, and tracks.
   - Always call `ResolveBridge.backup_active_timeline()` (creates `Timeline_AI_Backup_<timestamp>`) before mutating any timeline.
2. **Assemble from `edit-plan.json`:**
   - Pass a structured `edit-plan.json` (`platform`, `target_bin`, `pacing`, `shots[]`, `audio[]`) into `TimelineBuilder.build_from_plan(plan_path)`.
   - Never modify, transcode, or overwrite source camera media on disk.
   - Verify gapless `V1` placement and matching `FPS` / resolution before saving.
