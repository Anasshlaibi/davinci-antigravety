# DaVinci Antigravity (`davinci-antigravety`)

0-token local DaVinci Resolve automation engine, client brand style learner, and FastAPI control panel.

## Architecture

- **`core/`** — JSON-driven automation modules:
  - `resolve_bridge.py`: Cross-platform DaVinci Resolve Scripting API bridge (`RESOLVE_SCRIPT_API` / `RESOLVE_SCRIPT_LIB` env overrides), `RLock` serialization, `1.5s` live-state TTL cache, and automatic `Timeline_AI_Backup`.
  - `timeline_builder.py`: Idempotent, batched (`AppendToTimeline`) timeline assembly using clip-native FPS, video-only bin filtering, and `EditPlanSchema` Pydantic validation.
  - `fusion_templates.py`: Manifest-driven (`templates/comp/*.manifest.json`) Fusion `.comp` customization that reports exact tool/input changes and fails loudly on unmatched overrides.
  - `subtitles.py`: Local `faster-whisper` word timestamps, word/phrase cues, Arabic/Darija RTL shaping, Resolve `.srt` import, and explicit `even_fallback`.
  - `audio_engine.py`: Non-destructive `ffmpeg` LUFS measurement & normalization, `sidechaincompress` music ducking on working files, and cut-point SFX placement.
  - `beat_detect.py`: Local beat detection (`librosa` or `numpy` + `ffmpeg` onset flux), `ffmpeg silencedetect`, and beat snapping.
  - `grade_and_render.py`: `.drx` PowerGrade application (with `00_Ungraded_Backup`) and render queue presets.
  - `style_learner.py`: `EDIT-NOTES.md` rule/override ingestion, bounded `history.json` with outlier-resistant median & confidence scoring, and optional local DL shot/speech scoring (`enable_dl_scoring=False` by default).
  - `project_logger.py` & `schemas.py`: Per-project JSONL audit logs (`projects/<slug>/logs/pipeline.jsonl`) and Pydantic schemas.
- **`app/`** — Dark-mode FastAPI + vanilla JS local Control Panel (`http://127.0.0.1:8765`) with background job queue (`/api/jobs/{job_id}`).
- **`clients/`** — Per-client brand profiles (`profile.json` + `history.json`).
- **`templates/`** — Reusable Fusion `.comp` templates + `.manifest.json` files and `.drx` PowerGrades.
- **`.agents/skills/`** — Focused skills (`resolve-timeline-assembly`, `resolve-look-and-gfx`, `resolve-audio-and-deliver`).

## Quickstart

```bash
pip install -r requirements.txt
python -m uvicorn app.server:app --host 127.0.0.1 --port 8765
```

### Environment Variables (Optional)

- `RESOLVE_SCRIPT_API` — Override DaVinci Resolve `Developer/Scripting` directory.
- `RESOLVE_SCRIPT_LIB` — Override `fusionscript.dll` / `libfusionscript.so` / `fusionscript.so` path.
- `RESOLVE_ASR_PYTHON` — Override Python executable used for `faster-whisper` subprocess fallback.

## Running Tests

```bash
python -m pytest tests/ -v
```

> **Note:** DaVinci Resolve cannot run in headless CI; Resolve API calls are mocked in `tests/` and live Resolve interactions are verified manually against a running Resolve instance. Source media on disk is never modified or overwritten.
