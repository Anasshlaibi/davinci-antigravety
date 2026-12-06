---
name: resolve-look-and-gfx
description: Fusion .comp template injection (text, colors, fonts like Kufam), subtitle generation, and .drx PowerGrade color grading via core/fusion_templates.py and core/grade_and_render.py.
---

# Resolve Look & Graphics

Use `core/fusion_templates.py` and `core/grade_and_render.py` with reusable assets in `templates/comp/` and `templates/drx/`.

## Workflow
1. **Fusion `.comp` Templates (`core/fusion_templates.py`):**
   - Parameterize `TextPlus` / `StyledText`, `Font` (e.g. `Kufam`, `Bahnschrift`), and `Red1/Green1/Blue1` colors cleanly into a `.comp` template in `templates/comp/` and load onto timeline items.
   - Support Arabic/Darija/French/English subtitle tracks or `.srt` import.
2. **Color Grading (`core/grade_and_render.py`):**
   - Preserve a backup local color version (`00_Ungraded_Backup`) before applying any `.drx` PowerGrade from `templates/drx/` (e.g. `nraw_norbagama_10node_tree.drx`, `Commercial-Final.drx`, `Creamy-Daylight.drx`).
   - Stay on the `edit` page when exporting verification stills (`ExportCurrentFrameAsStill`).
