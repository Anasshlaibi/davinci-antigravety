"""Reference-film editorial analyzer (local files only, fingerprint-cached).

Extracts abstract editorial principles (pacing distribution, opening/middle/ending rhythm,
beat alignment, color/luma mood) without copying protected footage, logos, or audio.
"""

from __future__ import annotations

import json
import statistics
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np

from .beat_detect import BeatDetector
from .director_agent import extract_dominant_hex
from .media_ingest import compute_media_fingerprint, probe_media
from .path_safety import MEDIA_VIDEO_EXTS, validate_media_path
from .schemas import ReferenceBreakdownSchema
from .shot_analysis import analyze_asset_segments, extract_thumbnail

REFERENCE_ANALYSIS_VERSION = "1.0.0"


def _compute_pacing_curve(segments: list[dict[str, Any]], total_dur: float) -> list[dict[str, Any]]:
    """Summarize average shot duration across opening (0-25%), middle (25-75%), and ending (75-100%)."""
    if not segments or total_dur <= 0:
        return []

    buckets: dict[str, list[float]] = {"opening": [], "middle": [], "ending": []}
    for seg in segments:
        mid_t = 0.5 * (float(seg["start_sec"]) + float(seg["end_sec"]))
        frac = mid_t / total_dur
        dur = float(seg["duration_sec"])
        if frac < 0.25:
            buckets["opening"].append(dur)
        elif frac < 0.75:
            buckets["middle"].append(dur)
        else:
            buckets["ending"].append(dur)

    out: list[dict[str, Any]] = []
    for phase in ("opening", "middle", "ending"):
        vals = buckets[phase]
        out.append({
            "phase": phase,
            "shot_count": len(vals),
            "avg_shot_sec": round(sum(vals) / len(vals), 2) if vals else 0.0,
        })
    return out


def _compute_beat_alignment_ratio(
    segments: list[dict[str, Any]],
    beats_sec: list[float],
    tolerance_sec: float = 0.15,
) -> float | None:
    """Return fraction of internal cuts that land within `tolerance_sec` of a detected beat."""
    cut_times = [float(s["start_sec"]) for s in segments[1:] if float(s["start_sec"]) > 0]
    if not cut_times or not beats_sec:
        return None
    beat_arr = np.asarray(beats_sec, dtype=np.float64)
    aligned = sum(1 for ct in cut_times if float(np.min(np.abs(beat_arr - ct))) <= tolerance_sec)
    return round(aligned / len(cut_times), 3)


def _derive_abstract_principles(
    *,
    shot_stats: dict[str, float],
    cuts_per_min: float,
    pacing_curve: list[dict[str, Any]],
    beat_ratio: float | None,
    mood: str,
    aspect_ratio: str,
) -> list[str]:
    principles: list[str] = []
    med = shot_stats.get("median", 0.0)
    if med > 0:
        if med <= 1.6:
            principles.append(
                f"High-energy montage cadence (median shot {med:.2f}s, ~{cuts_per_min:.0f} cuts/min); keep shots single-idea."
            )
        elif med <= 3.2:
            principles.append(
                f"Balanced commercial rhythm (median shot {med:.2f}s, ~{cuts_per_min:.0f} cuts/min); alternate detail and context."
            )
        else:
            principles.append(
                f"Deliberate cinematic pacing (median shot {med:.2f}s, ~{cuts_per_min:.0f} cuts/min); let camera movement breathe."
            )

    by_phase = {p["phase"]: p["avg_shot_sec"] for p in pacing_curve if p.get("avg_shot_sec", 0) > 0}
    if "opening" in by_phase and "middle" in by_phase:
        if by_phase["opening"] > by_phase["middle"] * 1.25:
            principles.append(
                f"Slower atmospheric opening ({by_phase['opening']:.2f}s avg) accelerating into the body ({by_phase['middle']:.2f}s avg)."
            )
        elif by_phase["opening"] < by_phase["middle"] * 0.8:
            principles.append(
                f"Fast hook opening ({by_phase['opening']:.2f}s avg) settling into fuller story shots ({by_phase['middle']:.2f}s avg)."
            )

    if beat_ratio is not None:
        if beat_ratio >= 0.55:
            principles.append(
                f"Strong musical cut-sync ({int(round(beat_ratio * 100))}% of cuts align to beats); prioritize beat-locked transitions."
            )
        else:
            principles.append(
                f"Natural/narrative cut timing ({int(round(beat_ratio * 100))}% beat-aligned); prioritize motion and story over strict beat grid."
            )

    principles.append(f"Visual tonal profile: {mood} lighting/contrast in {aspect_ratio} framing.")
    return principles


class ReferenceAnalyzer:
    """Analyzes user-supplied local reference videos into cached editorial principles."""

    @classmethod
    def analyze_reference_video(
        cls,
        video_path: Path,
        *,
        cache_dir: Path | None = None,
        scene_threshold: float = 14.0,
    ) -> ReferenceBreakdownSchema:
        """Extract pacing, beat-sync, and visual mood from a local reference video."""
        resolved = validate_media_path(video_path, allowed_exts=MEDIA_VIDEO_EXTS, must_exist=True)
        fp = compute_media_fingerprint(resolved)

        cache_file = (cache_dir / f"ref_{fp}_{REFERENCE_ANALYSIS_VERSION}.json") if cache_dir else None
        if cache_file and cache_file.is_file():
            try:
                return ReferenceBreakdownSchema.model_validate_json(cache_file.read_text(encoding="utf-8"))
            except Exception:
                pass

        probe = probe_media(resolved)
        duration_sec = float(probe.get("duration_sec") or 0.0)
        fps = float(probe.get("avg_fps") or probe.get("r_fps") or 0.0)

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_thumbs = Path(tmpdir) / "thumbs"
            analysis = analyze_asset_segments(
                resolved,
                f"ref_{fp[:12]}",
                probe,
                thumbs_dir=tmp_thumbs,
                scene_threshold=scene_threshold,
                generate_thumbs=True,
            )
            segments = analysis.get("segments") or []

            # Dominant color from mid-film representative frame
            mid_thumb = tmp_thumbs / "mid.jpg"
            dominant_hex = "#888888"
            try:
                extract_thumbnail(resolved, duration_sec * 0.5, mid_thumb)
                dominant_hex = extract_dominant_hex(mid_thumb)
            except Exception:
                pass

        durs = [float(s["duration_sec"]) for s in segments if float(s["duration_sec"]) > 0]
        if durs:
            sorted_durs = sorted(durs)
            p90_idx = min(len(sorted_durs) - 1, int(0.9 * len(sorted_durs)))
            shot_stats = {
                "min": round(min(durs), 2),
                "median": round(float(statistics.median(durs)), 2),
                "mean": round(sum(durs) / len(durs), 2),
                "max": round(max(durs), 2),
                "p90": round(sorted_durs[p90_idx], 2),
            }
        else:
            shot_stats = {"min": 0.0, "median": 0.0, "mean": 0.0, "max": 0.0, "p90": 0.0}

        cuts_per_min = round((len(segments) / max(0.5, duration_sec)) * 60.0, 1) if segments else 0.0
        pacing_curve = _compute_pacing_curve(segments, duration_sec)

        bpm: float | None = None
        beat_ratio: float | None = None
        if probe.get("has_audio") and duration_sec >= 1.0:
            try:
                binfo = BeatDetector.detect_beats(resolved)
                if binfo.get("bpm", 0.0) > 0:
                    bpm = float(binfo["bpm"])
                beat_ratio = _compute_beat_alignment_ratio(segments, binfo.get("beats_sec") or [])
            except Exception:
                pass

        lumas = [float(s["luma_mean"]) for s in segments if s.get("luma_mean") is not None]
        contrasts = [float(s["contrast"]) for s in segments if s.get("contrast") is not None]
        avg_luma = round(sum(lumas) / len(lumas), 1) if lumas else 128.0
        avg_contrast = round(sum(contrasts) / len(contrasts), 1) if contrasts else 45.0

        if avg_luma < 75 and avg_contrast >= 40:
            mood = "low-key / moody high-contrast"
        elif avg_luma < 75:
            mood = "dark / atmospheric"
        elif avg_luma > 165:
            mood = "high-key / bright commercial"
        elif avg_contrast >= 50:
            mood = "punchy / high-contrast"
        else:
            mood = "balanced / natural"

        principles = _derive_abstract_principles(
            shot_stats=shot_stats,
            cuts_per_min=cuts_per_min,
            pacing_curve=pacing_curve,
            beat_ratio=beat_ratio,
            mood=mood,
            aspect_ratio=str(probe.get("aspect_ratio") or "unknown"),
        )

        breakdown = ReferenceBreakdownSchema(
            source_path=str(resolved),
            source_name=resolved.name,
            fingerprint=fp,
            duration_sec=round(duration_sec, 3),
            aspect_ratio=str(probe.get("aspect_ratio") or "unknown"),
            fps=fps,
            shot_count=len(segments),
            cuts_per_minute=cuts_per_min,
            shot_duration_stats=shot_stats,
            pacing_curve=pacing_curve,
            bpm=bpm,
            beat_alignment_ratio=beat_ratio,
            color_and_lighting={
                "avg_luma": avg_luma,
                "avg_contrast": avg_contrast,
                "dominant_hex": dominant_hex,
                "mood": mood,
            },
            abstract_principles=principles,
            analyzed_at=datetime.now().isoformat(timespec="seconds"),
        )

        if cache_file is not None:
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            cache_file.write_text(
                json.dumps(breakdown.model_dump(), indent=2, ensure_ascii=False),
                encoding="utf-8",
            )

        return breakdown
