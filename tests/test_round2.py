"""Round 2 tests — one test group per numbered fix."""

from __future__ import annotations

from core.timeline_builder import TimelineBuilder, compute_plan_hash
from tests.test_phase1 import FakeClip, make_fake_bridge


def test_item1_compute_plan_hash_only_assembly_keys_and_plan_changed():
    base = {
        "platform": "instagram_reel",
        "timeline_name": "R2_TL",
        "target_bin": "Master",
        "pacing": "fast_reel",
        "fps": 24.0,
        "width": 1080,
        "height": 1920,
        "shots": [{"clip_name": "A.mp4", "source_start": 0, "source_end": 23}],
        "snap_to_beat": False,
    }
    # Non-assembly keys (notes, subtitle_language, client_id, ui state) must not change hash
    with_extras = {
        **base,
        "client_id": "town-team",
        "subtitle_language": "Darija",
        "notes": "Ignore me",
        "target_lufs": -14.0,
    }
    assert compute_plan_hash(base) == compute_plan_hash(with_extras)

    # Assembly key change must change hash
    changed = {**base, "pacing": "cinematic"}
    assert compute_plan_hash(changed) != compute_plan_hash(base)

    # Build initial timeline, then call with changed assembly plan and rebuild=False
    clips = [FakeClip("A.mp4", "u1", ctype="Video", fps="24.0")]
    bridge, proj = make_fake_bridge(clips)
    builder = TimelineBuilder(bridge)

    r1 = builder.build_from_plan(base, backup_first=False)
    assert r1["success"] is True

    r2 = builder.build_from_plan(changed, backup_first=False)
    assert r2["success"] is False
    assert r2["plan_changed"] is True
    assert "plan_changed: pass rebuild" in r2["reason"]
    assert len(proj.GetMediaPool().append_calls) == 1
