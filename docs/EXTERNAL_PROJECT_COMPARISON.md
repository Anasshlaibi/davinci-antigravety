# External Project Comparison & Selective Reuse Analysis

**Date:** 2026-12-16  
**Baseline:** `davinci-antigravety` (`main` @ `fbf4044`, audited in [ENGINEERING_AUDIT.md](ENGINEERING_AUDIT.md))  
**Scope:** Source-code-level evaluation of 4 primary open-source AI video editing repositories plus DaVinci Resolve MCP and OpenTimelineIO. Every claim below is verified against actual repository files, dependency manifests, and `LICENSE` files fetched on 2026-12-16.

---

## 1. Executive Comparison Matrix

| Project | Repo / Stars | Primary Stack | License | Resolve Integration | Biggest Strength | Primary Reason NOT to Adopt Wholesale |
|---|---|---|---|---|---|---|
| **AgentShot** | `hormuz-labs/agentshot` (36★) | TypeScript / Electron / Node ≥22.19 | **GPL-3.0-or-later** | None (FFmpeg + own renderer) | Single-pass FFmpeg filtergraph analysis (`scdet`, `signalstats`, `vidstabdetect`, `ebur128`, `blackdetect`, `freezedetect`, `silencedetect`), `InspectionGuard`, render QC checklist | **Copyleft GPL-3.0** (code cannot be copied without GPLv3 obligation); Electron/Node runtime; no Resolve integration |
| **OpenFilm** | `openfilm/OpenFilm` (10,830★) | JS/TS / Electron / pnpm monorepo (Node ≥22.18) | **MIT** | Plugin wrapper (`plugins/davinci-resolve/` via Resolve Studio 21.1+ MCP) | Cloud-safe 3-chunk media fingerprinting (`f1-`), hybrid keyword + `multilingual-e5-small` int8 RRF search, mature agent UX | 2,979-file Node/Electron monorepo built around its own canvas studio; overkill for a Python Resolve engine |
| **AI Video Agent** | `NSK-394/ai-video-agent` (10★) | **Python ≥3.10** (Windows-first) | **MIT** | Direct Resolve Scripting API + `pyautogui` GUI fallback | Pure Python reference-video blueprint extractor, `DiversityMemory` cooldown/decay algorithm, 6-dimension plan `QualityReport` | Fragile `pyautogui`/`pynput` GUI automation; no persistent media cache; OpenCV-only "semantic" heuristics; weaker Resolve bridge than ours |
| **MakeMyClip** | `MakeMyClip/editor` (110★) | TypeScript / Node ≥24 / FFmpeg | **MIT** | Offline interchange export (FCPXML 1.10 & XMEML) | Cut-edge audio/visual review pass (`review.ts`), uniform contact sheets, append-only `doc-op-log` + `revisioned-store` | Transcript/talking-head only; Node ≥24 runtime; no visual shot selection or live Resolve control |
| **DaVinci Resolve MCP** | `samuelgursky/davinci-resolve-mcp` (local sibling `v2.69.3`) | Node MCP + Python Resolve bridge | **MIT** | Deep live Resolve API + offline `.drt`/`.drp` tools | Proven Resolve 20/21 API edge-case handling, readback verification, timeline governance | Already exists as a separate MCP server; our in-process `ResolveBridge` is faster and simpler for Control Panel execution |
| **OpenTimelineIO** | `AcademySoftwareFoundation/OpenTimelineIO` | C++ / Python | **Apache-2.0** | Native `.otio` import/export in Resolve 18.5+ | Industry-standard timeline data model, frame-accurate `RationalTime`, diff/conform algorithms | Not needed for Phase 1; best used later (Phase 4) as an optional export/interchange adapter |

---

## 2. Repository-by-Repository Deep Dive

### 2.1 AgentShot (`https://github.com/hormuz-labs/agentshot`)

- **Project Purpose:** Local-first Electron AI video editor ("Direct your video, AgentShot edits it") with before/after visual verification, local whisper/beat/ML binaries, and MCP/remote-worker support.
- **Actual Architecture:** Electron desktop app (`src/main/*.ts`, 246 core files) orchestrating FFmpeg filtergraphs, local native C++ ML/whisper/beat builds (`scripts/build-whisper.sh`, `build-beats.sh`, `build-ml.sh`), and prompt-driven editing skills (`resources/skills/video-editing/`).
- **Verified Key Source Files:**
  - `src/main/analysis.ts`: Runs **one single FFmpeg decode at 640px** through a combined filtergraph (`scdet`, `signalstats`, `blackdetect`, `freezedetect`, `vidstabdetect`, `ebur128`, `silencedetect`) to measure shots, luma/saturation, camera shake (RMS % of frame width), camera motion speed, black/frozen ranges, and loudness/silence in one pass. Splits long shots (>8s) into sub-parts.
  - `src/main/inspection.ts`: `InspectionGuard` + `inspectionTimes()` quantizes timestamps to the actual frame grid, deduplicates frames, and blocks an agent from looping on the same 0.5s window.
  - `src/main/search.ts`: Local zero-cloud search across detected subjects/faces (`subjects.ts` COCO detections), range notes (`range-notes.ts`), and transcripts, with a synonym alias map (`closeup → face`, `presenter → person`, etc.).
  - `resources/skills/video-editing/references/checks.md`: Deterministic pre-proposal render QC table (length/streams, black frames, frozen picture, dead sound at cuts, `-14 ±1 LUFS` & `≤ -1 dBFS` peak, micro-shots `< 0.3s`, shake check, visual spot-checks at `1s`, middle, and `0.2s` after tricky cuts, plus transcript verification at speech cuts).
- **Dependencies & Compatibility:** Node `>=22.19.0`, Electron, Vite, custom native C++/shell builds (`sh scripts/build-ml.sh`). Windows support requires native build tooling; no Python core API (only `resources/py/transcribe.py`).
- **DaVinci Resolve Compatibility:** None. Renders directly via FFmpeg/native encoders.
- **License & Reuse Requirements:** **`GPL-3.0-or-later`** (`LICENSE`, `package.json`). **Hard restriction:** Do NOT copy or translate source code from AgentShot into `davinci-antigravety`. We may only study its high-level architectural concepts (single-pass FFmpeg filtergraph design, frame-grid inspection guard, render QC criteria) and implement them cleanly from scratch in Python.
- **Worth Adopting (Concepts Only, Clean-Room):**
  - Single-pass 640px FFmpeg technical analysis filtergraph (huge speedup over multi-pass decoding).
  - Frame-grid quantization & anti-loop `InspectionGuard` for VLM frame review.
  - Structured post-render QC criteria table.
- **Not Worth Adopting:** Electron shell, native C++ build pipeline, account/wallet/k8s cloud gateway, mobile bridge.
- **Integration Complexity:** Low (clean-room Python re-implementation of FFmpeg filtergraph & QC rules).

---

### 2.2 OpenFilm (`https://github.com/openfilm/OpenFilm`)

- **Project Purpose:** Open-source AI video agent platform ("turns any coding agent into a video agent") with a browser/Electron Studio editor, plugin ecosystem (40+ connectors), and local/cloud model routing.
- **Actual Architecture:** Large pnpm monorepo (2,979 files): `packages/openfilm` (format schema `openfilm.schema.json`, CLI, Studio server, color/ACES2 pipeline, local ASR/cutout, MCP server), `apps/desktop` (Electron chat/studio shell), and `plugins/` (including `plugins/davinci-resolve/`).
- **Verified Key Source Files:**
  - `packages/openfilm/src/media-fingerprint.mjs`: Fast, cloud-placeholder-safe file fingerprinting (`f1-` prefix + file size + three 64KB slices at start, middle, end). Verified 0 collisions across 32,983 videos while avoiding downloading OneDrive/iCloud stub files (`held()` checks `size > PIECE && blocks === 0`).
  - `packages/openfilm/src/library-semantic.mjs` & `library-search.mjs`: Hybrid search fusing keyword search + int8-quantized `multilingual-e5-small` embeddings via **Reciprocal Rank Fusion (RRF)**, gracefully degrading to keyword-only offline.
  - `packages/openfilm/src/cache-sweep.mjs`: Bounded cache eviction and cleanup.
  - `plugins/davinci-resolve/plugin.json` & `mcp.json`: Delegates DaVinci Resolve work to Resolve Studio 21.1+ external/MCP interface; does not implement a Python Resolve scripting engine.
- **Dependencies & Compatibility:** Node `>=22.18`, pnpm `9.15.9`, Electron, TypeScript/ESM. Cross-platform (macOS/Windows/Linux; contains Windows-specific fixes in `.changeset/windows-*.md`).
- **DaVinci Resolve Compatibility:** Indirect only (via plugin pointing to Resolve Studio 21.1+).
- **License & Reuse Requirements:** **MIT License** (`LICENSE`, Copyright (c) 2026 OpenFilm contributors). Permissive; architectural patterns and algorithms can be freely re-implemented in Python (with copyright notice preserved if any code is directly ported).
- **Worth Adopting (Patterns):**
  - 3-chunk 64KB + size fingerprinting (`f1-` style) for instant hashing of multi-GB cinema/N-RAW files without reading entire files on disk.
  - Hybrid FTS5 keyword + cosine-similarity **Reciprocal Rank Fusion (RRF)** with clean offline fallback.
  - Explicit cache-sweep / eviction policy.
- **Not Worth Adopting:** Electron Studio, web canvas renderer, ACES2 browser color engine (DaVinci Resolve already handles color science natively), 40+ SaaS connector plugins.
- **Integration Complexity:** Low (pure Python implementation of 3-chunk hashing and RRF ranking).

---

### 2.3 AI Video Agent (`https://github.com/NSK-394/ai-video-agent`)

- **Project Purpose:** Python autonomous AI video editing system that analyzes reference videos into a `blueprint.json` and recreates their pacing/beat-sync style in DaVinci Resolve.
- **Actual Architecture:** 79 files organized into `analysis/` (reference analyzer, PySceneDetect/OpenCV cuts, librosa beats, Whisper captions, OpenCV semantic heuristics, clip ranker, `DiversityMemory`, hook selector, blueprint generator), `editor/` (Resolve API controller, timeline builder, beat-sync editor, effects, `edit_quality_analyzer.py`), `automation/` (`pyautogui`/`pynput` GUI fallback), and `mcp/` (optional MCP server).
- **Verified Key Source Files:**
  - `analysis/reference_analyzer.py`: Clean 8-stage pipeline turning a reference video into a typed `Blueprint` JSON (metadata → audio extract → PySceneDetect/OpenCV cuts → librosa beats → Whisper → style classification → blueprint).
  - `analysis/semantic_classifier.py`: Lazy-imported OpenCV heuristics (`motion_speed`, `shot_scale` via Canny edge density, `tone`, `energy_level`, `color_mood`, `cinematic_score`) downscaled to 160px. *Caveat:* pure heuristic—edge density misclassifies textured wide shots as close-ups, so it must only be a Tier-1 signal, never a substitute for true semantic/VLM understanding.
  - `analysis/diversity_manager.py`: `DiversityMemory` dataclass tracking `times_used`, `last_used_slot`, and `used_windows`, computing bounded `[0.01, 1.0]` multipliers from `cooldown_slots`, `min_temporal_gap_secs`, `frequency_decay`, and `consecutive_penalty`.
  - `analysis/clip_ranker.py`: Multiplicative slot scorer combining motion, semantic affinity, diversity penalty, and hook multiplier. *Caveat:* decodes every clip in OpenCV on every run with zero caching.
  - `editor/edit_quality_analyzer.py`: 6-dimension deterministic `QualityReport` (`diversity_score`, `beat_alignment`, `pacing_consistency`, `semantic_score`, `hook_strength`, `repetition_penalty`) evaluating an edit plan prior to render.
  - `editor/resolve_api.py`: Windows-centric Resolve connector (`tasklist` check for `Resolve.exe`). Lacks our `RLock`, 1.5s TTL cache, `plan_hash` idempotency, and `Timeline_AI_Backup`.
- **Dependencies & Compatibility:** Python `>=3.10`, Windows-focused (`opencv-python`, `numpy`, `librosa`, `soundfile`, `openai-whisper`, `scenedetect[opencv]`, `ffmpeg-python`, `pyautogui`, `pynput`, `pygetwindow`, `loguru`).
- **DaVinci Resolve Compatibility:** Direct Resolve Scripting API (Windows paths hardcoded as defaults) + fragile GUI automation (`automation/`).
- **License & Reuse Requirements:** **MIT License** (`LICENSE`, Copyright (c) 2026 Nikhil). Permissive; individual algorithms/modules can be adapted with attribution.
- **Worth Adopting:**
  - `DiversityMemory` cooldown/temporal-gap/frequency-decay algorithm (Phase 3).
  - Reference-video → `ReferenceBreakdown` pipeline structure (Phase 2).
  - 6-dimension pre-render `EditPlan` quality report (Phase 3/5), extended with real post-render inspection.
- **Not Worth Adopting:** `automation/` (`pyautogui`/`pynput` GUI clicking—violates reliability/safety rules), `editor/resolve_api.py` (our `ResolveBridge` is safer and cross-platform), `openai-whisper` (our `faster-whisper` is faster and already integrated), uncached `clip_ranker.py` loop.
- **Integration Complexity:** Low (same language—Python—and MIT-licensed).

---

### 2.4 MakeMyClip (`https://github.com/MakeMyClip/editor`)

- **Project Purpose:** Local, no-API-key AI video editor for MCP clients focused on transcript editing, silence/retake removal, captions, and NLE interchange export (FCPXML / XMEML) to Final Cut Pro, DaVinci Resolve, and Premiere Pro.
- **Actual Architecture:** TypeScript CLI + MCP server + Vite browser timeline (`src/`, 140 files) built over pure FFmpeg argument builders (`src/ffmpeg/args/*`), an append-only session/op log (`src/timeline/doc-op-log.ts`, `src/storage/revisioned-store.ts`), and NLE interchange compilers (`interchange-fcpxml.ts`, `interchange-xmeml.ts`).
- **Verified Key Source Files:**
  - `src/timeline/review.ts`: Read-only **cut-edge review pass**. Measures peak audio in a `60ms` window on both sides of every hard cut (flagging cuts where peak `> -30 dB` as likely clipped speech) and extracts before/after frames around each cut into a tiled contact sheet (`320×180`, up to 12 cuts per sheet).
  - `src/ffmpeg/args/contact-sheet.ts`: Extracts letterboxed, uniform-pixel-format stills from exact `[startSec, startSec + durationSec)` windows so FFmpeg's `tile` filter never resets mid-stream on mixed-resolution footage.
  - `src/timeline/media-registry.ts`: Maps stable `MediaId`s to probed stream metadata (video/audio presence, duration, still-image flag).
  - `src/timeline/interchange-fcpxml.ts`: Generates FCPXML 1.10 (compatible with DaVinci Resolve 18+) with rational frame math.
  - `src/storage/revisioned-store.ts`: Atomic revisioned persistence with undo support.
- **Dependencies & Compatibility:** Node `>=24`, pnpm `12.16.1`, FFmpeg, `whisper.cpp`.
- **DaVinci Resolve Compatibility:** Offline FCPXML 1.10 / XMEML export only (no live Resolve scripting, Fusion, or Color API control).
- **License & Reuse Requirements:** **MIT License** (`LICENSE`, Copyright (c) 2026 MakeMyClip).
- **Worth Adopting (Patterns):**
  - Cut-edge `60ms` audio peak check (`-30 dB` threshold) + before/after cut contact sheet for Phase 5 Render Evaluator.
  - Uniform letterboxed/pixel-format contact sheet FFmpeg args for Phase 1 mixed-resolution footage.
  - Revisioned state / append-only operation log for Phase 4 recovery & undo.
- **Not Worth Adopting:** Node ≥24 runtime, transcript-only editing model, FFmpeg-only render pipeline (we render in Resolve).
- **Integration Complexity:** Low (clean Python port of FFmpeg filter args and review math).

---

### 2.5 DaVinci Resolve MCP & OpenTimelineIO

- **`samuelgursky/davinci-resolve-mcp` (MIT, local sibling `v2.69.3`):**
  - **What it offers:** Mature Resolve Scripting API knowledge base (`docs/reference/resolve_scripting_api.txt`), Resolve 20/21 API compatibility tests (`test_resolve20_api.py`, `test_resolve21_actions.py`), readback verification, and offline `.drt`/`.drp` inspection.
  - **Verdict:** Do **not** replace `core/resolve_bridge.py` or `core/timeline_builder.py` with an MCP subprocess hop; keep our fast in-process `ResolveBridge` and consult its MIT-licensed API notes/patterns when hardening Phase 4 (recursive bin lookup, readback verification, version capability checks).
- **`AcademySoftwareFoundation/OpenTimelineIO` (`Apache-2.0`):**
  - **What it offers:** Industry-standard Python/C++ editorial schema (`Timeline`, `Track`, `Clip`, `Transition`, `Marker`, `RationalTime`, `TimeRange`) with native `.otio` import/export in DaVinci Resolve 18.5+ and built-in adapters (`otio_json`, `otiod`, `otioz`) + conform/diff algorithms.
  - **Verdict:** Not needed in Phase 1–3 (would add a C++ wheel dependency prematurely). Valuable in **Phase 4 as an optional adapter** (`EditPlanSchema` ↔ `.otio`) for archival backup, structural timeline diffing, and multi-NLE export while keeping `EditPlanSchema` as our primary validated plan format.

---

## 3. Feature-by-Feature Classification vs. `davinci-antigravety`

| Feature / Capability | Current Status in `davinci-antigravety` | Classification | External Reference & Decision |
|---|---|---|---|
| Resolve connection, `RLock`, TTL cache, timeline backup | `core/resolve_bridge.py` (missing `is_connected()`) | **1. Already implemented & tested** *(fix 1 bug)* | Keep ours; stronger than `ai-video-agent/editor/resolve_api.py`. |
| Idempotent batched timeline assembly (`plan_hash`, clip FPS) | `core/timeline_builder.py` | **1. Already implemented & tested** | Keep ours; add recursive bin lookup + post-build verification in Phase 4. |
| Manifest-driven Fusion `.comp` injection | `core/fusion_templates.py` | **1. Already implemented & tested** | Unique to our repo; none of the 4 external repos have this. Keep. |
| Two-pass LUFS, sidechain ducking, cut-point SFX | `core/audio_engine.py` | **1. Already implemented & tested** | Keep ours; already strong. |
| Local `faster-whisper` ASR, script forced alignment, RTL SRT | `core/subtitles.py` | **1. Already implemented & tested** | Keep ours; faster than `ai-video-agent`'s `openai-whisper`. |
| Beat & silence detection + beat snapping | `core/beat_detect.py` | **1. Already implemented & tested** | Keep ours; add content-hash caching in Phase 1. |
| `.drx` PowerGrade + Resolve render queue | `core/grade_and_render.py` | **2. Partially implemented** *(untested)* | Keep ours; add unit tests & path containment guards. |
| Client brand profiles + bounded history median/IQR | `core/style_learner.py` | **2. Partially implemented** | Extend in Phase 6 with explicit approval/rejection/correction provenance. |
| Bulk media ingest, FFprobe registry, 3-chunk hashing, dedup | None | **3. Missing** | **4. Better in OpenFilm (`media-fingerprint.mjs`) & MakeMyClip (`media-registry.ts`)** → Implement in Python (Phase 1). |
| Single-pass FFmpeg shot detection + technical analysis | `style_learner.score_media_heuristics` (frame-0 only) | **2. Partially implemented** *(prototype)* | **4. Better in AgentShot (`analysis.ts`)** → Clean-room Python single-pass FFmpeg filtergraph (Phase 1). |
| Uniform contact sheets & cached thumbnails | None | **3. Missing** | **4. Better in MakeMyClip (`contact-sheet.ts`) & AgentShot** → Implement in Python (Phase 1). |
| Hybrid searchable footage index (SQLite FTS5 + embeddings) | None | **3. Missing** | **4. Better in OpenFilm (`library-semantic.mjs` RRF) & AgentShot (`search.ts`)** → Implement in SQLite + numpy (Phase 1). |
| Staged Creative Director (brief → treatment → strategy) | `core/director_agent.py` (keyword heuristic) | **2. Partially implemented** *(prototype)* | **3. Missing across all 4 repos** (none separate full commercial treatment from editing) → Build natively in Phase 2. |
| Reference-film analysis (cuts, pacing, beats, color, structure) | Still-image accent hex only | **2. Partially implemented** *(prototype)* | **4. Better in AI Video Agent (`reference_analyzer.py`)** → Extend with color/camera/narrative principles (Phase 2). |
| Shot selection with `DiversityMemory` & multi-factor scoring | None | **3. Missing** | **4. Better in AI Video Agent (`diversity_manager.py`, `clip_ranker.py`)** → Upgrade with non-multiplicative factor breakdown + LLM contextual selection (Phase 3). |
| Pre-render plan quality check + post-render defect/cut-edge QC | None | **3. Missing** | **4. Better in AgentShot (`checks.md`), MakeMyClip (`review.ts`), AI Video Agent (`edit_quality_analyzer.py`)** → Combine all 3 in Phase 5. |
| `pyautogui` / `pynput` GUI clicking for Resolve | None | **5. Not worth adopting** | Unsafe, brittle, breaks background/headless work. Reject. |
| Electron desktop studio / browser canvas renderer | None | **5. Not worth adopting** | Duplicates DaVinci Resolve and bloats stack. Reject. |
| Multi-tenant cloud gateway / wallet / k8s workers | None | **5. Not worth adopting** | Violates local-first, zero-microservice architecture. Reject. |
