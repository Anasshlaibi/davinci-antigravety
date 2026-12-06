"""Reusable Fusion .comp template parameterizer & live Resolve comp injector."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .resolve_bridge import ResolveBridge


TEMPLATES_COMP_DIR = Path(__file__).resolve().parent.parent / "templates" / "comp"


def hex_to_rgb_norm(hex_color: str) -> tuple[float, float, float]:
    """Convert #RRGGBB to normalized (r, g, b) floats in [0, 1]."""
    cleaned = hex_color.strip().lstrip("#")
    if len(cleaned) != 6:
        raise ValueError(f"Invalid hex color: {hex_color}")
    r = int(cleaned[0:2], 16) / 255.0
    g = int(cleaned[2:4], 16) / 255.0
    b = int(cleaned[4:6], 16) / 255.0
    return round(r, 4), round(g, 4), round(b, 4)


class FusionTemplateEngine:
    """Loads .comp templates, injects text/fonts/colors cleanly, and applies to live clips."""

    def __init__(self, templates_dir: Path = TEMPLATES_COMP_DIR) -> None:
        self.templates_dir = templates_dir

    def list_templates(self) -> list[dict[str, str]]:
        if not self.templates_dir.exists():
            return []
        return [
            {"name": p.name, "path": str(p)}
            for p in sorted(self.templates_dir.glob("*.comp"), key=lambda x: x.name.lower())
        ]

    @staticmethod
    def customize_comp_text(comp_source: str, overrides: dict[str, Any]) -> str:
        """Inject StyledText, Font, Style, and primary color into a Fusion .comp string."""
        text = comp_source
        title_text = overrides.get("title_text")
        font_name = overrides.get("font")
        font_style = overrides.get("font_style", "Bold")
        hex_color = overrides.get("color_hex")

        if title_text:
            safe_txt = str(title_text).replace("\\", "\\\\").replace('"', '\\"')
            text = re.sub(
                r'(StyledText\s*=\s*Input\s*\{\s*Value\s*=\s*")([^"]*)(")',
                rf'\g<1>{safe_txt}\g<3>',
                text,
                count=1,
            )

        if font_name:
            safe_font = str(font_name).replace('"', '\\"')
            text = re.sub(
                r'(Font\s*=\s*Input\s*\{\s*Value\s*=\s*")([^"]*)(")',
                rf'\g<1>{safe_font}\g<3>',
                text,
            )
            text = re.sub(
                r'(Style\s*=\s*Input\s*\{\s*Value\s*=\s*")([^"]*)(")',
                rf'\g<1>{font_style}\g<3>',
                text,
            )

        if hex_color:
            r, g, b = hex_to_rgb_norm(str(hex_color))
            text = re.sub(r'(Red1\s*=\s*Input\s*\{\s*Value\s*=\s*)[0-9.]+', rf'\g<1>{r}', text)
            text = re.sub(r'(Green1\s*=\s*Input\s*\{\s*Value\s*=\s*)[0-9.]+', rf'\g<1>{g}', text)
            text = re.sub(r'(Blue1\s*=\s*Input\s*\{\s*Value\s*=\s*)[0-9.]+', rf'\g<1>{b}', text)

        return text

    def build_customized_comp(self, template_name: str, overrides: dict[str, Any], out_path: Path) -> Path:
        src = self.templates_dir / template_name
        if not src.exists():
            raise FileNotFoundError(f"Fusion template not found: {src}")
        customized = self.customize_comp_text(src.read_text(encoding="utf-8", errors="ignore"), overrides)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(customized, encoding="utf-8")
        return out_path

    def apply_to_live_item(
        self,
        bridge: ResolveBridge,
        template_name: str,
        overrides: dict[str, Any],
        track_index: int = 1,
        item_index: int = 0,
    ) -> dict[str, Any]:
        """Load or update TextPlus inputs on a live Resolve timeline item's Fusion comp."""
        pm, proj, tl = bridge.get_project_and_timeline()
        if not tl:
            raise RuntimeError("No active timeline.")
        items = tl.GetItemListInTrack("video", track_index) or []
        if not items or item_index >= len(items):
            raise RuntimeError(f"No clip at V{track_index}[{item_index}].")

        item = items[item_index]
        comp = item.GetFusionCompByIndex(1) if item.GetFusionCompCount() > 0 else item.AddFusionComp()
        if not comp:
            raise RuntimeError(f"Failed to access Fusion comp on '{item.GetName()}'.")

        updated_tools: list[str] = []
        comp.Lock()
        try:
            tools = comp.GetToolList(False) or {}
            text_tools = [t for t in tools.values() if t.GetAttrs("TOOLS_RegID") == "TextPlus"]
            if not text_tools:
                tp = comp.AddTool("TextPlus", 1, 1)
                if tp:
                    tp.SetAttrs({"TOOLS_Name": "TitleText"})
                    text_tools = [tp]
                    mout = next((t for t in tools.values() if t.GetAttrs("TOOLS_RegID") == "MediaOut"), None)
                    min_tool = next((t for t in tools.values() if t.GetAttrs("TOOLS_RegID") == "MediaIn"), None)
                    if mout and min_tool:
                        mrg = comp.AddTool("Merge", 2, 0)
                        mrg.ConnectInput("Background", min_tool)
                        mrg.ConnectInput("Foreground", tp)
                        mout.ConnectInput("Input", mrg)

            for tp in text_tools:
                if overrides.get("title_text"):
                    tp.SetInput("StyledText", str(overrides["title_text"]))
                if overrides.get("font"):
                    tp.SetInput("Font", str(overrides["font"]))
                if overrides.get("font_style"):
                    tp.SetInput("Style", str(overrides["font_style"]))
                if overrides.get("color_hex"):
                    r, g, b = hex_to_rgb_norm(str(overrides["color_hex"]))
                    tp.SetInput("Red1", r)
                    tp.SetInput("Green1", g)
                    tp.SetInput("Blue1", b)
                updated_tools.append(tp.GetAttrs("TOOLS_Name"))
        finally:
            comp.Unlock()

        pm.SaveProject()
        return {
            "success": True,
            "clip": item.GetName(),
            "template": template_name,
            "updated_tools": updated_tools,
        }
