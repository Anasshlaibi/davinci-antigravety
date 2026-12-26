# DAVINCI-ANTIGRAVETY — Engineering Audit & Phased Upgrade Plan (Phase 0)

**Date:** 2026-12-16  
**Repository:** `Anasshlaibi/davinci-antigravety`  
**Audited Branch / Commit:** `main` @ `fbf4044` (+ uncommitted local diff in `core/subtitles.py` piping `ffmpeg` f32le PCM into `faster-whisper`)  
**Baseline Verification:** `python -m pytest tests/ -v` (**26 passed**, 1 warning, 5.46s) | `ruff check core app tests` (**All checks passed**)

---

## 1. Executive Summary

`davinci-antigravety` (`v0.4.0`) is a clean, lightweight, local-first DaVinci Resolve automation engine with a FastAPI + vanilla JS Control Panel (`app/`), 11 focused automation modules (`core/`), 5 client brand profiles (`clients/`), and 8 manifest-driven Fusion `.comp` templates + 4 `.drx` PowerGrades (`templates/`).

Its **Resolve execution foundation** (idempotent `plan_hash` timelines, `RLock`-serialized bridge, manifest-driven Fusion injection, two-pass `ffmpeg` LUFS/ducking, `faster-whisper` subtitle alignment, and Pydantic schema entry point) is well-structured and unit-tested with mocks.

However, the system is currently a **plan executor and template runner**, not an autonomous AI film-editing system:
- It has **zero footage ingestion, media registry, shot/scene detection, thumbnailing, visual analysis, or searchable footage index**.
- `core/director_agent.py` is a **keyword-matching heuristic** (plus optional single-turn Ollama chat) that outputs a flat 8-key UI config dictionary—not a creative treatment, editorial strategy, or shot-selection engine.
- There is **no render inspection or revision loop**, **no post-build timeline verification**, **no job cancellation or progress streaming**, and **no persistent analysis cache**.
- One **live bug** was found during inspection: `app/server.py:410` calls `bridge.is_connected()`, which does not exist on `ResolveBridge` (untested endpoint).

---

## 2. Existing Architecture & Actual Data Flow

### Repository Inventory (Tracked Files: 62)

| Area | Path | Tracked Files | Role |
|---|---|---:|---|
| Core Engine | `core/` | 12 | Resolve bridge, timeline assembly, Fusion, audio, beat detect, subtitles, grade/render, style learner, director agent, schemas, logger |
| Web App / API | `app/` | 4 | FastAPI server (`server.py`), single-page Studio Dashboard (`index.html`, `app.js`, `style.css`) |
| Client DNA | `clients/` | 5 | Per-client `profile.json` (`devoteam`, `iris`, `nikon-commercial`, `parking-kufam`, `town-team`) |
| Templates | `templates/` | 20 | 8 `.comp` + 8 `.manifest.json`, 4 `.drx` PowerGrades |
| Tests | `tests/` | 6 | 26 mocked unit + FastAPI TestClient tests |
| Docs & CI | `docs/`, `.github/` | 2 | Manual live-Resolve checklist (`VERIFICATION.md`), GitHub Actions CI (`ci.yml`) |
| Workspace Data | `projects/` | 3 | Tracked seed files (`default-session`, `demo-client`); runtime logs & local projects are gitignored/untracked |
| Agent Skills | `.agents/skills/` | 3 | Local skill docs (`resolve-timeline-assembly`, `resolve-look-and-gfx`, `resolve-audio-and-deliver`) |

> **Note:** `scripts/` does not exist in the tracked repo. Local directories `archive/`, `davinci-resolve-mcp/`, `davinci-resolve-fusion-expressions/`, `.venv-iris-asr/`, `all-images/`, `iris-review/`, and `presentation_incoterms/` are gitignored or untracked local artifacts and are not part of the `davinci-antigravety` package.

### Actual End-to-End Data Flow

```mermaid
flowchart TD
    UI["Studio Dashboard (app/static/index.html + app.js)"]
    API["FastAPI Server (app/server.py)"]
    DIR["DirectorAgent (core/director_agent.py)"]
    OLLAMA["Optional Local Ollama (127.0.0.1:11434)"]
    PLAN["projects/<slug>/edit-plan.json"]
    JOBS["Single-Worker ThreadPoolExecutor (_JOBS in-memory)"]
    SCHEMA["EditPlanSchema (core/schemas.py)"]
    BEAT["BeatDetector (core/beat_detect.py)"]
    TB["TimelineBuilder (core/timeline_builder.py)"]
    SUB["SubtitleEngine (core/subtitles.py)"]
    AUD["AudioEngine (core/audio_engine.py)"]
    FUS["FusionTemplateEngine (core/fusion_templates.py)"]
    GRD["GradeAndRenderEngine (core/grade_and_render.py)"]
    BR["ResolveBridge (core/resolve_bridge.py, RLock + 1.5s TTL)"]
    DVR["DaVinci Resolve Scripting API"]
    SL["StyleLearner (core/style_learner.py)"]
    CLIENTS["clients/<id>/profile.json + history.json"]
    LOG["ProjectLogger (projects/<slug>/logs/pipeline.jsonl)"]

    UI -->|Chat + Ref Image Upload| API --> DIR
    DIR -->|Optional HTTP POST| OLLAMA
    DIR -->|suggested_config| UI

    UI -->|PUT /api/projects/{name}| API --> PLAN
    UI -->|POST /api/resolve/execute| API --> JOBS
    JOBS --> LOG
    JOBS -->|1. Assembly| SCHEMA --> BEAT --> TB --> BR --> DVR
    JOBS -->|2. Subtitles| SUB --> BR
    JOBS -->|3. Audio Mix & SFX| AUD --> BR
    JOBS -->|4. Fusion GFX| FUS --> BR
    JOBS -->|5. Grade & Render| GRD --> BR

    UI -->|POST /api/clients/{id}/learn| API --> SL --> BR
    SL --> CLIENTS
```

---

## 3. Capability Status Matrix

Strictly distinguishing verification levels per project rules:

| Capability | Implementation Location | Status | Notes |
|---|---|---|---|
| Cross-platform Resolve bridge, `RLock`, 1.5s TTL cache, `Timeline_AI_Backup` | `core/resolve_bridge.py` | **Implemented & unit-tested (mocked)** | Live Resolve execution not yet recorded in `docs/VERIFICATION.md`. |
| Idempotent batched `AppendToTimeline` assembly (`plan_hash`, `rebuild` guard, clip-native FPS, video-only filter) | `core/timeline_builder.py` | **Implemented & unit-tested (mocked)** | Uses Resolve Media Pool bins only; no local folder ingest or VFR handling. |
| Manifest-driven Fusion `.comp` parameterization & live item import | `core/fusion_templates.py`, `templates/comp/*.manifest.json` | **Implemented & unit-tested (mocked)** | All 8 templates have manifests and unit tests; live Resolve test pending. |
| Local `faster-whisper` ASR, `SequenceMatcher` script alignment, `transcript.json`, logical UTF-8 `.srt`, Resolve `S1` import | `core/subtitles.py` | **Implemented & unit-tested (mocked)** | Note: uncommitted local diff changes subprocess ASR to pipe `ffmpeg` f32le PCM and `ensure_ascii=True`. |
| Two-pass `ffmpeg` LUFS normalization, `sidechaincompress` ducking, Resolve `A2` mix + `A3` cut SFX | `core/audio_engine.py` | **Implemented & unit-tested (mocked + real `ffmpeg`)** | Works locally with `ffmpeg`; Resolve track import is mocked only. |
| Beat detection (`librosa` or `numpy` onset flux), `silencedetect`, shot beat-snapping | `core/beat_detect.py` | **Implemented & unit-tested (real `ffmpeg`)** | `librosa` is not installed in current env; runs `numpy_onset` fallback. |
| `.drx` PowerGrade application (`00_Ungraded_Backup`) & Render Queue presets | `core/grade_and_render.py` | **Implemented, NOT unit-tested or integration-tested** | Zero direct unit tests in `tests/`. |
| Client profile CRUD, `EDIT-NOTES.md` parsing, bounded `history.json` median/IQR/confidence | `core/style_learner.py` | **Implemented & unit-tested (mocked)** | Timeline analysis (`analyze_active_timeline`) is mocked only. |
| Local media sharpness + silence check (`score_media_heuristics`) | `core/style_learner.py:440-480` | **Prototype / heuristic** | Only reads frame 0 via OpenCV Laplacian variance + `ffmpeg silencedetect`. |
| Creative Director chat & reference image accent extraction | `core/director_agent.py` | **Prototype / heuristic** | Keyword matching + 16×16 median hex extraction + optional single-turn Ollama reply. |
| Pydantic plan validation (`EditPlanSchema`, `ShotSchema`) | `core/schemas.py` | **Implemented & unit-tested** | Very permissive (`extra="allow"`); does not validate overlaps, duration bounds, or source range validity. |
| FastAPI Control Panel & background job queue | `app/server.py`, `app/static/*` | **Implemented & partially tested** | `GET /api/resolve/bin-clips` is broken (`bridge.is_connected()` missing). |
| Per-project JSONL audit logging | `core/project_logger.py` | **Implemented & unit-tested** | Logs job submit/finish; does not log individual Resolve mutations or timings. |
| **Media ingestion, FFprobe metadata registry, content hashing, dedup** | — | **Proposed / not implemented** | Core deliverable of Phase 1. |
| **Shot/scene detection, thumbnails, contact sheets, technical analysis** | — | **Proposed / not implemented** | Core deliverable of Phase 1. |
| **Persistent analysis cache & searchable footage index** | — | **Proposed / not implemented** | Core deliverable of Phase 1. |
| **Staged Creative Director (brief, treatment, editorial strategy)** | — | **Proposed / not implemented** | Phase 2. |
| **Reference-film analysis (pacing, shot scale, color, structure)** | — | **Proposed / not implemented** | Phase 2. |
| **Editorial Director (candidate retrieval, multi-factor scoring, sequence design)** | — | **Proposed / not implemented** | Phase 3. |
| **Post-build Resolve timeline verification & checkpoint/recovery** | — | **Proposed / not implemented** | Phase 4. |
| **Render inspection & controlled revision loop** | — | **Proposed / not implemented** | Phase 5. |
| **Structured human feedback learning (approvals/rejections/corrections)** | — | **Proposed / not implemented** | Phase 6. |

---

## 4. Detailed Audit Findings

### 4.1 Duplicate Functionality & Dependency Gaps
- **Duplicate helpers across modules:**
  - `TimelineBuilder._format_srt_time` (`core/timeline_builder.py:292`) duplicates `format_srt_time` in `core/subtitles.py:35` (and is unused).
  - `TimelineBuilder.generate_srt` (`core/timeline_builder.py:300`) is a thin wrapper around `SubtitleEngine.generate_srt_even_fallback`.
  - `_slug` (`core/style_learner.py:23`) duplicates `_safe_slug` (`app/server.py:62`).
  - Bin lookup logic is duplicated in `ResolveBridge.list_bins` (`core/resolve_bridge.py:141`), `TimelineBuilder._find_bin` (`core/timeline_builder.py:80`), and `app/server.py:416-422`—all three only search 1 level deep under `RootFolder`.
- **Environment vs. `pyproject.toml`:**
  - Installed locally (Python `3.13.5`): `ffmpeg`, `ffprobe`, `cv2 4.13.0`, `PIL 12.2.0`, `numpy 2.4.2`, `sklearn 1.8.0`, `torch 2.12.1+cpu`, `onnxruntime 1.27.0`, `sqlite3`, `fastapi 0.141.1`, `pydantic 2.12.5`.
  - Not installed in base Python: `scenedetect`, `librosa`, `faster_whisper` (present only in `.venv-iris-asr`), `opentimelineio`.
  - `pyproject.toml` keeps core dependencies minimal (`fastapi`, `uvicorn`, `pydantic`, `numpy`), which is a strength—Phase 1 should preserve this lean core and keep heavy CV/VLM dependencies optional.

### 4.2 Performance Bottlenecks & Repeated Media Processing
1. **Zero media/analysis caching:** Every call to `BeatDetector.detect_beats`, `BeatDetector.detect_silences`, `SubtitleEngine.transcribe_words`, or `StyleLearner.score_media_heuristics` re-decodes source media from scratch.
2. **Repeated `ffmpeg` passes in `AudioEngine`:** `duck_music_under_dialogue` writes a temporary uncompressed WAV, then runs `measure_lufs` (pass 1) and `normalize_lufs` (pass 2) on it; `app/server.py:179` also runs a redundant `measure_lufs` after `normalize_lufs` in the dialogue-only branch.
3. **Single-frame heuristic in `StyleLearner.score_media_heuristics`:** Reads only frame 0 (often black/fade-in) while still decoding the entire audio stream for `silencedetect`.
4. **Blocking FastAPI request threads:** `POST /api/projects/{name}/agent/chat` calls `_try_local_ollama` synchronously (up to `0.6s + 15.0s` timeout) inside a normal route, and `POST /api/clients/{id}/learn` runs Resolve API calls synchronously on the request thread.
5. **Single-worker queue contention:** `_JOB_EXECUTOR = ThreadPoolExecutor(max_workers=1)` serializes Resolve calls (good), but also traps CPU/IO-bound tasks (FFmpeg, ASR, future media ingestion) behind the same single worker.

### 4.3 Error Handling, Logging, Recovery & Cancellation Gaps
1. **Confirmed Bug — Broken Endpoint (`app/server.py:410`):** `get_bin_clips()` calls `bridge.is_connected()`, which is not defined on `ResolveBridge`. Calling `/api/resolve/bin-clips` raises `AttributeError` (500).
2. **No job cancellation or progress reporting:** `_JOBS` only tracks `queued | running | completed | failed` with no `progress`, `stage`, `cancel_requested`, or `cancelled` state. Long-running ingestion of 100+ clips cannot be cancelled or monitored incrementally.
3. **Ephemeral job state:** `_JOBS` lives in memory only and is capped at 200 entries; a server restart loses all job history and resumability.
4. **No checkpoint/resume in `_run_execute_pipeline`:** If step 4 (`fusion`) or step 5 (`grade`) fails after step 1 (`assembly`) succeeded, the job returns a flat error string and discards partial step results.
5. **Silent exception swallowing:** `core/director_agent.py` (lines 45, 78, 102, 111, 139, 162) and `core/style_learner.py` (lines 77, 333, 469) catch broad `Exception` and silently pass/fallback without logging.
6. **Frontend polling timeout (`app/static/app.js:375`):** Polls `/api/jobs/{id}` 120 times × 750ms = 90 seconds, then silently exits the loop leaving the UI stuck on `running...`.

### 4.4 Security Risks & Unsafe Execution Paths
1. **Path Traversal / Arbitrary File Access in `app/server.py` & `core/`:**
   - `cfg["fusion_template"]` is interpolated directly into `proj_dir / f"custom_{cfg['fusion_template']}"` (`app/server.py:197`) and `self.templates_dir / template_name` (`core/fusion_templates.py:222`) without basename/containment checks.
   - `drx_name` in `GradeAndRenderEngine.apply_drx_grade` (`core/grade_and_render.py:63`) uses `self.drx_dir / drx_name` without verifying `resolve().is_relative_to(self.drx_dir.resolve())`.
   - `cfg["dialogue_audio"]`, `cfg["music_path"]`, `cfg["sfx_path"]` accept arbitrary local filesystem paths with no allowlist, extension check, or file-size guard.
2. **Inline Python `-c` subprocess in `core/subtitles.py:96-113`:** Passes arguments safely as an argv list (no shell injection), which is good, but uses an inline `-c` script string rather than a dedicated helper module.
3. **No authentication / CORS posture:** Server binds to `127.0.0.1:8765` (local-only, appropriate for desktop Resolve companion), and `app.js` avoids raw `innerHTML` interpolation (tested). Keeping localhost-only binding and adding strict path validation is essential before adding media-folder ingestion endpoints.
4. **No file-size / duration / corrupt-file caps:** Subprocess calls (`ffmpeg`, `ffprobe`) have no timeouts, so a corrupt media file or stalled decoder could hang a worker indefinitely.

### 4.5 DaVinci Resolve Integration Assumptions & Unverified Behavior
1. **Live Resolve verification not recorded:** `docs/VERIFICATION.md` defines 6 live checks, all 6 cells in the Pass/Fail table are currently blank.
2. **Shallow bin traversal:** `TimelineBuilder._find_bin` and `ResolveBridge.list_bins` only inspect direct children of `RootFolder`, missing nested bins.
3. **Frame-rate & VFR assumptions:** `TimelineBuilder.build_from_plan` converts `source_start_sec` / `source_end_sec` via `clip_source_fps(mpi, tl_fps)`. It assumes constant frame rate, ignores Resolve's non-zero clip start timecode offset (`Start` frame), and assumes `endFrame = s_end + 1` semantics across Resolve versions.
4. **Silent skip of missing clips:** `TimelineBuilder.build_from_plan` (`core/timeline_builder.py:227-228`) silently `continue`s when a shot's `clip_name`/`media_id` is not found in the target bin instead of failing validation before mutating the timeline.
5. **No post-build verification:** After `AppendToTimeline`, `TimelineBuilder` does not verify that placed clip count, durations, track indices, or source ranges match the requested plan.
6. **Version-dependent API calls not capability-checked:** `DuplicateTimeline`, `DeleteMarkerByCustomData`, `ImportFusionComp`, `ApplyGradeFromDRX`, `SetCurrentRenderMode` are called without checking Resolve version or method presence.

### 4.6 Test Coverage & Missing Integration Tests
- **Current baseline:** 26 tests across 6 files, all passing in 5.46s; `ruff` passes with 0 errors.
- **Gaps:**
  - `core/grade_and_render.py` has **0 unit tests**.
  - `GET /api/resolve/bin-clips`, `GET /api/projects/{name}/transcript`, `PUT /api/projects/{name}/transcript`, and `POST /api/resolve/backup` have **0 endpoint tests** (directly explaining why `bridge.is_connected()` broke unnoticed).
  - No integration tests for multi-clip folder ingestion, scene detection, thumbnail extraction, caching, or search.
  - No negative/corrupt-media tests or timeout/cancellation tests.
  - No live Resolve verification log recorded.

---

## 5. Prioritized Recommendations (Impact / Effort / Risk)

| Priority | Change | Impact | Effort | Risk | Target Phase |
|---:|---|---|---|---|---|
| 1 | Fix `ResolveBridge.is_connected()` bug + path-containment guards (`fusion_template`, `drx_name`, media paths) + subprocess timeouts | High | Low | Low | Pre-Phase 1 / Phase 1 |
| 2 | Build local SQLite-backed **Footage Intelligence Pipeline** (recursive ingest, FFprobe metadata, content-hash cache, shot detection, thumbnails/contact sheets, technical signals, searchable index, progress + cancellation) | Very High | Medium | Low | **Phase 1 (Next)** |
| 3 | Separate CPU/IO media-analysis executor from single-worker Resolve executor + persist job state/progress | High | Low | Low | Phase 1 |
| 4 | Upgrade `DirectorAgent` + `core/schemas.py` into staged Creative Brief → Treatment → Editorial Strategy + Reference-Film Breakdown | Very High | Medium | Low | Phase 2 |
| 5 | Add Editorial Director (candidate retrieval, transparent multi-factor scoring, sequence reasoning, strict EDL validation) | Very High | Medium | Medium | Phase 3 |
| 6 | Harden Resolve execution (recursive bin lookup, fail-fast clip validation, checkpoints, post-build timeline verification, live Resolve test run) | High | Medium | Medium | Phase 4 |
| 7 | Build Render Evaluator (FFprobe/FFmpeg defect checks + loudness + optional VLM critique) and bounded revision loop | High | Medium | Low | Phase 5 |
| 8 | Extend `StyleLearner` for explicit approval/rejection/correction records with provenance & inspectable preferences | Medium | Low-Med | Low | Phase 6 |

---

## 6. Phased Implementation Plan

### Phase 1 — Footage Intelligence MVP *(Next Recommended Phase — Smallest Safe Scope)*

**Goal:** Deliver a reliable, local-first, cached, resumable, searchable footage-intelligence pipeline that ingests 100+ varied clips without touching source media or breaking any existing `core/` or `app/` APIs.

**Reuse Strategy:**
- Keep `pyproject.toml` lean: use **stdlib `sqlite3` (with FTS5)** + **`ffprobe`/`ffmpeg`** + **`numpy`** + optional **`cv2`** (already installed locally, gracefully degraded if absent). No external DB server or heavy vector DB required.
- Reuse `ProjectLogger` (`core/project_logger.py`) for audit trails and `projects/<slug>/` workspace isolation (`projects/<slug>/media_index/` for `catalog.sqlite`, `thumbnails/`, `contact_sheets/`).
- Keep `ResolveBridge` and `TimelineBuilder` untouched except fixing `ResolveBridge.is_connected()`.

**Smallest Safe Set of New/Modified Files:**
1. `core/media_ingest.py` *(new)*:
   - Recursive discovery of supported video/audio/still files with path-traversal validation.
   - Stable `asset_id` (derived from content hash — fast partial+size hash or SHA-256) and duplicate detection.
   - `ffprobe` Tier-0 metadata extraction (size, hash, duration, avg/r frame rate, VFR detection, resolution, aspect ratio, codec, rotation, audio stream presence/channels/sample rate, time base) with subprocess timeout and graceful corrupt-file recording (`status="error"`).
2. `core/shot_analysis.py` *(new)*:
   - Tier-1 shot/segment detection: FFmpeg `select='gt(scene,threshold)'` (or optional PySceneDetect if installed) with preserved source timecodes (`start_sec`, `end_sec`, `start_frame`, `end_frame`, `source_fps`, `detection_method`, `confidence`).
   - Representative thumbnail extraction (reuse existing cached JPEGs) + contact-sheet generator (PIL/FFmpeg tile).
   - Tier-1 cheap technical signals per segment: black-frame/freeze indicators, exposure/contrast/sharpness (OpenCV if available, else FFmpeg `signalstats`), motion magnitude estimate, and audio loudness/silence/clipping indicators.
   - Optional Tier-2 semantic hook interface (structured attributes + provenance + `unknown` defaults, disabled in local-only mode).
3. `core/footage_index.py` *(new)*:
   - SQLite (`catalog.sqlite`) persistent registry + cache versioning (`analysis_version`, `file_hash`, `stage_status`) so unchanged media is never reprocessed and interrupted jobs resume cleanly.
   - Searchable query API combining structured metadata filters (aspect ratio, min/max duration, fps, sharpness, motion, audio presence, shot scale/role) + SQLite FTS5 text search + optional cosine-similarity embedding hook. Every hit returns `asset_id`, original file path, and exact source range.
   - Cooperative cancellation token + progress callback (`total`, `processed`, `cached`, `failed`, `current_file`).
4. `core/resolve_bridge.py` *(small fix)*:
   - Add `is_connected()` method so `GET /api/resolve/bin-clips` works cleanly.
5. `app/server.py` *(small additive endpoints)*:
   - Add dedicated media-analysis executor (bounded concurrency, separate from Resolve single-worker), job progress + `POST /api/jobs/{job_id}/cancel`, `POST /api/projects/{name}/media/ingest`, `GET /api/projects/{name}/media/search`, and `GET /api/projects/{name}/media/report`.
6. `tests/test_footage_intelligence.py` *(new)*:
   - Unit tests for metadata parsing, VFR/timecode conversion, stable asset IDs, cache invalidation, corrupt-file handling, and search filters.
   - Integration test generating synthetic clips via `ffmpeg` (varied resolutions, FPS, audio/silent, multi-scene, duplicate file, corrupt file), verifying ingest, resume after simulated interruption, 100% cache hit on re-run, and metadata + text search.

**Phase 1 Acceptance Criteria:**
- Ingests a folder of 100+ varied clips (including mixed FPS, silent B-roll, duplicates, and corrupt files) with bounded concurrency and progress reporting.
- Cancelling mid-run and re-running resumes from SQLite state without reprocessing already-completed clips (`cache_hit_rate` reported).
- Search returns exact `asset_id`, file path, and source `[start_sec, end_sec]` ranges.
- All existing 26 tests continue to pass untouched.

---

### Phases 2–6 (High-Level Roadmap — Deferred Until Phase 1 Passes)

- **Phase 2 — Creative Director:** Extend `core/schemas.py` with `CreativeBriefSchema`, `CreativeTreatmentSchema`, `EditorialStrategySchema`, and `ReferenceBreakdownSchema`; upgrade `core/director_agent.py` to generate grounded treatments citing real footage catalogue stats and explicit assumptions.
- **Phase 3 — Editorial Director & Shot Selection:** Add candidate retrieval from `FootageIndex`, transparent multi-factor scoring breakdown (relevance, usability, continuity, repetition penalty, duration), sequence-level reasoning, and strict `EditPlanSchema` validation (overlaps, source bounds, duration).
- **Phase 4 — Reliable Resolve Execution:** Recursive bin lookup, fail-fast media mapping, operation log/checkpoints, post-build timeline verification against the edit plan, and completed live-Resolve run recorded in `docs/VERIFICATION.md`.
- **Phase 5 — Render Evaluator & Revision Loop:** Post-render FFprobe/FFmpeg integrity & defect checks (black/freeze/flash/gaps/loudness/clipping), optional VLM critique pass, timestamped issue report distinguishing objective vs. subjective issues, and bounded human-approved revision loop.
- **Phase 6 — Human Feedback Learning:** Extend `core/style_learner.py` to record explicit approvals, rejections, and timeline corrections with provenance, require multi-sample confidence before updating client preferences, and expose inspect/edit controls in the UI.
