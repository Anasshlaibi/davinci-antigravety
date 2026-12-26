"""Phase 3 Shot Selection Engine: transparent multi-factor scoring and DiversityMemory."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .footage_index import FootageIndex
from .schemas import NarrativeBeatSchema


@dataclass
class ClipUsageRecord:
    """Tracks how often and which source windows of an asset have been placed."""

    times_used: int = 0
    last_used_slot: int = -99
    used_windows: list[tuple[float, float]] = field(default_factory=list)


class DiversityMemory:
    """Prevents repetitive asset/window reuse across sequential edit slots.

    Returns a bounded multiplier in [0.05, 1.0].
    """

    def __init__(
        self,
        *,
        cooldown_slots: int = 2,
        min_temporal_gap_secs: float = 2.5,
        frequency_decay: float = 0.65,
        consecutive_penalty: float = 0.15,
    ) -> None:
        self.cooldown_slots = cooldown_slots
        self.min_temporal_gap_secs = min_temporal_gap_secs
        self.frequency_decay = frequency_decay
        self.consecutive_penalty = consecutive_penalty
        self._records: dict[str, ClipUsageRecord] = {}

    def record_use(self, asset_id: str, slot_index: int, start_sec: float, end_sec: float) -> None:
        rec = self._records.setdefault(asset_id, ClipUsageRecord())
        rec.times_used += 1
        rec.last_used_slot = slot_index
        rec.used_windows.append((start_sec, end_sec))

    def has_window_overlap(self, asset_id: str, start_sec: float, end_sec: float) -> bool:
        rec = self._records.get(asset_id)
        if not rec:
            return False
        for us, ue in rec.used_windows:
            if min(end_sec, ue) - max(start_sec, us) > 0.15:
                return True
        return False

    def next_unused_window(
        self,
        asset_id: str,
        seg_start: float,
        seg_end: float,
        desired_dur: float,
    ) -> tuple[float, float] | None:
        """Find the first non-overlapping sub-window of length up to `desired_dur` inside `[seg_start, seg_end]`."""
        cand_start = seg_start
        while cand_start + 0.4 <= seg_end:
            cand_end = min(seg_end, cand_start + desired_dur)
            if not self.has_window_overlap(asset_id, cand_start, cand_end):
                return round(cand_start, 4), round(cand_end, 4)
            cand_start += max(0.5, desired_dur * 0.5)
        return None

    def penalty_multiplier(
        self,
        asset_id: str,
        slot_index: int,
        start_sec: float,
        end_sec: float,
    ) -> float:
        rec = self._records.get(asset_id)
        if not rec:
            return 1.0

        mult = self.frequency_decay ** rec.times_used
        slot_gap = slot_index - rec.last_used_slot
        if slot_gap <= 1:
            mult *= self.consecutive_penalty
        elif slot_gap <= self.cooldown_slots:
            mult *= 0.45

        for us, ue in rec.used_windows:
            overlap = min(end_sec, ue) - max(start_sec, us)
            if overlap > 0.15:
                return 0.05
            gap = min(abs(start_sec - ue), abs(us - end_sec))
            if gap < self.min_temporal_gap_secs:
                mult *= 0.4

        return round(max(0.05, min(1.0, mult)), 4)


class ShotSelector:
    """Retrieves and transparently scores candidate segments for each narrative beat."""

    @staticmethod
    def _score_candidate(
        seg: dict[str, Any],
        beat: NarrativeBeatSchema,
        *,
        target_aspect: str,
        desired_dur: float,
        slot_index: int,
        diversity: DiversityMemory,
        prev_shot: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        tech = seg.get("technical") or {}
        sem = seg.get("semantic") or {}
        flags = set(tech.get("usability_flags") or [])

        # 1. Technical usability [0..1]
        sharp = float(tech["sharpness"]) if tech.get("sharpness") is not None else 0.5
        luma = float(tech["luma_mean"]) if tech.get("luma_mean") is not None else 110.0
        luma_ok = 1.0 if 35.0 <= luma <= 215.0 else 0.45
        flag_pen = 0.0
        if "black_frames" in flags or "frozen" in flags:
            flag_pen += 0.65
        if "dark" in flags or "overexposed" in flags:
            flag_pen += 0.25
        if "micro_shot" in flags:
            flag_pen += 0.35
        usability = round(max(0.05, min(1.0, (0.55 * sharp + 0.45 * luma_ok) - flag_pen)), 4)

        # 2. Aspect-ratio fit [0..1]
        seg_ar = str(tech.get("aspect_ratio") or "unknown")
        aspect_fit = 1.0 if seg_ar == target_aspect else (0.55 if seg_ar != "unknown" else 0.5)

        # 3. Duration fit [0..1] (segment must be at least desired_dur to avoid looping/stretching)
        seg_dur = float(seg.get("duration_sec") or 0.0)
        if seg_dur >= desired_dur:
            # Slight preference for segments that aren't massively longer without being trimmed
            duration_fit = 1.0 if seg_dur <= desired_dur * 6.0 else 0.85
        elif seg_dur >= desired_dur * 0.65:
            duration_fit = round(seg_dur / max(0.1, desired_dur), 4)
        else:
            duration_fit = 0.15

        # 4. Semantic / editorial role relevance [0..1]
        role = str(sem.get("role") or "").lower()
        scale = str(sem.get("shot_scale") or "").lower()
        relevance = 0.55
        if role and role in [r.lower() for r in beat.desired_shot_roles]:
            relevance += 0.25
        if scale and scale in [s.lower() for s in beat.desired_shot_scales]:
            relevance += 0.15
        if float(seg.get("score") or 0.0) > 0:
            relevance = min(1.0, relevance + 0.05)
        relevance = round(min(1.0, relevance), 4)

        # 5. Continuity with previous shot [0..1]
        continuity = 0.85
        if prev_shot is not None:
            prev_luma = prev_shot.get("_luma_mean")
            if prev_luma is not None and tech.get("luma_mean") is not None:
                diff = abs(float(tech["luma_mean"]) - float(prev_luma))
                continuity = round(max(0.35, 1.0 - (diff / 220.0)), 4)
            if prev_shot.get("asset_id") == seg.get("asset_id"):
                continuity = round(continuity * 0.4, 4)

        # 6. Pick unused sub-window & compute diversity multiplier [0.05..1.0]
        seg_start = float(seg["start_sec"])
        seg_end = float(seg["end_sec"])
        unused = diversity.next_unused_window(str(seg["asset_id"]), seg_start, seg_end, desired_dur)
        if unused is not None:
            use_start, use_end = unused
        else:
            use_start = seg_start
            use_end = min(seg_end, seg_start + desired_dur)
        div_mult = diversity.penalty_multiplier(str(seg["asset_id"]), slot_index, use_start, use_end)

        # Weighted transparent composite (preserving all individual factors)
        base_score = (
            0.28 * usability
            + 0.24 * aspect_fit
            + 0.20 * duration_fit
            + 0.16 * relevance
            + 0.12 * continuity
        )
        composite = round(base_score * div_mult, 4)

        reasons: list[str] = []
        if "black_frames" in flags:
            reasons.append("contains black frames")
        if "frozen" in flags:
            reasons.append("contains frozen frames")
        if seg_dur < 0.4:
            reasons.append("too short (<0.4s)")
        if diversity.has_window_overlap(str(seg["asset_id"]), use_start, use_end):
            reasons.append("source range already used")

        rationale = (
            f"Beat '{beat.name}': {seg['file_name']} [{use_start:.2f}-{use_end:.2f}s] "
            f"({seg_ar}, sharp={sharp:.2f}, usability={usability:.2f}, div={div_mult:.2f})"
        )

        return {
            "segment": seg,
            "use_start_sec": round(use_start, 4),
            "use_end_sec": round(use_end, 4),
            "factors": {
                "usability": usability,
                "aspect_fit": aspect_fit,
                "duration_fit": duration_fit,
                "relevance": relevance,
                "continuity": continuity,
                "diversity_multiplier": div_mult,
            },
            "composite_score": composite,
            "rejected": bool(reasons),
            "rejected_reasons": reasons,
            "rationale": rationale,
        }

    @classmethod
    def select_candidates_for_beat(
        cls,
        index: FootageIndex,
        beat: NarrativeBeatSchema,
        *,
        target_aspect: str,
        desired_dur: float,
        slot_index: int,
        diversity: DiversityMemory,
        prev_shot: dict[str, Any] | None = None,
        limit: int = 8,
    ) -> list[dict[str, Any]]:
        """Retrieve and score candidate segments for a beat, preserving factor breakdowns."""
        query_hint = " ".join(beat.search_hints[:4]) if beat.search_hints else None

        # Try text-guided native-aspect search first, then broaden smoothly to full video pool
        pool = index.search(
            query=query_hint,
            media_kind="video",
            aspect_ratio=target_aspect,
            min_duration=0.4,
            exclude_flags=["black_frames", "frozen"],
            limit=40,
        )
        if len(pool) < 6:
            broad_native = index.search(
                media_kind="video",
                aspect_ratio=target_aspect,
                min_duration=0.4,
                exclude_flags=["black_frames", "frozen"],
                limit=60,
            )
            seen = {s["segment_id"] for s in pool}
            pool.extend(s for s in broad_native if s["segment_id"] not in seen)

        if len(pool) < 4:
            broad_any = index.search(
                media_kind="video",
                min_duration=0.4,
                exclude_flags=["black_frames", "frozen"],
                limit=60,
            )
            seen = {s["segment_id"] for s in pool}
            pool.extend(s for s in broad_any if s["segment_id"] not in seen)

        scored = [
            cls._score_candidate(
                seg,
                beat,
                target_aspect=target_aspect,
                desired_dur=desired_dur,
                slot_index=slot_index,
                diversity=diversity,
                prev_shot=prev_shot,
            )
            for seg in pool
        ]
        # Prefer non-rejected candidates sorted by composite_score
        scored.sort(key=lambda c: (not c["rejected"], c["composite_score"]), reverse=True)
        return scored[: max(1, limit)]
