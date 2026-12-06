# Changelog

## 0.4.0 — Phase 4: Packaging, Validation, Logging & CI
- Added `pyproject.toml`, `requirements.txt`, `README.md`, and GitHub Actions CI (`.github/workflows/ci.yml`).
- Added Pydantic `EditPlanSchema` & `ShotSchema` validation in `core/schemas.py` and `TimelineBuilder.build_from_plan`.
- Added per-project structured JSONL logging (`core/project_logger.py`) and `GET /api/projects/{name}/logs`.

## 0.3.0 — Phase 3: StyleLearner Upgrades
- Added `StyleLearner.parse_edit_notes` for structured overrides and deduplicated rule extraction from `EDIT-NOTES.md`.
- Added bounded `clients/<id>/history.json` with outlier-resistant median, IQR, and confidence scoring.
- Added optional local speech/sharpness scoring (`StyleLearner.score_media_dl(..., enable_dl_scoring=False)`).

## 0.2.0 — Phase 2: Subtitles, Audio Engine & Beat Detection
- Added `SubtitleEngine` (`core/subtitles.py`) with `faster-whisper`, RTL Arabic/Darija shaping, and Resolve `.srt` import.
- Added `AudioEngine` (`core/audio_engine.py`) with `ffmpeg` LUFS normalization, `sidechaincompress` ducking, and cut-point SFX placement.
- Added `BeatDetector` (`core/beat_detect.py`) with beat/silence detection and `TimelineBuilder` beat snapping.
- Synced `.agents/skills/*/SKILL.md` with implemented modules.

## 0.1.0 — Phase 1: Reliability & Safety Fixes
- Added `.manifest.json` files for all 8 Fusion `.comp` templates and loud failure on unmatched overrides.
- Made `TimelineBuilder.build_from_plan` idempotent, batched in one `AppendToTimeline` call, clip-FPS aware, and video-only filtered.
- Added `RLock` + `1.5s` TTL cache in `ResolveBridge`, background job queue in `app/server.py`, and XSS-safe DOM updates in `app.js`.
