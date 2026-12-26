"""Zero-dependency OpenTimelineIO (.otio) JSON exporter for EditPlanSchema interchange.

Produces spec-compliant OTIO Timeline.1 JSON importable natively in DaVinci Resolve 18.5+
without requiring compiled C++ opentimelineio wheels.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from urllib.parse import quote

from .schemas import EditPlanSchema
from .timeline_builder import PLATFORM_PRESETS


def _file_url(file_path: str) -> str:
    if not file_path:
        return ""
    p = Path(file_path).expanduser().resolve()
    posix = p.as_posix()
    if not posix.startswith("/"):
        posix = "/" + posix
    return f"file://{quote(posix, safe='/:')}"


def _rational_time(value: float, rate: float) -> dict[str, Any]:
    return {"OTIO_SCHEMA": "RationalTime.1", "rate": float(rate), "value": round(float(value), 4)}


def _time_range(start_val: float, dur_val: float, rate: float) -> dict[str, Any]:
    return {
        "OTIO_SCHEMA": "TimeRange.1",
        "start_time": _rational_time(start_val, rate),
        "duration": _rational_time(max(0.0, dur_val), rate),
    }


def export_plan_to_otio(plan: dict[str, Any], out_path: Path) -> Path:
    """Serialize a validated EditPlanSchema dict to an OpenTimelineIO (.otio) JSON file."""
    EditPlanSchema.model_validate(plan)
    preset = PLATFORM_PRESETS.get(plan.get("platform", "instagram_reel"), PLATFORM_PRESETS["instagram_reel"])
    tl_fps = float(plan.get("fps") or preset["fps"])
    tl_name = str(plan.get("timeline_name") or "AI_Edit")

    # Group shots by video track index
    tracks_map: dict[int, list[dict[str, Any]]] = {}
    for shot in plan.get("shots") or []:
        t_idx = int(shot.get("track_index", 1))
        tracks_map.setdefault(t_idx, []).append(shot)

    otio_tracks: list[dict[str, Any]] = []
    for t_idx in sorted(tracks_map.keys()):
        children: list[dict[str, Any]] = []
        for s in tracks_map[t_idx]:
            src_fps = float(s.get("source_fps") or tl_fps)
            if "source_start_sec" in s and "source_end_sec" in s:
                s_start_f = float(s["source_start_sec"]) * src_fps
                dur_f = max(1.0, (float(s["source_end_sec"]) - float(s["source_start_sec"])) * src_fps)
            else:
                s_start_f = float(s.get("source_start", 0))
                s_end_f = float(s.get("source_end", s_start_f + src_fps * 2.0))
                dur_f = max(1.0, s_end_f - s_start_f + 1.0)

            clip_name = str(s.get("clip_name") or s.get("name") or "Clip")
            file_path = str(s.get("file_path") or "")

            children.append({
                "OTIO_SCHEMA": "Clip.2",
                "name": clip_name,
                "source_range": _time_range(s_start_f, dur_f, src_fps),
                "media_reference": {
                    "OTIO_SCHEMA": "ExternalReference.1",
                    "target_url": _file_url(file_path) if file_path else clip_name,
                    "name": clip_name,
                    "metadata": {
                        "asset_id": s.get("asset_id") or "",
                        "segment_id": s.get("segment_id") or "",
                    },
                },
                "effects": [],
                "markers": [],
                "enabled": True,
                "metadata": {
                    "shot_role": s.get("shot_role") or "",
                    "rationale": s.get("rationale") or "",
                    "confidence": s.get("confidence"),
                },
            })

        otio_tracks.append({
            "OTIO_SCHEMA": "Track.1",
            "name": f"V{t_idx}",
            "kind": "Video",
            "children": children,
            "effects": [],
            "markers": [],
            "enabled": True,
            "metadata": {},
        })

    timeline = {
        "OTIO_SCHEMA": "Timeline.1",
        "name": tl_name,
        "global_start_time": _rational_time(0.0, tl_fps),
        "tracks": {
            "OTIO_SCHEMA": "Stack.1",
            "name": "tracks",
            "children": otio_tracks,
            "effects": [],
            "markers": [],
            "enabled": True,
            "metadata": {},
        },
        "metadata": {
            "generator": "davinci-antigravety",
            "platform": plan.get("platform"),
            "fps": tl_fps,
        },
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(timeline, indent=2, ensure_ascii=False), encoding="utf-8")
    return out_path
