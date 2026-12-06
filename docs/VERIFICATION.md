# Manual Live DaVinci Resolve Verification Checklist

Run these checks against a live DaVinci Resolve session with a test project open.
Do **not** test on client deliverables without creating a backup first.

## Pre-Flight
1. Start DaVinci Resolve and open a test project with at least 2 video clips in the `Master` bin (different FPS if available, e.g. 23.976 and 29.97).
2. Start the Control Panel:
   ```bash
   python -m uvicorn app.server:app --host 127.0.0.1 --port 8765
   ```
3. Confirm the Resolve Live Bridge Bar shows the active project and timeline.

## Manual Verification Steps

1. **Idempotent Re-Run**
   - Build a timeline from an `edit-plan.json` (`rebuild: false`).
   - Re-run the exact same plan (`rebuild: false`).
   - **Expected:** Second run returns `skipped: true`, `reason: "plan_already_applied"`, and no duplicate clips are appended.

2. **Changed Plan Guard**
   - Modify an assembly key (e.g., `pacing` or `shots`) while keeping `rebuild: false`, and run again.
   - **Expected:** Returns `success: false`, `plan_changed: true`, `reason: "plan_changed: pass rebuild"`, without mutating the timeline.

3. **Explicit Rebuild & Marker Preservation**
   - Add a manual Cyan marker at frame 120 in Resolve.
   - Re-run the changed plan with `rebuild: true`.
   - **Expected:** Only the target timeline is backed up (`Timeline_AI_Backup`), tracks are cleared and rebuilt, the old `plan_hash:*` marker is removed via `DeleteMarkerByCustomData`, the new marker is placed at offset `0`, and your manual Cyan marker at frame 120 remains intact.

4. **Manifest Customization on One Clip Per Template (8 Templates)**
   - Apply each template in `templates/comp/` (`IRIS-Sign-Flight-Editable.comp`, `Iris-Black-Friday-Editable.comp`, `Iris-Logo-Pop-Outro.comp`, and the other 5 templates) to a target clip via `apply_to_live_item` / Control Panel (`comp_path` imported via `ImportFusionComp`).
   - **Expected:** Each template updates its declared manifest fields (`title`, `subtitle`, `font`, `accent_color`, `logo_path`, `position_y`, `glow_gain`) and renders cleanly in Fusion/Edit.

5. **SRT Import (Logical UTF-8 / Arabic & Darija)**
   - Run `SubtitleEngine.generate_and_import` with dialogue audio + `script_text` (and test editing `transcript.json` with `use_existing_transcript: true`).
   - **Expected:** `subtitles.srt` imports into the Media Pool and lands on Subtitle Track `S1` (`landed: "S1 @ frame ..."`), with Arabic/Darija glyphs in clean logical order.

6. **Ducked Mix Import (`ducked_mix.wav`)**
   - Run the pipeline with `dialogue_audio` + `music_path` (and optional `sfx_path`).
   - **Expected:** Two-pass `loudnorm` produces `projects/<slug>/audio/ducked_mix.wav`, imports it onto its own audio track (`A2`), and places cut-point SFX on `A3` without modifying any source media on disk.

---

## Pass / Fail Table

| # | Check | Expected Result | Status (PASS / FAIL) | Notes / Resolve Version |
|---|-------|-----------------|----------------------|-------------------------|
| 1 | Idempotent re-run | `skipped: true`, no duplicate clips | | |
| 2 | Changed plan (`rebuild: false`) | `plan_changed: true`, no mutation | | |
| 3 | Explicit rebuild (`rebuild: true`) | Scoped backup, `plan_hash:*` replaced, user Cyan marker kept | | |
| 4 | Manifest on 1 clip per template (all 8) | `ImportFusionComp` + manifest inputs updated | | |
| 5 | SRT import (`S1`) + `transcript.json` | Lands on `S1`, logical UTF-8 Arabic/Darija | | |
| 6 | Ducked mix import (`A2`) + SFX (`A3`) | Two-pass `ducked_mix.wav` on `A2`, SFX on `A3` | | |
