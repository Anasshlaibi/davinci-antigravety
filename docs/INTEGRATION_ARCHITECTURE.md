# Integration Architecture & Technology Selection

**Date:** 2026-12-16  
**Target Hardware:** Intel Core i9-14900HX · 32 GB System RAM · NVIDIA RTX 4060 Laptop GPU (8 GB VRAM) · Windows  
**Design Principle:** Extend `davinci-antigravety` in place as a single local Python + FastAPI application—no microservices, no external database servers, no destructive rewrites, local-first with optional cloud multimodal reasoning.

---

## 1. High-Level System Architecture (10 Engines)

All 10 engines live inside `core/` and communicate through typed Pydantic models (extending `core/schemas.py`) and a per-project SQLite catalog (`projects/<slug>/media_index/catalog.sqlite`).

```mermaid
flowchart TB
    USER["Human Editor (Studio Dashboard / API)"]
    API["FastAPI Server (app/server.py)\n• Resolve Single-Worker Executor\n• Bounded Media-Analysis Pool (CPU/IO)"]

    subgraph P1 ["Phase 1: Local Footage Intelligence"]
        ING["2. Media Ingestion Engine\n(core/media_ingest.py)\n3-chunk hash • FFprobe • Dedup"]
        FIE["3. Footage Intelligence Engine\n(core/shot_analysis.py + core/footage_index.py)\nSingle-pass FFmpeg • Thumbnails • SQLite FTS5 + Embeddings"]
    end

    subgraph P2 ["Phase 2: Creative Intelligence"]
        REF["4. Reference Analysis Engine\n(core/reference_analyzer.py)\nCuts • Pacing • Beats • Color • Structure"]
        CD["1. Creative Director\n(core/director_agent.py)\nBrief → Treatment → Editorial Strategy"]
    end

    subgraph P3 ["Phase 3: Editorial Decision Making"]
        SS["6. Shot Selection Engine\n(core/shot_selector.py)\nHybrid RRF Retrieval • Multi-Factor Score • DiversityMemory"]
        ED["5. Editorial Director\n(core/editorial_director.py)\nSequence Design → Validated EditPlanSchema"]
    end

    subgraph P4 ["Phase 4: Resolve Execution & Finishing"]
        TX["7. Timeline Execution Engine\n(core/resolve_bridge.py + core/timeline_builder.py)\nBackup • Idempotent Build • Readback Verify • Optional OTIO"]
        AF["8. Audio & Finishing Engine\n(core/audio_engine.py + beat_detect.py + subtitles.py + fusion_templates.py + grade_and_render.py)"]
    end

    subgraph P56 ["Phase 5–6: Quality Control & Learning"]
        QC["9. Quality Control Engine\n(core/render_evaluator.py)\nTechnical Checks • Cut-Edge Audio/Visual Sheet • VLM Critique"]
        MEM["10. Style Learning & Memory\n(core/style_learner.py)\nClient DNA • Approvals/Rejections • Provenance"]
    end

    USER <--> API
    API --> ING --> FIE
    API --> REF --> CD
    FIE --> CD
    CD -->|"Human Approval Gate 1\n(Treatment)"| SS
    FIE --> SS --> ED
    ED -->|"Human Approval Gate 2\n(Validated EditPlan)"| TX
    TX --> AF
    AF -->|"Rendered Review Copy"| QC
    QC -->|"Human Approval Gate 3\n(Revision Plan)"| ED
    QC --> MEM
    USER -->|"Explicit Approvals / Corrections"| MEM
    MEM --> CD
    MEM --> SS
```

---

## 2. Engine Responsibilities & Typed Data Contracts

All contracts extend `core/schemas.py` compatibly (`EditPlanSchema` and `ShotSchema` remain backwards-compatible for existing `projects/*/edit-plan.json` files).

| # | Engine | Module Path (Existing / New) | Input Contract | Output Contract |
|---|---|---|---|---|
| 1 | **Creative Director** | `core/director_agent.py` *(extend)* | `CreativeBrief`, `FootageSummary`, optional `ReferenceBreakdown`, `ClientProfile` | `CreativeTreatment`, `EditorialStrategy` (with explicit assumptions & citations) |
| 2 | **Media Ingestion Engine** | `core/media_ingest.py` *(new)* | Folder path(s), allowlisted extensions, `CancellationToken` | `AssetRecord` rows in `catalog.sqlite` (`asset_id`, `f1-` hash, FFprobe metadata, VFR flag, duplicate group, error state) |
| 3 | **Footage Intelligence Engine** | `core/shot_analysis.py`, `core/footage_index.py` *(new)* | `AssetRecord` | `SegmentRecord` (source timecodes/frames, Tier-1 FFmpeg technical signals, cached thumbnails, contact sheets, optional Tier-2 semantic tags + embeddings) |
| 4 | **Reference Analysis Engine** | `core/reference_analyzer.py` *(new, Phase 2)* | User-provided reference video/images (local files only) | `ReferenceBreakdown` (shot duration histogram, cut cadence, beat alignment, color palette/contrast, abstract creative principles—zero copied assets) |
| 5 | **Editorial Director** | `core/editorial_director.py` *(new, Phase 3)* | `EditorialStrategy`, ranked `ShotCandidate` lists per narrative beat | Validated `EditPlanSchema` (extended with `asset_id`, `role`, `rationale`, `confidence`, `transitions`, `audio_events`, `graphics`) |
| 6 | **Shot Selection Engine** | `core/shot_selector.py` *(new, Phase 3)* | Narrative beat query, `FootageIndex`, `DiversityMemory` | `list[ShotCandidate]` with transparent factor breakdown (`relevance`, `usability`, `motion`, `composition`, `continuity`, `diversity_multiplier`, `duration_fit`) |
| 7 | **Timeline Execution Engine** | `core/resolve_bridge.py`, `core/timeline_builder.py` *(harden)* | Validated `EditPlanSchema` | `TimelineExecutionReport` (backup ID, checkpoint log, placed clips, post-build readback diff, optional `.otio` export) |
| 8 | **Audio & Finishing Engine** | `core/audio_engine.py`, `beat_detect.py`, `subtitles.py`, `fusion_templates.py`, `grade_and_render.py` *(preserve + test)* | `EditPlanSchema` audio/subtitle/GFX/grade/render fields | `ducked_mix.wav`, `transcript.json`, `subtitles.srt`, customized `.comp`, graded version, rendered review `.mp4` |
| 9 | **Quality Control Engine** | `core/render_evaluator.py` *(new, Phase 5)* | Rendered file + `EditPlanSchema` + `CreativeTreatment` | `RenderQCReport` (objective technical failures, cut-edge audio/visual sheet, continuity warnings, subjective VLM critique, bounded `RevisionPlan`) |
| 10 | **Style Learning & Memory** | `core/style_learner.py` *(extend, Phase 6)* | Finished Resolve timelines, `EDIT-NOTES.md`, explicit user approvals/rejections | Updated `clients/<id>/profile.json`, `history.json`, `feedback_log.jsonl` (confidence + provenance) |

---

## 3. Tiered Processing, Local vs. Cloud Boundary & Caching

### Analysis Tiers (Cost & Speed Control)

| Tier | Scope | Operations | Execution | Cost / Latency |
|---|---|---|---|---|
| **Tier 0 — Metadata & Dedup** | Every file | 3-chunk 64KB + size fingerprint (`f1-`), `ffprobe` streams/fps/VFR/rotation/duration | Local CPU (bounded pool, 4–6 workers) | ~5–20 ms/clip |
| **Tier 1 — Technical & Shots** | Every video asset | Single-pass 640px FFmpeg filtergraph (`scdet`, `signalstats`, `blackdetect`, `freezedetect`, `silencedetect`, `ebur128`, optional `vidstabdetect`), cached keyframes & contact sheets | Local CPU (bounded pool, 2–4 workers) | ~0.2–1.0 s per 10s clip |
| **Tier 2 — Semantic & Embeddings** | Representative keyframes / segments | Optional local SigLIP/CLIP embeddings (ONNX/PyTorch) + optional `faster-whisper` ASR on speech clips only + optional local/cloud VLM structured captions | Local GPU/CPU or opt-in Cloud VLM (batched contact sheets) | Local: ~50–150 ms/frame on RTX 4060; Cloud: opt-in only |
| **Tier 3 — Deep Editorial Reasoning** | Brief, treatment, candidate selection, render critique | Creative Treatment, sequence design, render critique against brief | Local Ollama (7B–14B quantized) or opt-in Cloud LLM/VLM | Only text + selected contact sheets/keyframes—never raw full videos |

### Caching & Resumability Design
- **Immutable source media:** Source directories are opened read-only; all artifacts live under `projects/<slug>/media_index/` (`catalog.sqlite`, `thumbs/<asset_id>/`, `sheets/`).
- **Content-addressed cache keys:** `(asset_id = f1-<size>-<sha256_3chunks>, stage_name, analysis_version, prompt_or_model_version)`.
- **Independent stage invalidation:** Changing a creative brief never invalidates Tier 0/1/2; changing a VLM caption prompt invalidates only Tier 2 semantic rows, never re-decoding video for Tier 0/1.
- **Resumable jobs:** Each asset's stage transitions (`pending → running → done | error`) are committed per-asset in SQLite WAL mode. Cancelling or crashing mid-batch leaves completed assets persisted; re-running skips completed assets automatically and reports `cache_hit_rate`.

---

## 4. Technology Selection (RTX 4060 8 GB / 32 GB RAM / i9-14900HX / Windows)

> **VRAM Budget Rule:** On an 8 GB RTX 4060 running Windows + DaVinci Resolve (which itself consumes **2–5 GB VRAM** when open), we must **never** keep multiple GPU models resident simultaneously. All GPU-accelerated models must load on-demand, release VRAM after batch completion, and support clean CPU fallback using the 32 GB RAM and 24-thread i9-14900HX.

| Technology | Role | Necessary? | Hardware / RAM / VRAM | Windows Compatibility | Cost | Alternatives / Notes |
|---|---|---|---|---|---|---|
| **FFmpeg / FFprobe** | Metadata, single-pass shot & technical stats, thumbnails, contact sheets, audio/loudnorm | **Required (Core)** | CPU-only, ~100–300 MB RAM/worker; optional NVDEC | Native (`winget`, already installed) | Free | None—foundation of Tier 0 & Tier 1 |
| **SQLite + FTS5 + NumPy** | Asset/segment registry, cache state, structured + full-text + cosine vector search | **Required (Core)** | <50 MB RAM for 10,000 segments (384–768d float16 vectors ≈ 15 MB) | Built into Python stdlib | Free | Avoid Qdrant/Milvus/Chroma until >100k segments |
| **OpenCV (`cv2`)** | Optional sharpness (Laplacian), optical flow/camera motion refinement, frame ops | **Optional (Already installed `4.13.0`)** | CPU, ~150 MB RAM | Native wheel (installed) | Free | FFmpeg `signalstats` + `vidstabdetect` fallback when absent |
| **PySceneDetect** | Optional enhanced content/adaptive scene detector for complex cuts | **Optional (Phase 1+)** | CPU, ~150 MB RAM | Pure Python + OpenCV | Free | FFmpeg `scdet` is default zero-dependency baseline |
| **faster-whisper** | Local speech-to-text with word timestamps (Darija/Arabic/French/English) | **Optional (Already integrated)** | `small` int8: ~1 GB RAM (CPU) or ~1.2 GB VRAM (CUDA) | Works in `.venv-iris-asr` (installed) | Free | `whisper.cpp` (faster C++ build, extra packaging burden) |
| **librosa** | Optional musical beat tracking & tempo/onset analysis | **Optional (Already supported)** | CPU, ~200 MB RAM | Native wheel | Free | Already has zero-dep `numpy_onset` fallback in `core/beat_detect.py` |
| **SigLIP / CLIP (`onnxruntime` or `open_clip`)** | Local image-text embeddings for visual search ("close-up of cinema lens") | **Optional (Phase 1/2)** | `siglip-base-patch16-384` int8 ONNX: ~400 MB RAM (CPU) or ~600 MB VRAM | `onnxruntime 1.27.0` & `torch 2.12.1+cpu` already installed | Free | Start with FTS5 + metadata; plug in ONNX SigLIP as optional Tier 2 |
| **Local LLM / VLM (Ollama)** | Local Creative Treatment, Editorial Reasoning, VLM frame inspection | **Optional (Local-first)** | 7B–8B Q4_K_M (e.g. `qwen2.5:7b` / `qwen2.5vl:7b`): **~5–6 GB VRAM** (tight if Resolve is open → run before opening Resolve or offload layers to 32 GB RAM) | Native Windows Ollama | Free | Opt-in Cloud LLM/VLM (Gemini/Claude/OpenAI) with explicit disclosure of sent contact sheets |
| **OpenTimelineIO** | Standardized `.otio` timeline export, diffing, and archival conform | **Optional (Phase 4)** | CPU, <50 MB RAM | Prebuilt Windows wheels (`pip install opentimelineio`) | Free | Keep `EditPlanSchema` primary; add `.otio` export adapter only in Phase 4 |
| **DaVinci Resolve Scripting API** | Real editable timeline creation, Fusion, Color `.drx`, Render Queue | **Required (Live Execution)** | Resolve uses 2–5 GB VRAM + 4–8 GB RAM | Native Windows (`fusionscript.dll`) | Free (Studio for some APIs) | Mock bridge for unit/CI tests; never use `pyautogui` |

---

## 5. Human Approval Gates, Safety & Resolve Protection

1. **Three Explicit Approval Gates:**
   - **Gate 1 (Treatment):** User reviews/edits the `CreativeTreatment` + visible assumptions before shot selection begins.
   - **Gate 2 (Edit Plan):** User inspects the validated `EditPlanSchema` (with source timecodes, thumbnails, rationale, and confidence) before Resolve is touched.
   - **Gate 3 (Revision Plan):** After render QC, the system proposes a timestamped `RevisionPlan` capped at a configurable max cycle count (default: 2); user approves before re-applying.
2. **Resolve Project Protection:**
   - All Resolve mutations run through `ResolveBridge.run_locked()` after full deterministic Pydantic + range validation (no LLM-generated Python or shell strings).
   - Automatic scoped `Timeline_AI_Backup_<timestamp>` before any destructive rebuild; `00_Ungraded_Backup` before `.drx` grading.
   - Post-build readback check compares Resolve's actual track items against `EditPlanSchema` and logs discrepancies to `projects/<slug>/logs/pipeline.jsonl`.
3. **Privacy & Local-Only Mode:**
   - `local_only=True` flag guarantees zero outbound HTTP requests (even Ollama is localhost-only).
   - Cloud VLM/LLM calls are strictly opt-in and log exactly which contact sheets/prompts were transmitted plus model name, version, and timestamp.

---

## 6. Licensing & Code Reuse Guardrails

| Source | License | Allowed Action | Prohibited Action |
|---|---|---|---|
| **AgentShot** (`hormuz-labs/agentshot`) | **GPL-3.0-or-later** | Study architectural ideas (single-pass FFmpeg filtergraph, `InspectionGuard`, QC checklist) and write clean-room Python code from scratch. | **DO NOT copy, translate, or adapt source code** into `davinci-antigravety` (would impose GPLv3 copyleft on our codebase). |
| **OpenFilm** (`openfilm/OpenFilm`) | **MIT** | Re-implement 3-chunk fingerprinting & hybrid RRF search; may adapt small MIT snippets if copyright/license notice is preserved. | Do not bundle Electron/Node runtime. |
| **AI Video Agent** (`NSK-394/ai-video-agent`) | **MIT** | Adapt `DiversityMemory` and reference-blueprint / plan-quality patterns in Python with MIT attribution. | Do not copy `automation/` (`pyautogui`) or replace `ResolveBridge`. |
| **MakeMyClip** (`MakeMyClip/editor`) | **MIT** | Re-implement cut-edge audio/visual review pass & uniform contact-sheet FFmpeg args in Python with attribution if ported. | Do not add Node ≥24 runtime dependency. |
| **OpenTimelineIO** | **Apache-2.0** | Install as optional Python dependency in Phase 4 (`pip install opentimelineio`). | Preserve Apache-2.0 notice if distributing bundles. |
| **davinci-resolve-mcp** | **MIT** | Study Resolve 20/21 API edge cases and readback verification patterns. | Do not couple `core/` to an external Node MCP server. |

---

## 7. Safe Resolution Plan for Phase 0 Issues (Pre-Phase 1)

Before writing Phase 1 features, resolve the 5 issues flagged in [ENGINEERING_AUDIT.md](ENGINEERING_AUDIT.md) safely:

1. **Missing `ResolveBridge.is_connected()` (`app/server.py:410`):** Add a thread-safe `is_connected() -> bool` method on `ResolveBridge` (checking `self._resolve is not None` or cached state without triggering repeated slow reconnects), and add a FastAPI `TestClient` test for `GET /api/resolve/bin-clips`.
2. **Path-containment vulnerabilities:** Add a shared `core/path_safety.py` (or helper in `core/schemas.py`) enforcing `resolve().is_relative_to(allowed_root)` for `fusion_template`, `drx_name`, and project paths, plus allowlisted extensions and non-empty existence checks for media paths.
3. **Missing subprocess timeouts:** Add explicit default `timeout` parameters to all `ffmpeg` / `ffprobe` calls in `core/audio_engine.py`, `core/beat_detect.py`, `core/director_agent.py`, and new Phase 1 modules, with clean timeout error reporting.
4. **Uncommitted change in `core/subtitles.py`:** **Do NOT overwrite or discard it.** Review the diff (which pipes `ffmpeg` f32le PCM into `faster-whisper` and uses `ensure_ascii=True` for Windows stdout safety), run `pytest tests/test_phase2.py tests/test_round2.py`, and ask the repository owner to commit or stash it cleanly before Phase 1 PRs.
5. **No live Resolve verification recorded:** Keep mocked tests clearly labeled as mocked; run the 6-step checklist in [docs/VERIFICATION.md](VERIFICATION.md) against a live Resolve session during Phase 4 and fill in the Pass/Fail table with Resolve version and OS.
