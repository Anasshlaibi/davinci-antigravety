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

from .schemas import (
    CreativeBriefSchema,
    CreativeTreatmentSchema,
    EditorialStrategySchema,
    NarrativeBeatSchema,
    ReferenceBreakdownSchema,
)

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
            timeout=30,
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

    # ── Phase 2: Staged Creative Director (Brief → Treatment → Editorial Strategy) ──

    @staticmethod
    def _creative_dir(project_dir: Path) -> Path:
        d = project_dir / "creative"
        d.mkdir(parents=True, exist_ok=True)
        return d

    @classmethod
    def build_creative_brief(
        cls,
        raw_brief: dict[str, Any],
        *,
        client_profile: dict[str, Any] | None = None,
        footage_report: dict[str, Any] | None = None,
    ) -> CreativeBriefSchema:
        """Normalize a creative brief and explicitly label every inferred assumption."""
        profile = client_profile or {}
        f_rep = footage_report or {}
        data = dict(raw_brief or {})
        assumptions: list[str] = list(data.get("assumptions") or [])

        if not data.get("purpose_and_message"):
            raise ValueError("Creative brief requires 'purpose_and_message'.")
        if not data.get("product_or_subject"):
            data["product_or_subject"] = profile.get("client_name") or "Featured Subject"
            assumptions.append(f"Inferred product_or_subject='{data['product_or_subject']}' from workspace/client.")

        if not data.get("target_duration_sec"):
            data["target_duration_sec"] = 30.0
            assumptions.append("Assumed target_duration_sec=30.0s (standard commercial/reel length).")

        if not data.get("platform"):
            data["platform"] = profile.get("platform") or "instagram_reel"
            assumptions.append(f"Assumed platform='{data['platform']}' from client profile/default.")

        if not data.get("aspect_ratio"):
            by_ar = f_rep.get("by_aspect_ratio") or {}
            if by_ar:
                dominant_ar = max(by_ar.items(), key=lambda kv: kv[1])[0]
                data["aspect_ratio"] = dominant_ar
                assumptions.append(
                    f"Inferred aspect_ratio='{dominant_ar}' from majority of indexed footage ({by_ar[dominant_ar]} clips)."
                )
            else:
                default_ar = "9:16" if data["platform"] == "instagram_reel" else "16:9"
                data["aspect_ratio"] = profile.get("target_aspect_ratio") or default_ar
                assumptions.append(f"Assumed aspect_ratio='{data['aspect_ratio']}' from platform.")

        if not data.get("language"):
            data["language"] = profile.get("subtitle_language") or "English"
            assumptions.append(f"Assumed language='{data['language']}'.")

        if not data.get("audience"):
            data["audience"] = "discerning digital viewers and prospective buyers"
            assumptions.append("Assumed general target audience (not specified in brief).")

        if not data.get("tone"):
            msg_l = str(data["purpose_and_message"]).lower()
            if any(k in msg_l for k in ("luxury", "premium", "cinematic", "cinema", "film")):
                data["tone"] = "premium cinematic"
            elif any(k in msg_l for k in ("sale", "promo", "friday", "offer", "fast", "hype")):
                data["tone"] = "high-energy promotional"
            else:
                data["tone"] = "modern editorial"
            assumptions.append(f"Inferred tone='{data['tone']}' from brief wording.")

        if not data.get("emotional_progression"):
            data["emotional_progression"] = "curiosity → tactile immersion → kinetic momentum → confident resolution"
            assumptions.append("Proposed default 4-stage emotional progression.")

        if not data.get("music_direction"):
            data["music_direction"] = (
                "atmospheric build into percussive climax with clean drop for ending"
                if "cinematic" in str(data["tone"]).lower()
                else "driving rhythmic bed supporting brisk cuts"
            )
            assumptions.append("Proposed music direction aligned with tone.")

        if not data.get("title"):
            data["title"] = f"{data['product_or_subject']} — {int(round(float(data['target_duration_sec'])))}s Cut"

        data["assumptions"] = assumptions
        return CreativeBriefSchema.model_validate(data)

    @classmethod
    def generate_treatment(
        cls,
        project_dir: Path,
        brief: CreativeBriefSchema,
        *,
        footage_report: dict[str, Any] | None = None,
        reference_breakdowns: list[ReferenceBreakdownSchema] | None = None,
        client_profile: dict[str, Any] | None = None,
        use_ollama: bool = False,
    ) -> CreativeTreatmentSchema:
        """Produce a grounded 12-part Creative Treatment before touching any timeline."""
        f_rep = footage_report or {}
        refs = reference_breakdowns or []
        profile = client_profile or {}

        indexed_assets = int(f_rep.get("indexed_assets") or 0)
        total_segments = int(f_rep.get("total_segments") or 0)
        total_dur = float(f_rep.get("total_duration_sec") or 0.0)
        by_ar = dict(f_rep.get("by_aspect_ratio") or {})
        matching_ar_clips = int(by_ar.get(brief.aspect_ratio, 0))
        vfr_count = int(f_rep.get("vfr_assets") or 0)
        err_count = int(f_rep.get("error_assets") or 0)

        # Reference pacing/color guidance if supplied
        ref_summary = "None supplied."
        ref_median_shot: float | None = None
        ref_mood: str | None = None
        if refs:
            lines: list[str] = []
            for rb in refs:
                med = rb.shot_duration_stats.get("median", 0.0)
                if ref_median_shot is None and med > 0:
                    ref_median_shot = med
                if ref_mood is None:
                    ref_mood = str(rb.color_and_lighting.get("mood") or "")
                lines.append(
                    f"{rb.source_name} ({rb.duration_sec:.1f}s, {rb.shot_count} shots, "
                    f"median {med:.2f}s, {rb.cuts_per_minute:.0f} cuts/min): "
                    + " ".join(rb.abstract_principles[:2])
                )
            ref_summary = " | ".join(lines)

        tone_l = brief.tone.lower()
        is_cinematic = any(k in tone_l for k in ("cinematic", "luxury", "premium", "moody", "film"))

        # Compute target pacing grounded in tone + reference
        if ref_median_shot is not None:
            rhythm_desc = (
                f"Reference-informed cadence centered around ~{ref_median_shot:.2f}s median shots, "
                f"opening with deliberate framing, tightening through the middle escalation, "
                f"and landing on a held hero frame for the final 2–3 seconds."
            )
        elif is_cinematic:
            rhythm_desc = (
                f"Measured cinematic progression across {brief.target_duration_sec:.0f}s: "
                f"2.2–3.5s atmospheric opener, 1.4–2.4s kinetic detail/action escalation, "
                f"and a confident 2.5–3.5s held hero resolution."
            )
        else:
            rhythm_desc = (
                f"Brisk rhythmic progression across {brief.target_duration_sec:.0f}s: "
                f"1.0–1.8s hook opener, 1.2–2.2s beat-synced feature cuts, "
                f"and a crisp 2.0–2.5s CTA/brand lockup."
            )

        color_dir = (
            f"Build on client grade '{profile['default_drx']}' with {ref_mood or 'controlled filmic contrast'}."
            if profile.get("default_drx")
            else (
                f"Filmic contrast with controlled highlight roll-off and {ref_mood or 'clean neutral skin/product tones'}."
                if is_cinematic
                else f"Clean, vibrant commercial contrast ({ref_mood or 'balanced daylight'}) preserving legibility."
            )
        )

        # Grounded practical constraints & risks derived from REAL catalog stats
        risks: list[str] = []
        if indexed_assets == 0:
            risks.append("No footage indexed yet; ingest media folder before shot selection.")
        else:
            if matching_ar_clips == 0 and by_ar:
                risks.append(
                    f"Aspect-ratio mismatch: requested {brief.aspect_ratio}, but indexed footage is {by_ar}; "
                    f"reframing/cropping will be required."
                )
            elif matching_ar_clips < indexed_assets and matching_ar_clips > 0:
                risks.append(
                    f"Mixed orientations in catalog ({by_ar}); prioritize the {matching_ar_clips} native "
                    f"{brief.aspect_ratio} clips and only reframe non-native clips when narratively essential."
                )
            if total_dur < brief.target_duration_sec * 2.0:
                risks.append(
                    f"Low shooting ratio ({total_dur:.1f}s available for {brief.target_duration_sec:.0f}s target); "
                    f"monitor shot variety carefully."
                )
            if vfr_count > 0:
                risks.append(f"{vfr_count} VFR clip(s) detected; verify audio sync and frame-rate conversion in Resolve.")
            if err_count > 0:
                risks.append(f"{err_count} unreadable/corrupt file(s) skipped during ingest.")
        for avoid in brief.things_to_avoid:
            risks.append(f"Avoid: {avoid}")
        if not risks:
            risks.append("Verify final loudness (-14 LUFS web/social) and clean safe-title margins on review render.")

        premise = (
            f"Reveal {brief.product_or_subject} through a {brief.tone} {brief.target_duration_sec:.0f}-second "
            f"{brief.aspect_ratio} piece that moves from visual intrigue to tactile mastery to deliver: "
            f"{brief.purpose_and_message}"
        )

        model_prov = "local_structured_director"
        if use_ollama:
            ollama_prompt = (
                f"Rewrite this one-sentence film premise to be sharper and more visual (max 35 words, no quotes): "
                f"{premise}"
            )
            ollama_res = _try_local_ollama(
                ollama_prompt,
                "You are a senior commercial film director. Return one crisp sentence only.",
            )
            if ollama_res:
                premise = ollama_res[0].splitlines()[0].strip().strip('"')
                model_prov = ollama_res[1]

        treatment = CreativeTreatmentSchema(
            working_title=brief.title,
            central_idea=f"Showcase {brief.product_or_subject} with disciplined visual progression serving '{brief.purpose_and_message}'.",
            creative_premise=premise,
            emotional_journey=brief.emotional_progression,
            visual_language=(
                f"Alternate wide/medium context shots with tight tactile detail frames in {brief.aspect_ratio}; "
                f"favor clean camera motion and strong figure-ground separation"
                + (f" drawing from {indexed_assets} indexed clips ({total_segments} segments)." if indexed_assets else ".")
            ),
            color_and_lighting=color_dir,
            editing_rhythm=rhythm_desc,
            sound_and_music=(
                f"{brief.music_direction}; layer subtle sound design on key transitions/reveals; "
                f"target -14 LUFS with clean ducking if speech/VO is present."
            ),
            opening_strategy=(
                f"Open with the strongest visually arresting frame of {brief.product_or_subject} (no slow black fade-in) "
                f"to establish tone and subject within the first 2.5 seconds."
            ),
            development_escalation=(
                "Progress from establishing context into closer functional/craft details and kinetic motion, "
                "ensuring every cut introduces new visual information and varied shot scale."
            ),
            climax_and_ending=(
                f"Build to a peak kinetic or hero reveal around 75–85% runtime, then resolve on a clean, "
                f"uncluttered hero shot of {brief.product_or_subject} with negative space for title/brand lockup."
            ),
            reference_analysis=ref_summary,
            practical_constraints_and_risks=risks,
            assumptions=list(brief.assumptions),
            footage_grounding={
                "indexed_assets": indexed_assets,
                "total_segments": total_segments,
                "total_duration_sec": round(total_dur, 2),
                "by_aspect_ratio": by_ar,
                "matching_aspect_clips": matching_ar_clips,
            },
            model_provenance=model_prov,
            approval_status="draft",
            created_at=datetime.now().isoformat(timespec="seconds"),
        )

        cdir = cls._creative_dir(project_dir)
        (cdir / "brief.json").write_text(
            json.dumps(brief.model_dump(), indent=2, ensure_ascii=False), encoding="utf-8"
        )
        (cdir / "treatment.json").write_text(
            json.dumps(treatment.model_dump(), indent=2, ensure_ascii=False), encoding="utf-8"
        )
        return treatment

    @classmethod
    def generate_editorial_strategy(
        cls,
        project_dir: Path,
        brief: CreativeBriefSchema,
        treatment: CreativeTreatmentSchema,
        *,
        reference_breakdowns: list[ReferenceBreakdownSchema] | None = None,
    ) -> EditorialStrategySchema:
        """Translate a CreativeTreatment into time-allocated narrative beats and editorial guidelines."""
        total = float(brief.target_duration_sec)
        tone_l = brief.tone.lower()
        is_cinematic = any(k in tone_l for k in ("cinematic", "luxury", "premium", "moody", "film"))

        ref_med = None
        if reference_breakdowns:
            for rb in reference_breakdowns:
                med = rb.shot_duration_stats.get("median", 0.0)
                if med > 0:
                    ref_med = med
                    break

        base_min = round(max(0.8, (ref_med * 0.65) if ref_med else (1.8 if is_cinematic else 1.0)), 2)
        base_max = round(max(base_min + 0.6, (ref_med * 1.45) if ref_med else (3.5 if is_cinematic else 2.2)), 2)

        beat_blueprint = [
            (
                "opening_hook",
                0.14,
                ["establishing", "hero"],
                ["wide", "close-up"],
                "low-to-medium" if is_cinematic else "high",
                "atmospheric intro / opening hit",
                "Minimal hook title or clean visual cold open",
                [brief.product_or_subject, "opening", "clean", "sharp"],
            ),
            (
                "world_and_context",
                0.20,
                ["establishing", "action"],
                ["wide", "medium"],
                "medium",
                "percussion/groove enters",
                "",
                [brief.product_or_subject, "wide", "environment", "motion"],
            ),
            (
                "craft_and_detail",
                0.24,
                ["detail", "action"],
                ["close-up", "macro"],
                "medium-high",
                "subtle tactile SFX + rhythmic drive",
                "Optional subtle callout if brief requires",
                [brief.product_or_subject, "close-up", "detail", "sharp"],
            ),
            (
                "escalation_momentum",
                0.22,
                ["action", "reaction", "transition"],
                ["medium", "close-up"],
                "high",
                "musical build toward climax",
                "",
                [brief.product_or_subject, "action", "dynamic", "movement"],
            ),
            (
                "climax_and_resolution",
                0.20,
                ["hero", "ending"],
                ["medium", "wide"],
                "peak-to-resolve",
                "climax hit + clean tail/ring-out",
                f"Brand/Title lockup: {brief.product_or_subject}",
                [brief.product_or_subject, "hero", "clean", "ending"],
            ),
        ]

        beats: list[NarrativeBeatSchema] = []
        cursor = 0.0
        for idx, (name, frac, roles, scales, energy, audio_ev, gfx, hints) in enumerate(beat_blueprint):
            if idx == len(beat_blueprint) - 1:
                dur = round(max(0.5, total - cursor), 3)
            else:
                dur = round(max(0.5, total * frac), 3)
            end_t = round(cursor + dur, 3)
            # Tighten pacing slightly during escalation, widen slightly on resolution
            p_min, p_max = base_min, base_max
            if name == "escalation_momentum":
                p_min = round(max(0.6, base_min * 0.75), 2)
                p_max = round(max(p_min + 0.4, base_max * 0.8), 2)
            elif name == "climax_and_resolution":
                p_min = round(max(1.2, base_min * 1.1), 2)
                p_max = round(max(p_min + 0.6, base_max * 1.2), 2)

            beats.append(
                NarrativeBeatSchema(
                    beat_index=idx,
                    name=name,
                    start_sec=round(cursor, 3),
                    end_sec=end_t,
                    target_duration_sec=dur,
                    desired_shot_roles=roles,
                    desired_shot_scales=scales,
                    pacing_range_sec=(p_min, p_max),
                    energy_level=energy,
                    audio_event=audio_ev,
                    title_or_graphic=gfx,
                    search_hints=hints,
                )
            )
            cursor = end_t

        strategy = EditorialStrategySchema(
            working_title=treatment.working_title,
            target_duration_sec=total,
            aspect_ratio=brief.aspect_ratio,
            platform=brief.platform,
            beats=beats,
            shot_variety_rules=[
                "Avoid placing two identical shot scales or visually near-identical angles back-to-back.",
                "Never reuse the exact same source time range twice; enforce cooldown between reuses of the same asset.",
                "Every cut must add new visual information (new angle, detail, movement, or subject state).",
            ],
            continuity_principles=[
                "Respect screen direction and camera motion momentum across hard cuts.",
                "Avoid cutting mid-camera-jerk or onto black/frozen frames.",
                "Match luminance and color mood across adjacent shots unless an intentional contrast shift is planned.",
            ],
            music_and_sound_plan=treatment.sound_and_music,
            ending_requirements=treatment.climax_and_ending,
            assumptions=list(treatment.assumptions),
            approval_status="draft",
            created_at=datetime.now().isoformat(timespec="seconds"),
        )

        cdir = cls._creative_dir(project_dir)
        (cdir / "editorial_strategy.json").write_text(
            json.dumps(strategy.model_dump(), indent=2, ensure_ascii=False), encoding="utf-8"
        )
        return strategy

    @classmethod
    def load_creative_package(cls, project_dir: Path) -> dict[str, Any]:
        """Load saved brief, treatment, editorial strategy, and cached reference breakdowns."""
        cdir = cls._creative_dir(project_dir)

        def _read_json(p: Path) -> Any:
            if not p.is_file():
                return None
            return json.loads(p.read_text(encoding="utf-8"))

        refs_cache = cdir / "refs_cache"
        refs = (
            [_read_json(p) for p in sorted(refs_cache.glob("ref_*.json"))]
            if refs_cache.is_dir()
            else []
        )
        return {
            "brief": _read_json(cdir / "brief.json"),
            "treatment": _read_json(cdir / "treatment.json"),
            "editorial_strategy": _read_json(cdir / "editorial_strategy.json"),
            "references": [r for r in refs if r is not None],
        }

    @classmethod
    def approve_creative_package(
        cls,
        project_dir: Path,
        *,
        approved: bool = True,
        feedback: str = "",
    ) -> dict[str, Any]:
        """Record human Gate-1 approval or revision request on treatment and editorial strategy."""
        cdir = cls._creative_dir(project_dir)
        status = "approved" if approved else "revision_requested"
        updated: dict[str, Any] = {"approval_status": status, "feedback": feedback}

        for fname in ("treatment.json", "editorial_strategy.json"):
            fpath = cdir / fname
            if fpath.is_file():
                data = json.loads(fpath.read_text(encoding="utf-8"))
                data["approval_status"] = status
                if "approval_feedback" in data or fname == "treatment.json":
                    data["approval_feedback"] = feedback
                fpath.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
                updated[fname.replace(".json", "")] = data
        return updated
