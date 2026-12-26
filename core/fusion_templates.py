"""Manifest-driven Fusion .comp template parameterizer & live Resolve comp injector."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .path_safety import ensure_within_dir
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


def _find_tool_span(text: str, tool_name: str) -> tuple[int, int] | None:
    """Locate the balanced-brace span (start, end) of `<tool_name> = <Type> { ... }`."""
    pat = re.compile(rf"(?m)^[ \t]*{re.escape(tool_name)}\s*=\s*[A-Za-z0-9_.]+\s*\{{")
    m = pat.search(text)
    if not m:
        return None
    brace_start = text.find("{", m.start())
    depth = 0
    in_str = False
    escape = False
    for idx in range(brace_start, len(text)):
        ch = text[idx]
        if escape:
            escape = False
            continue
        if ch == "\\" and in_str:
            escape = True
            continue
        if ch == '"':
            in_str = not in_str
            continue
        if in_str:
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return m.start(), idx + 1
    return None


def _set_or_insert_input(block: str, input_name: str, value_expr: str) -> tuple[str, bool]:
    """Replace `input_name = Input { Value = ... }` inside a single tool block, or insert into `Inputs = {`."""
    pat = re.compile(
        rf'({re.escape(input_name)}\s*=\s*Input\s*\{{\s*Value\s*=\s*)([^\n}}]+?)(\s*,?\s*\}})'
    )
    if pat.search(block):
        updated = pat.sub(rf"\g<1>{value_expr}\g<3>", block, count=1)
        return updated, True

    inp_m = re.search(r"(Inputs\s*=\s*\{)", block)
    if inp_m:
        insert_pos = inp_m.end()
        insertion = f"\n\t\t\t\t{input_name} = Input {{ Value = {value_expr}, }},"
        return block[:insert_pos] + insertion + block[insert_pos:], True
    return block, False


class FusionTemplateEngine:
    """Loads .comp templates + .manifest.json files, injects declared fields, and reports changes."""

    def __init__(self, templates_dir: Path = TEMPLATES_COMP_DIR) -> None:
        self.templates_dir = templates_dir

    def list_templates(self) -> list[dict[str, Any]]:
        if not self.templates_dir.exists():
            return []
        out: list[dict[str, Any]] = []
        for p in sorted(self.templates_dir.glob("*.comp"), key=lambda x: x.name.lower()):
            manifest_path = self.manifest_path_for(p.name)
            manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else None
            out.append({
                "name": p.name,
                "path": str(p),
                "has_manifest": manifest is not None,
                "has_text": manifest.get("has_text", True) if manifest else True,
                "fields": list((manifest or {}).get("fields", {}).keys()),
                "description": (manifest or {}).get("description", ""),
            })
        return out

    def manifest_path_for(self, template_name: str) -> Path:
        safe_tpl = ensure_within_dir(self.templates_dir, template_name)
        return self.templates_dir / f"{safe_tpl.stem}.manifest.json"

    def get_manifest(self, template_name: str) -> dict[str, Any]:
        mp = self.manifest_path_for(template_name)
        if not mp.exists():
            raise FileNotFoundError(f"Template manifest missing for '{template_name}': {mp}")
        return json.loads(mp.read_text(encoding="utf-8"))

    @staticmethod
    def _normalize_overrides(overrides: dict[str, Any]) -> dict[str, Any]:
        """Accept both UI keys (title_text, color_hex) and manifest keys (title, accent_color)."""
        norm: dict[str, Any] = {}
        alias = {
            "title_text": "title",
            "title": "title",
            "subtitle_text": "subtitle",
            "subtitle": "subtitle",
            "font": "font",
            "font_style": "font_style",
            "color_hex": "accent_color",
            "accent_color": "accent_color",
            "logo_path": "logo_path",
            "position_y": "position_y",
            "glow_gain": "glow_gain",
        }
        for k, v in (overrides or {}).items():
            if v is None or v == "":
                continue
            target_k = alias.get(k, k)
            norm[target_k] = v
        return norm

    @classmethod
    def apply_manifest(
        cls,
        comp_source: str,
        manifest: dict[str, Any],
        overrides: dict[str, Any],
    ) -> dict[str, Any]:
        """Apply overrides strictly through the template manifest and return a detailed change report."""
        norm = cls._normalize_overrides(overrides)
        fields_spec: dict[str, list[dict[str, str]]] = manifest.get("fields", {})
        if not fields_spec:
            raise ValueError(f"Manifest for '{manifest.get('template', 'unknown')}' declares 0 editable fields.")

        text = comp_source
        changed: list[dict[str, str]] = []
        skipped: list[dict[str, str]] = []
        warnings: list[str] = []

        for field_name, val in norm.items():
            targets = fields_spec.get(field_name)
            if not targets:
                skipped.append({"field": field_name, "reason": "not_declared_in_manifest"})
                warnings.append(f"Field '{field_name}' is not supported by {manifest.get('template')}.")
                continue

            for target in targets:
                tool_name = target["tool"]
                inp_name = target["input"]
                ftype = target["type"]
                span = _find_tool_span(text, tool_name)
                if not span:
                    skipped.append({"field": field_name, "tool": tool_name, "reason": "tool_not_found"})
                    warnings.append(f"Tool '{tool_name}' declared in manifest was not found in comp.")
                    continue

                block = text[span[0] : span[1]]
                applied = False

                if ftype == "string":
                    safe = str(val).replace("\\", "\\\\").replace('"', '\\"')
                    block, applied = _set_or_insert_input(block, inp_name, f'"{safe}"')
                elif ftype == "number":
                    block, applied = _set_or_insert_input(block, inp_name, f"{float(val)}")
                elif ftype == "rgb_top_left":
                    r, g, b = hex_to_rgb_norm(str(val))
                    block, ok_r = _set_or_insert_input(block, f"{inp_name}Red", str(r))
                    block, ok_g = _set_or_insert_input(block, f"{inp_name}Green", str(g))
                    block, ok_b = _set_or_insert_input(block, f"{inp_name}Blue", str(b))
                    applied = ok_r and ok_g and ok_b
                elif ftype == "rgb_1":
                    r, g, b = hex_to_rgb_norm(str(val))
                    block, ok_r = _set_or_insert_input(block, "Red1", str(r))
                    block, ok_g = _set_or_insert_input(block, "Green1", str(g))
                    block, ok_b = _set_or_insert_input(block, "Blue1", str(b))
                    applied = ok_r and ok_g and ok_b
                elif ftype == "clip_filename":
                    safe_path = str(val).replace("\\", "\\\\").replace('"', '\\"')
                    pat = re.compile(r'(Filename\s*=\s*")([^"]*)(")')
                    if pat.search(block):
                        block = pat.sub(rf'\g<1>{safe_path}\g<3>', block, count=1)
                        applied = True
                elif ftype == "point_y":
                    pat = re.compile(
                        rf'({re.escape(inp_name)}\s*=\s*Input\s*\{{\s*Value\s*=\s*\{{\s*)([0-9.+-]+)(\s*,\s*)([0-9.+-]+)(\s*\}})'
                    )
                    if pat.search(block):
                        block = pat.sub(rf"\g<1>\g<2>\g<3>{float(val)}\g<5>", block, count=1)
                        applied = True

                if applied:
                    text = text[: span[0]] + block + text[span[1] :]
                    changed.append({"field": field_name, "tool": tool_name, "input": inp_name})
                else:
                    skipped.append({"field": field_name, "tool": tool_name, "reason": "input_not_updated"})

        if norm and not changed:
            raise ValueError(
                f"No fields matched in '{manifest.get('template', 'comp')}' for overrides {list(norm.keys())}. "
                f"Skipped: {skipped}"
            )

        return {
            "comp_text": text,
            "changed": changed,
            "changed_count": len(changed),
            "skipped": skipped,
            "warnings": warnings,
        }

    def build_customized_comp(self, template_name: str, overrides: dict[str, Any], out_path: Path) -> dict[str, Any]:
        src = ensure_within_dir(self.templates_dir, template_name)
        if not src.exists():
            raise FileNotFoundError(f"Fusion template not found: {src}")
        manifest = self.get_manifest(template_name)
        report = self.apply_manifest(
            src.read_text(encoding="utf-8", errors="ignore"),
            manifest,
            overrides,
        )
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(report["comp_text"], encoding="utf-8")
        return {
            "output_path": str(out_path),
            "template": template_name,
            "changed_count": report["changed_count"],
            "changed": report["changed"],
            "skipped": report["skipped"],
            "warnings": report["warnings"],
        }

    def apply_to_live_item(
        self,
        bridge: ResolveBridge,
        template_name: str,
        overrides: dict[str, Any],
        track_index: int = 1,
        item_index: int = 0,
        clip_name: str | None = None,
        comp_path: Path | None = None,
    ) -> dict[str, Any]:
        """Import a customized .comp and/or update manifest-targeted inputs on a live Resolve item."""
        manifest = self.get_manifest(template_name)
        norm = self._normalize_overrides(overrides)

        def _run() -> dict[str, Any]:
            pm, proj, tl = bridge.get_project_and_timeline()
            if not tl:
                raise RuntimeError("No active timeline.")
            items = tl.GetItemListInTrack("video", track_index) or []
            if clip_name:
                matches = [it for it in items if it.GetName() == clip_name]
                if not matches:
                    raise RuntimeError(f"Clip '{clip_name}' not found on V{track_index}.")
                item = matches[0]
            else:
                if not items or item_index < 0 or item_index >= len(items):
                    raise RuntimeError(f"No clip at V{track_index}[{item_index}].")
                item = items[item_index]

            imported_comp = False
            if comp_path is not None:
                if not comp_path.exists():
                    raise FileNotFoundError(f"Customized .comp not found: {comp_path}")
                comp = item.ImportFusionComp(str(comp_path))
                imported_comp = bool(comp)
            else:
                comp = item.GetFusionCompByIndex(1) if item.GetFusionCompCount() > 0 else item.AddFusionComp()

            if not comp:
                raise RuntimeError(f"Failed to access Fusion comp on '{item.GetName()}'.")

            updated_tools: list[dict[str, str]] = []
            comp.Lock()
            try:
                tools = {t.GetAttrs("TOOLS_Name"): t for t in (comp.GetToolList(False) or {}).values()}
                for field_name, val in norm.items():
                    for target in manifest.get("fields", {}).get(field_name, []):
                        tool = tools.get(target["tool"])
                        if not tool:
                            continue
                        ftype = target["type"]
                        inp = target["input"]
                        if ftype == "string":
                            tool.SetInput(inp, str(val))
                        elif ftype == "number":
                            tool.SetInput(inp, float(val))
                        elif ftype == "rgb_top_left":
                            r, g, b = hex_to_rgb_norm(str(val))
                            tool.SetInput(f"{inp}Red", r)
                            tool.SetInput(f"{inp}Green", g)
                            tool.SetInput(f"{inp}Blue", b)
                        elif ftype == "rgb_1":
                            r, g, b = hex_to_rgb_norm(str(val))
                            tool.SetInput("Red1", r)
                            tool.SetInput("Green1", g)
                            tool.SetInput("Blue1", b)
                        elif ftype == "clip_filename":
                            tool.SetInput(inp, str(val))
                        elif ftype == "point_y":
                            cur = tool.GetInput(inp) if hasattr(tool, "GetInput") else None
                            x_val = 0.5
                            if isinstance(cur, dict) and 1 in cur:
                                x_val = float(cur[1])
                            elif isinstance(cur, (list, tuple)) and len(cur) >= 1:
                                x_val = float(cur[0])
                            tool.SetInput(inp, {1: x_val, 2: float(val)})
                        else:
                            continue
                        updated_tools.append({"field": field_name, "tool": target["tool"], "input": inp})
            finally:
                comp.Unlock()

            if norm and not updated_tools and not imported_comp:
                raise ValueError(
                    f"No manifest tools updated on '{item.GetName()}' for '{template_name}' "
                    f"(overrides={list(norm.keys())})."
                )

            pm.SaveProject()
            return {
                "success": True,
                "clip": item.GetName(),
                "track_index": track_index,
                "template": template_name,
                "imported_comp": imported_comp,
                "updated_count": len(updated_tools),
                "updated_tools": updated_tools,
            }

        return bridge.run_locked(_run)
