"""Local 0-token Creative Director assistant & inspiration moodboard manager."""

from __future__ import annotations

import json
import os
import re
import subprocess
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np

ALLOWED_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


def extract_dominant_hex(image_path: Path) -> str:
    """Extract a vibrant dominant accent hex color from an image using ffmpeg + numpy."""
    if not image_path.exists():
        return "#FF8A16"
    try:
        proc = subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(image_path),
                "-vf", "scale=16:16",
                "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
            ],
            capture_output=True,
            check=True,
        )
        raw = proc.stdout
        if len(raw) < 3:
            return "#FF8A16"
        pixels = np.frombuffer(raw[: (len(raw) // 3) * 3], dtype=np.uint8).reshape(-1, 3).astype(np.float32)
        sat = pixels.max(axis=1) - pixels.min(axis=1)
        bright = pixels.mean(axis=1)
        mask = (sat > 25) & (bright > 25) & (bright < 240)
        chosen = pixels[mask] if np.any(mask) else pixels
        top_idx = np.argsort(chosen.max(axis=1) - chosen.min(axis=1))[-max(1, len(chosen) // 3) :]
        rgb = np.median(chosen[top_idx], axis=0).astype(int)
        return f"#{int(rgb[0]):02X}{int(rgb[1]):02X}{int(rgb[2]):02X}"
    except Exception:
        return "#FF8A16"


def _try_local_ollama(prompt: str, system_prompt: str) -> tuple[str, str] | None:
    """Optionally query a local Ollama server (0-token) if running on localhost:11434."""
    base_url = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
    model = os.environ.get("OLLAMA_MODEL", "")
    try:
        if not model:
            with urllib.request.urlopen(f"{base_url}/api/tags", timeout=0.6) as resp:
                tags = json.loads(resp.read().decode("utf-8"))
                models = [m.get("name") for m in tags.get("models", []) if m.get("name")]
                if not models:
                    return None
                model = models[0]
        payload = json.dumps({
            "model": model,
            "system": system_prompt,
            "prompt": prompt,
            "stream": False,
        }).encode("utf-8")
        req = urllib.request.Request(
            f"{base_url}/api/generate",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            txt = str(data.get("response") or "").strip()
            if txt:
                return txt, f"ollama:{model}"
    except Exception:
        return None
    return None


class DirectorAgent:
    """Manages project inspiration images/scripts and provides 0-token Creative Director chat."""

    @staticmethod
    def _insp_dir(project_dir: Path) -> Path:
        d = project_dir / "inspiration"
        (d / "refs").mkdir(parents=True, exist_ok=True)
        return d

    @classmethod
    def load_state(cls, project_dir: Path) -> dict[str, Any]:
        insp_dir = cls._insp_dir(project_dir)
        meta_path = insp_dir / "inspiration.json"
        chat_path = insp_dir / "chat.json"

        meta = {"notes": "", "script_draft": "", "ref_colors": {}}
        if meta_path.exists():
            try:
                meta.update(json.loads(meta_path.read_text(encoding="utf-8")))
            except Exception:
                pass

        chat: list[dict[str, Any]] = []
        if chat_path.exists():
            try:
                loaded = json.loads(chat_path.read_text(encoding="utf-8"))
                if isinstance(loaded, list):
                    chat = loaded
            except Exception:
                pass

        refs_dir = insp_dir / "refs"
        refs = [
            {
                "filename": p.name,
                "path": str(p),
                "accent_hex": meta.get("ref_colors", {}).get(p.name, "#FF8A16"),
            }
            for p in sorted(refs_dir.iterdir(), key=lambda x: x.name.lower())
            if p.is_file() and p.suffix.lower() in ALLOWED_IMAGE_EXTS
        ]
        return {
            "notes": meta.get("notes", ""),
            "script_draft": meta.get("script_draft", ""),
            "refs": refs,
            "chat": chat,
        }

    @classmethod
    def save_notes(cls, project_dir: Path, notes: str, script_draft: str) -> dict[str, Any]:
        insp_dir = cls._insp_dir(project_dir)
        meta_path = insp_dir / "inspiration.json"
        meta = {"notes": "", "script_draft": "", "ref_colors": {}}
        if meta_path.exists():
            try:
                meta.update(json.loads(meta_path.read_text(encoding="utf-8")))
            except Exception:
                pass
        meta["notes"] = notes
        meta["script_draft"] = script_draft
        meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
        return cls.load_state(project_dir)

    @classmethod
    def save_reference_image(cls, project_dir: Path, filename: str, content: bytes) -> dict[str, Any]:
        insp_dir = cls._insp_dir(project_dir)
        safe_name = re.sub(r"[^a-zA-Z0-9._-]+", "_", Path(filename).name)
        ext = Path(safe_name).suffix.lower()
        if ext not in ALLOWED_IMAGE_EXTS:
            raise ValueError(f"Unsupported image format '{ext}'. Use PNG, JPG, or WEBP.")
        dest = insp_dir / "refs" / safe_name
        dest.write_bytes(content)
        accent = extract_dominant_hex(dest)

        meta_path = insp_dir / "inspiration.json"
        meta = {"notes": "", "script_draft": "", "ref_colors": {}}
        if meta_path.exists():
            try:
                meta.update(json.loads(meta_path.read_text(encoding="utf-8")))
            except Exception:
                pass
        meta.setdefault("ref_colors", {})[safe_name] = accent
        meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
        return {"filename": safe_name, "path": str(dest), "accent_hex": accent}

    @classmethod
    def chat(
        cls,
        project_dir: Path,
        message: str,
        client_profile: dict[str, Any] | None = None,
        current_config: dict[str, Any] | None = None,
        available_templates: list[str] | None = None,
        available_drx: list[str] | None = None,
        resolve_state: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        msg = message.strip()
        if not msg:
            raise ValueError("Message cannot be empty.")

        state = cls.load_state(project_dir)
        profile = client_profile or {}
        cfg = current_config or {}
        templates = available_templates or []
        drx_list = [d["name"] if isinstance(d, dict) else str(d) for d in (available_drx or [])]
        r_state = resolve_state or {}
        msg_l = msg.lower()

        def _save_and_return(reply_txt: str, suggested: dict[str, Any] | None, backend: str) -> dict[str, Any]:
            now = datetime.now().isoformat(timespec="seconds")
            chat = list(state["chat"])
            chat.append({"role": "user", "text": msg, "timestamp": now})
            entry: dict[str, Any] = {"role": "assistant", "text": reply_txt, "backend": backend, "timestamp": now}
            if suggested is not None:
                entry["suggested_config"] = suggested
            chat.append(entry)
            chat = chat[-60:]
            insp_dir = cls._insp_dir(project_dir)
            (insp_dir / "chat.json").write_text(json.dumps(chat, indent=2, ensure_ascii=False), encoding="utf-8")
            return {
                "reply": reply_txt,
                "suggested_config": suggested,
                "backend": backend,
                "chat": chat,
                "refs": state["refs"],
            }

        # 1. Conversational greetings
        if re.fullmatch(r"(hi|hello|hey|yo|salam|salut|bonjour|marhaba|slm)[!.\s]*", msg_l):
            client_label = profile.get("client_name") or cfg.get("name") or "your active workspace"
            ref_info = f"{len(state['refs'])} reference image(s) loaded" if state["refs"] else "no reference images yet"
            bins = r_state.get("bins") or []
            bin_note = f" | Resolve bins: {', '.join(bins[:4])}" if bins else ""
            reply = (
                f"Hey! I'm ready on {client_label} ({ref_info}{bin_note}).\n"
                f"Tell me what you want to make — for example:\n"
                f"• \"Fast Darija White Friday promo reel with hook 'MARHBA BIKOM'\"\n"
                f"• \"Cinematic French brand story with soft color grade\"\n"
                f"• Or upload a reference screenshot on the left so I pull its accent color."
            )
            return _save_and_return(reply, None, "local_director_0token")

        # 2. Questions about current Resolve / Workspace state
        if any(k in msg_l for k in ("status", "what bin", "which bin", "what clips", "what timeline")):
            tl_name = r_state.get("timeline") or "None"
            proj_name = r_state.get("project") or "None"
            bins = ", ".join(r_state.get("bins") or []) or "None"
            reply = (
                f"Resolve Live Status:\n"
                f"• Connected: {bool(r_state.get('connected'))}\n"
                f"• Project: {proj_name} | Active Timeline: {tl_name}\n"
                f"• Media Pool Bins: {bins}\n"
                f"• Loaded Reference Images: {len(state['refs'])}"
            )
            return _save_and_return(reply, None, "local_director_0token")

        # 3. Extract creative intent & build suggested_config
        pacing = cfg.get("pacing") or profile.get("pacing_rules", {}).get("preset") or "fast_reel"
        if any(k in msg_l for k in ("fast", "energetic", "reel", "tiktok", "punchy", "promo", "hype")):
            pacing = "fast_reel"
        elif any(k in msg_l for k in ("cinematic", "slow", "moody", "story", "documentary")):
            pacing = "cinematic"
        elif "balanced" in msg_l:
            pacing = "balanced"

        lang = cfg.get("subtitle_language") or profile.get("subtitle_language") or "Darija"
        for cand_l, label in (("darija", "Darija"), ("arabic", "Arabic"), ("french", "French"), ("english", "English")):
            if cand_l in msg_l:
                lang = label
                break

        ref_colors = [r["accent_hex"] for r in state["refs"] if r.get("accent_hex")]
        accent_hex = (
            ref_colors[-1]
            if ref_colors
            else (profile.get("brand_colors", {}).get("primary") or cfg.get("color_hex") or "#FF8A16")
        )
        font = profile.get("primary_font") or cfg.get("font") or ("Kufam" if lang in ("Darija", "Arabic") else "Montserrat")

        chosen_tpl = cfg.get("fusion_template") or ""
        if not chosen_tpl and templates:
            if any(k in msg_l for k in ("friday", "promo", "sale", "offer", "discount")) and "Iris-Black-Friday-Editable.comp" in templates:
                chosen_tpl = "Iris-Black-Friday-Editable.comp"
            elif "outro" in msg_l and "Iris-Logo-Pop-Outro.comp" in templates:
                chosen_tpl = "Iris-Logo-Pop-Outro.comp"
            else:
                chosen_tpl = templates[0]

        chosen_drx = cfg.get("drx_grade") or profile.get("default_drx") or (drx_list[0] if drx_list else "")

        quoted = re.search(r'["\']([^"\']{3,60})["\']', msg)
        title_text = quoted.group(1) if quoted else (cfg.get("title_text") or msg[:48].strip().upper())

        script_draft = state.get("script_draft") or cfg.get("script_text") or ""
        if not script_draft.strip() or any(k in msg_l for k in ("script", "write", "hook", "idea", "beat")):
            client_label = profile.get("client_name") or cfg.get("name") or "Brand"
            script_draft = (
                f"[0.0s - 1.5s HOOK] {title_text} — {client_label}\n"
                f"[1.5s - 6.0s BODY] Fast B-roll cuts ({pacing}) matching reference mood"
                + (f" ({len(state['refs'])} ref image(s))" if state["refs"] else "")
                + ".\n"
                f"[6.0s - 9.0s CTA] Clear offer + brand outro ({chosen_tpl or 'Logo Outro'})."
            )

        suggested = {
            "pacing": pacing,
            "subtitle_language": lang,
            "color_hex": accent_hex,
            "font": font,
            "title_text": title_text,
            "fusion_template": chosen_tpl,
            "drx_grade": chosen_drx,
            "script_text": script_draft,
        }

        # 4. If a local Ollama model is running, let it generate a conversational director response
        ollama_sys = (
            f"You are a concise DaVinci Resolve Creative Director. "
            f"Client: {profile.get('client_name') or 'Default'}, Language: {lang}, Pacing: {pacing}, "
            f"Font: {font}, Accent: {accent_hex}, Template: {chosen_tpl}, Grade: {chosen_drx}, "
            f"Ref images: {len(state['refs'])}. Keep your reply under 6 short lines."
        )
        ollama_res = _try_local_ollama(msg, ollama_sys)
        if ollama_res:
            return _save_and_return(ollama_res[0], suggested, ollama_res[1])

        ref_note = (
            f"Picked up {len(state['refs'])} reference image(s) (dominant accent {accent_hex}).\n"
            if state["refs"]
            else ""
        )
        reply = (
            f"Director Plan ({profile.get('client_name') or 'Active Workspace'}):\n"
            f"{ref_note}"
            f"• Pacing: {pacing} | Subtitles: {lang} ({font})\n"
            f"• Title/Hook: {title_text}\n"
            f"• Template: {chosen_tpl or 'None'} | Grade: {chosen_drx or 'None'}\n\n"
            f"Draft Script:\n{script_draft}"
        )
        return _save_and_return(reply, suggested, "local_director_0token")
