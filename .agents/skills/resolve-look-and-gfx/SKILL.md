---
name: resolve-look-and-gfx
description: Manifest-driven Fusion .comp template injection, local faster-whisper RTL/Darija/French/English subtitles, and .drx PowerGrade application via core/fusion_templates.py, core/subtitles.py, and core/grade_and_render.py.
---

# Resolve Look & Graphics

Use `core/` modules with templates in `templates/comp/` (`.comp` + `.manifest.json`) and `templates/drx/`.

## Exact Functions & Classes
1. **`FusionTemplateEngine` (`core/fusion_templates.py`):**
   - `list_templates()` / `get_manifest(template_name)`: Reads `templates/comp/<name>.manifest.json`.
   - `build_customized_comp(template_name, overrides, out_path)`: Applies `title`, `subtitle`, `font`, `font_style`, `accent_color`, `logo_path`, `position_y`, or `glow_gain` strictly to manifest-declared tools and returns a change report (raises `ValueError` if nothing matched).
   - `apply_to_live_item(bridge, template_name, overrides, track_index=1, item_index=0)`: Updates live Fusion tool inputs under `bridge.run_locked`.
2. **`SubtitleEngine` (`core/subtitles.py`):**
   - `transcribe_words(audio_path, model_size="small", language=None)`: Local `faster-whisper` word timestamps (in-process or `.venv-iris-asr`).
   - `build_cues(words, cue_mode="phrase", ...)` & `shape_rtl_text(text, language)`: Word-by-word or phrase cues with Arabic/Darija RTL shaping.
   - `generate_and_import(...)`: Writes `.srt` (or explicit `generate_srt_even_fallback` when offline) and imports into Resolve Media Pool / subtitle track (`import_srt_to_resolve`).
3. **`GradeAndRenderEngine` (`core/grade_and_render.py`):**
   - `apply_drx_grade(bridge, drx_name, track_index=1, item_indices=None, backup_version=True)`: Creates `00_Ungraded_Backup` before calling `ApplyGradeFromDRX`.
