# Recommended Implementation Roadmap

**Date:** 2026-12-16  
**Benchmark Goal:** Ingest 100 mixed video clips + music track + brief (*"Create a 30-second premium cinematic commercial for a professional cinema camera"*), build a searchable visual index, generate a grounded Creative Treatment, select appropriate shots with rationale, build a real editable DaVinci Resolve timeline, render a review copy, inspect it for technical & editorial defects, and produce an improved revision.

---

## 1. Ranked Integration & Capability Priority Matrix

| Rank | Capability / Selective Integration | Inspired By (License) | Editorial Impact | Technical Importance | Difficulty | Perf Cost | Integration Risk | Licensing Risk | Target Phase |
|---:|---|---|---|---|---|---|---|---|---|
| **1** | **Phase 0 Safety & Bug Fixes** (`ResolveBridge.is_connected()`, path containment, subprocess timeouts, `GradeAndRenderEngine` tests) | Internal Audit | Low | **Critical** | Low | Negligible | Very Low | None | **Pre-Phase 1** |
| **2** | **3-Chunk Media Fingerprinting + FFprobe Registry + SQLite WAL Cache** | OpenFilm `media-fingerprint.mjs` (MIT), MakeMyClip `media-registry.ts` (MIT) | Medium | **Critical** | Low–Med | Very Low (~10ms/clip) | Low | Very Low (MIT / clean-room) | **Phase 1** |
| **3** | **Single-Pass 640px FFmpeg Shot & Technical Analyzer + Uniform Contact Sheets** | AgentShot `analysis.ts` (GPL-3.0, *concept only*), MakeMyClip `contact-sheet.ts` (MIT) | **High** | **Critical** | Medium | Low–Med (CPU, cached) | Low | **None if clean-room Python** *(never copy AgentShot code)* | **Phase 1** |
| **4** | **Hybrid Searchable Footage Index (SQLite FTS5 + Metadata + Optional Local ONNX Embeddings w/ RRF)** | OpenFilm `library-semantic.mjs` (MIT) | **Very High** | **Critical** | Medium | Low (<50MB RAM; ONNX opt-in) | Low | Very Low (MIT / clean-room) | **Phase 1** |
| **5** | **Staged Creative Director (Brief → Treatment → Editorial Strategy w/ Explicit Assumptions)** | Native Design (gap in all 4 repos) | **Very High** | **High** | Medium | Low (text/LLM optional) | Low | None | **Phase 2** |
| **6** | **Reference-Film Analyzer (Cuts, Pacing Distribution, Beats, Color, Abstract Principles)** | AI Video Agent `reference_analyzer.py` (MIT) | **High** | Medium | Medium | Low–Med (cached per ref) | Low | Very Low (MIT) | **Phase 2** |
| **7** | **Editorial Director + Multi-Factor Shot Selection + `DiversityMemory` + Strict EDL Validation** | AI Video Agent `diversity_manager.py` & `edit_quality_analyzer.py` (MIT) | **Very High** | **High** | Med–High | Low | Medium | Very Low (MIT) | **Phase 3** |
| **8** | **Resolve Execution Hardening (Recursive Bins, Fail-Fast Mapping, Checkpoints, Readback Verify, Live Checklist, Optional `.otio`)** | `davinci-resolve-mcp` (MIT), OpenTimelineIO (Apache-2.0) | Medium | **High** | Medium | Very Low | Medium | Very Low (MIT / Apache-2.0) | **Phase 4** |
| **9** | **Render Evaluator & Bounded Revision Loop (Single-Pass Defect QC + 60ms Cut-Edge Audio/Visual Sheet + `InspectionGuard` + Independent VLM Critique)** | MakeMyClip `review.ts` (MIT), AgentShot `checks.md` & `inspection.ts` (GPL-3.0, *concepts only*) | **Very High** | **High** | Medium | Low–Med (1–2 passes) | Low | **None if clean-room Python** | **Phase 5** |
| **10** | **Explicit Human Feedback Learning & Provenance (`clients/<id>/feedback_log.jsonl`)** | Internal `StyleLearner` upgrade | High (long-term) | Medium | Low–Med | Negligible | Low | None | **Phase 6** |

---

## 2. Recommended Stage-by-Stage Execution Sequence

### Stage 0.5 — Pre-Phase 1 Hardening *(1 small PR, ~1–2 hours)*
- **Scope:**
  - Add `ResolveBridge.is_connected()` and unit-test `GET /api/resolve/bin-clips`.
  - Add shared path-containment validation for `fusion_template`, `drx_name`, and project directories.
  - Add explicit `timeout` defaults on `ffmpeg`/`ffprobe` subprocesses.
  - Add unit tests for `core/grade_and_render.py` (currently 0% covered).
  - Leave uncommitted `core/subtitles.py` untouched until owner confirms commit/stash.
- **Gate:** All existing 26 tests + new hardening tests pass; `ruff` clean.

### Phase 1 — Footage Intelligence MVP *(Highest Technical Priority)*
- **Deliverables:**
  - `core/media_ingest.py`: recursive media discovery, `f1-` 3-chunk fingerprinting, duplicate detection, `ffprobe` Tier-0 metadata (including VFR & rotation), graceful corrupt-file recording.
  - `core/shot_analysis.py`: clean-room Python single-pass 640px FFmpeg technical analyzer (`scdet`, `signalstats`, `blackdetect`, `freezedetect`, `silencedetect`, `ebur128`) + uniform letterboxed thumbnails & contact sheets + optional OpenCV sharpness/motion + optional Tier-2 semantic hook.
  - `core/footage_index.py`: SQLite WAL `catalog.sqlite` with `analysis_version` caching, FTS5 full-text + structured filter + optional cosine embedding RRF search, progress callbacks, and cooperative cancellation.
  - `app/server.py`: separate bounded CPU/IO media-analysis executor + `POST /api/jobs/{id}/cancel` + `/api/projects/{name}/media/{ingest,search,report}`.
  - `tests/test_footage_intelligence.py`: unit + synthetic-FFmpeg multi-clip integration tests (including interruption/resume, 100% cache hit on re-run, duplicate & corrupt files).
- **Acceptance Test:** Ingest 100+ mixed clips, cancel mid-run, resume with zero reprocessing of completed clips, and search by metadata + visual/text attributes returning exact `asset_id` and `[start_sec, end_sec]`.

### Phase 2 — Creative Director & Reference-Film Intelligence
- **Deliverables:**
  - Extend `core/schemas.py` with `CreativeBriefSchema`, `CreativeTreatmentSchema`, `EditorialStrategySchema`, `ReferenceBreakdownSchema`.
  - Add `core/reference_analyzer.py` (user-supplied local reference video → pacing/cut distribution, beat sync, color/luma profile, abstract principles).
  - Upgrade `core/director_agent.py` from keyword heuristic to staged Brief → Treatment → Strategy grounded in `FootageIndex` summary, with visible assumptions and Gate 1 approval state.
- **Acceptance Test:** Same brief + 100-clip catalog yields a specific, coherent 12-part treatment traceable to real indexed footage, without touching Resolve.

### Phase 3 — Editorial Director & Shot Selection
- **Deliverables:**
  - `core/shot_selector.py`: hybrid retrieval per narrative beat, transparent multi-factor score breakdown, `DiversityMemory` cooldown/temporal-gap/frequency-decay.
  - `core/editorial_director.py`: sequence-level reasoning (opening hook, visual variety, motion continuity, climax/ending, duration fit) outputting a strictly validated `EditPlanSchema` (verifying asset existence, source range bounds, FPS conversion, no unintended overlaps, duration tolerance) + pre-render 6-dimension `QualityReport`.
- **Acceptance Test:** Generate a coherent, validated 30-second commercial `EditPlanSchema` from the 100-clip catalog with zero nonexistent/out-of-bounds source ranges.

### Phase 4 — Reliable Resolve Execution & Live Verification
- **Deliverables:**
  - Recursive bin lookup in `ResolveBridge` / `TimelineBuilder`, fail-fast missing-clip validation, per-operation checkpoint log, post-build readback verification against `EditPlanSchema`, optional `.otio` export adapter (`opentimelineio`), and completed live-Resolve run logged in `docs/VERIFICATION.md`.
- **Acceptance Test:** Build, save, close, and reopen a real Resolve timeline whose clips and source in/out ranges match the edit plan.

### Phase 5 — Render Evaluator & Controlled Revision Loop
- **Deliverables:**
  - `core/render_evaluator.py`: post-render FFprobe/FFmpeg defect check (black/frozen frames, micro-shots `<0.3s`, loudness `-14 ±1 LUFS`, peak `≤ -1 dBFS`), 60ms cut-edge audio peak check (`>-30 dB` clipped-speech detector) + before/after cut contact sheet, `InspectionGuard` frame-grid deduplication, optional independent VLM critique against brief/treatment, and bounded human-approved `RevisionPlan` (max 2 auto-cycles).
- **Acceptance Test:** Inject known defects (black frame, frozen segment, clipped cut-edge audio, loudness violation) into a test render and verify accurate timestamped detection with zero unsupported claims.

### Phase 6 — Human Feedback Learning & Memory
- **Deliverables:**
  - Extend `core/style_learner.py` with `feedback_log.jsonl` (explicit approvals, rejections, manual timeline corrections with provenance), multi-sample threshold before promoting to client DNA, and inspect/edit UI controls.

---

## 3. Awaiting Owner Approval

No application code, dependencies, models, or uncommitted files (`core/subtitles.py`) have been modified.

**Recommended next action upon your approval:** Execute **Stage 0.5 (Pre-Phase 1 Hardening)** followed immediately by **Phase 1 (Footage Intelligence MVP)**. Please confirm if you would like to proceed with Stage 0.5 + Phase 1, and let us know whether you want the uncommitted diff in `core/subtitles.py` kept as-is.
