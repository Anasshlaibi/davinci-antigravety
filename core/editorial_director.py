"""Phase 3 Editorial Director: sequence design, strict EDL validation, and 6-dimension plan quality scoring."""

from __future__ import annotations

import json
import statistics
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np

from .footage_index import FootageIndex
from .schemas import CreativeBriefSchema, EditorialStrategySchema, EditPlanSchema
from .shot_analysis import sec_to_frame
from .shot_selector import DiversityMemory, ShotSelector
from .timeline_builder import PLATFORM_PRESETS, TimelineBuilder


def validate_edit_plan_strict(
    plan: dict[str, Any],
    *,
    index: FootageIndex | None = None,
    target_duration_sec: float | None = None,
    duration_tolerance_sec: float = 2.5,
) -> dict[str, Any]:
    """Deterministically validate an edit plan's schema, source ranges, overlaps, and duration."""
    errors: list[str] = []
    warnings: list[str] = []

    try:
        EditPlanSchema.model_validate(plan)
    except Exception as exc:
        return {
            "valid": False,
            "errors": [f"Schema validation failed: {exc}"],
            "warnings": [],
            "total_duration_sec": 0.0,
            "shot_count": 0,
        }

    shots = list(plan.get("shots") or [])
    if not shots:
        errors.append("Edit plan contains 0 shots.")

    tl_fps = float(plan.get("fps") or PLATFORM_PRESETS.get(plan.get("platform", "instagram_reel"), {}).get("fps", 24.0))

    # Optional catalog lookup map
    asset_durations: dict[str, float] = {}
    if index is not None and index.db_path.is_file():
        with index._db_lock, index._connect() as conn:
            for row in conn.execute("SELECT asset_id, duration_sec FROM assets WHERE tier0_status = 'done'").fetchall():
                asset_durations[str(row["asset_id"])] = float(row["duration_sec"] or 0.0)

    total_dur = 0.0
    prev_rec_end: int | None = None
    seen_ranges: set[tuple[str, float, float]] = set()

    for idx, s in enumerate(shots):
        s_start = s.get("source_start_sec")
        s_end = s.get("source_end_sec")
        if s_start is not None and s_end is not None:
            s_start_f = float(s_start)
            s_end_f = float(s_end)
            if s_start_f < 0:
                errors.append(f"Shot #{idx}: negative source_start_sec ({s_start_f}).")
            if s_end_f <= s_start_f:
                errors.append(f"Shot #{idx}: source_end_sec ({s_end_f}) <= source_start_sec ({s_start_f}).")
            dur = max(0.0, s_end_f - s_start_f)
            total_dur += dur

            aid = s.get("asset_id")
            if aid and asset_durations:
                if aid not in asset_durations:
                    errors.append(f"Shot #{idx}: unknown asset_id '{aid}' not in FootageIndex.")
                elif s_end_f > asset_durations[aid] + 0.08:
                    errors.append(
                        f"Shot #{idx}: source_end_sec ({s_end_f:.2f}s) exceeds asset duration ({asset_durations[aid]:.2f}s)."
                    )
            key = (str(aid or s.get("clip_name") or ""), round(s_start_f, 2), round(s_end_f, 2))
            if key in seen_ranges:
                warnings.append(f"Shot #{idx}: exact source range duplicated ({key}).")
            seen_ranges.add(key)
        else:
            sf = int(s.get("source_start", 0))
            ef = int(s.get("source_end", 0))
            if sf < 0 or ef < sf:
                errors.append(f"Shot #{idx}: invalid frame range [{sf}, {ef}].")
            dur = max(0.0, (ef - sf + 1) / max(1.0, tl_fps))
            total_dur += dur

        if int(s.get("track_index", 1)) == 1 and s.get("record_start") is not None:
            rec_st = int(s["record_start"])
            if prev_rec_end is not None and rec_st < prev_rec_end:
                errors.append(f"Shot #{idx}: V1 overlap (record_start={rec_st} < previous end={prev_rec_end}).")
            prev_rec_end = rec_st + max(1, int(round(dur * tl_fps)))

    if target_duration_sec is not None and total_dur > 0:
        diff = abs(total_dur - target_duration_sec)
        if diff > duration_tolerance_sec:
            warnings.append(
                f"Total duration {total_dur:.2f}s differs from target {target_duration_sec:.2f}s by {diff:.2f}s."
            )

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "total_duration_sec": round(total_dur, 3),
        "shot_count": len(shots),
    }


def score_plan_quality(
    plan: dict[str, Any],
    *,
    beats_sec: list[float] | None = None,
) -> dict[str, Any]:
    """Compute a 6-dimension deterministic pre-render quality report (0-100 scale)."""
    shots = list(plan.get("shots") or [])
    if not shots:
        return {
            "diversity_score": 0.0,
            "beat_alignment": 0.0,
            "pacing_consistency": 0.0,
            "usability_score": 0.0,
            "hook_strength": 0.0,
            "repetition_penalty": 0.0,
            "overall_score": 0.0,
        }

    # 1. Diversity: unique assets / total shots
    ids = [str(s.get("asset_id") or s.get("clip_name") or i) for i, s in enumerate(shots)]
    diversity_score = round((len(set(ids)) / len(ids)) * 100.0, 1)

    # 2. Repetition penalty (100 = zero back-to-back repeats)
    consec_repeats = sum(1 for i in range(1, len(ids)) if ids[i] == ids[i - 1])
    repetition_score = round(max(0.0, 100.0 * (1.0 - consec_repeats / max(1, len(ids) - 1))), 1)

    # 3. Pacing consistency (inverse CV of shot durations)
    durs = [
        max(0.1, float(s["source_end_sec"]) - float(s["source_start_sec"]))
        if ("source_start_sec" in s and "source_end_sec" in s)
        else 2.0
        for s in shots
    ]
    if len(durs) >= 2 and statistics.mean(durs) > 0:
        cv = statistics.pstdev(durs) / statistics.mean(durs)
        pacing_consistency = round(max(0.0, min(100.0, (1.0 - min(1.0, cv)) * 100.0)), 1)
    else:
        pacing_consistency = 100.0

    # 4. Usability & confidence average
    confs = [float(s.get("confidence") or 0.75) for s in shots]
    usability_score = round((sum(confs) / len(confs)) * 100.0, 1)

    # 5. Hook strength (first 2 shots' confidence)
    hook_confs = confs[:2]
    hook_strength = round((sum(hook_confs) / len(hook_confs)) * 100.0, 1)

    # 6. Beat alignment
    if beats_sec and len(shots) > 1:
        beat_arr = np.asarray(beats_sec, dtype=np.float64)
        cursor = 0.0
        aligned = 0
        for d in durs[:-1]:
            cursor += d
            if float(np.min(np.abs(beat_arr - cursor))) <= 0.15:
                aligned += 1
        beat_alignment = round((aligned / max(1, len(durs) - 1)) * 100.0, 1)
    else:
        beat_alignment = 75.0  # neutral when no music beat grid supplied

    overall = round(
        0.25 * diversity_score
        + 0.20 * usability_score
        + 0.15 * pacing_consistency
        + 0.15 * hook_strength
        + 0.15 * repetition_score
        + 0.10 * beat_alignment,
        1,
    )
    return {
        "diversity_score": diversity_score,
        "beat_alignment": beat_alignment,
        "pacing_consistency": pacing_consistency,
        "usability_score": usability_score,
        "hook_strength": hook_strength,
        "repetition_penalty": repetition_score,
        "overall_score": overall,
    }


class EditorialDirector:
    """Builds a sequence-reasoned, strictly validated EditPlanSchema from an EditorialStrategy + FootageIndex."""

    @classmethod
    def build_edit_plan(
        cls,
        project_dir: Path,
        index: FootageIndex,
        strategy: EditorialStrategySchema,
        *,
        brief: CreativeBriefSchema | None = None,
        timeline_name: str | None = None,
        target_bin: str = "Master",
        music_path: str | None = None,
        snap_to_beat: bool = False,
        fps: float | None = None,
    ) -> dict[str, Any]:
        """Select shots beat-by-beat, assemble a validated EditPlanSchema, and persist edit-plan.json."""
        preset = PLATFORM_PRESETS.get(strategy.platform, PLATFORM_PRESETS["instagram_reel"])
        tl_fps = float(fps or preset["fps"])
        width = 1080 if strategy.aspect_ratio == "9:16" else 1920
        height = 1920 if strategy.aspect_ratio == "9:16" else 1080

        diversity = DiversityMemory(cooldown_slots=2, min_temporal_gap_secs=2.5)
        placed_shots: list[dict[str, Any]] = []
        beat_decisions: list[dict[str, Any]] = []
        rec_cursor_frames = 0
        slot_index = 0
        prev_shot: dict[str, Any] | None = None

        for beat in strategy.beats:
            remaining = float(beat.target_duration_sec)
            p_min, p_max = beat.pacing_range_sec
            ideal_shot_dur = round(0.5 * (p_min + p_max), 2)
            beat_shots: list[str] = []

            while remaining >= 0.45:
                # Choose shot duration fitting remaining beat budget cleanly
                if remaining <= p_max * 1.15:
                    desired_dur = round(remaining, 3)
                else:
                    desired_dur = min(round(remaining - p_min * 0.5, 3), ideal_shot_dur)
                    desired_dur = max(p_min, desired_dur)

                cands = ShotSelector.select_candidates_for_beat(
                    index,
                    beat,
                    target_aspect=strategy.aspect_ratio,
                    desired_dur=desired_dur,
                    slot_index=slot_index,
                    diversity=diversity,
                    prev_shot=prev_shot,
                    limit=6,
                )
                usable = [c for c in cands if not c["rejected"]]
                if not usable:
                    break

                chosen = usable[0]
                seg = chosen["segment"]
                u_start = float(chosen["use_start_sec"])
                u_end = float(chosen["use_end_sec"])
                actual_dur = round(max(0.25, u_end - u_start), 4)

                src_fps = float(seg.get("source_fps") or tl_fps)
                src_start_f = sec_to_frame(u_start, src_fps)
                src_end_f = max(src_start_f, sec_to_frame(u_end, src_fps) - 1)
                rec_frames = max(1, int(round(actual_dur * tl_fps)))

                shot_dict = {
                    "clip_name": seg["file_name"],
                    "file_path": seg["file_path"],
                    "asset_id": seg["asset_id"],
                    "segment_id": seg["segment_id"],
                    "source_start_sec": u_start,
                    "source_end_sec": u_end,
                    "source_start": src_start_f,
                    "source_end": src_end_f,
                    "source_fps": src_fps,
                    "record_start": rec_cursor_frames,
                    "track_index": 1,
                    "beat_name": beat.name,
                    "shot_role": beat.desired_shot_roles[0] if beat.desired_shot_roles else "broll",
                    "rationale": chosen["rationale"],
                    "confidence": round(min(1.0, max(0.1, chosen["composite_score"])), 3),
                    "factor_breakdown": chosen["factors"],
                    "_luma_mean": (seg.get("technical") or {}).get("luma_mean"),
                }

                diversity.record_use(str(seg["asset_id"]), slot_index, u_start, u_end)
                placed_shots.append(shot_dict)
                beat_shots.append(str(seg["segment_id"]))
                prev_shot = shot_dict
                rec_cursor_frames += rec_frames
                remaining = round(remaining - actual_dur, 4)
                slot_index += 1

            beat_decisions.append({
                "beat": beat.name,
                "target_sec": beat.target_duration_sec,
                "selected_segments": beat_shots,
                "title_or_graphic": beat.title_or_graphic,
                "audio_event": beat.audio_event,
            })

        # Strip internal helper keys before saving
        clean_shots = [{k: v for k, v in s.items() if not k.startswith("_")} for s in placed_shots]

        plan: dict[str, Any] = {
            "platform": strategy.platform,
            "timeline_name": timeline_name or f"AI_{strategy.working_title[:28].replace(' ', '_')}",
            "target_bin": target_bin,
            "width": width,
            "height": height,
            "fps": tl_fps,
            "pacing": "cinematic" if (brief and "cinematic" in brief.tone.lower()) else "balanced",
            "rebuild": False,
            "snap_to_beat": snap_to_beat,
            "music_path": music_path,
            "subtitle_language": brief.language if brief else "English",
            "target_lufs": -14.0,
            "music_bed_db": -16.0,
            "shots": clean_shots,
            "editorial_meta": {
                "working_title": strategy.working_title,
                "target_duration_sec": strategy.target_duration_sec,
                "aspect_ratio": strategy.aspect_ratio,
                "beat_decisions": beat_decisions,
                "approval_status": "draft",
                "generated_at": datetime.now().isoformat(timespec="seconds"),
            },
        }

        validation = validate_edit_plan_strict(
            plan,
            index=index,
            target_duration_sec=strategy.target_duration_sec,
        )
        quality = score_plan_quality(plan)
        plan["validation"] = validation
        plan["quality_report"] = quality

        out_path = project_dir / "edit-plan.json"
        TimelineBuilder.save_plan(plan, out_path)
        (project_dir / "editorial_report.json").write_text(
            json.dumps(
                {"validation": validation, "quality_report": quality, "beat_decisions": beat_decisions},
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        return {
            "plan_path": str(out_path),
            "plan": plan,
            "validation": validation,
            "quality_report": quality,
        }
