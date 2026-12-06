"""Round 2 tests — one test group per numbered fix."""

from __future__ import annotations

from pathlib import Path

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


def test_item2_rebuild_deletes_only_own_marker_and_scoped_backup():
    clips = [FakeClip("A.mp4", "u1", ctype="Video", fps="24.0")]
    bridge, proj = make_fake_bridge(clips)
    tl = proj.GetCurrentTimeline()
    tl.GetStartFrame = lambda: 86400  # 01:00:00:00 timecode start
    deleted_custom = []

    def _del_by_custom(cd: str) -> bool:
        deleted_custom.append(cd)
        for fid, info in list(tl.markers.items()):
            if info.get("customData") == cd:
                del tl.markers[fid]
                return True
        return False

    tl.DeleteMarkerByCustomData = _del_by_custom
    # User's own Cyan marker must survive rebuild
    tl.AddMarker(120, "Cyan", "Client Note", "Keep this", 1, "user_note")

    backup_calls = []
    orig_backup = bridge.backup_active_timeline
    bridge.backup_active_timeline = lambda *a, **kw: backup_calls.append("backed_up") or orig_backup(*a, **kw)

    builder = TimelineBuilder(bridge)
    # 1. Creating a brand-new timeline must NOT back up the unrelated active timeline
    res_new = builder.build_from_plan(
        {"timeline_name": "Brand_New_TL", "shots": [{"clip_name": "A.mp4", "source_start": 0, "source_end": 23}]},
        backup_first=True,
    )
    assert res_new["success"] is True
    assert backup_calls == []

    # 2. Building + rebuilding existing "Main" timeline backs up ONLY Main and preserves user Cyan marker
    r1 = builder.build_from_plan(
        {"timeline_name": "Main", "shots": [{"clip_name": "A.mp4", "source_start": 0, "source_end": 23}]},
        backup_first=True,
    )
    assert r1["success"] is True
    assert len(backup_calls) == 1
    assert 0 in tl.markers  # offset 0, NOT 86400

    r2 = builder.build_from_plan(
        {
            "timeline_name": "Main",
            "pacing": "cinematic",
            "rebuild": True,
            "shots": [{"clip_name": "A.mp4", "source_start": 0, "source_end": 47}],
        },
        backup_first=True,
    )
    assert r2["success"] is True
    assert len(deleted_custom) == 1
    assert deleted_custom[0].startswith("plan_hash:")
    assert 120 in tl.markers  # user's Cyan marker preserved!


def test_item3_beat_detector_runs_before_run_locked(tmp_path: Path):
    from unittest.mock import patch
    from core.beat_detect import BeatDetector

    wav = tmp_path / "beat.wav"
    wav.write_bytes(b"RIFF")
    clips = [FakeClip("A.mp4", "u1", ctype="Video", fps="24.0")]
    bridge, proj = make_fake_bridge(clips)

    events: list[str] = []
    orig_run_locked = bridge.run_locked

    def _spy_run_locked(fn, *args, **kwargs):
        events.append("run_locked_enter")
        return orig_run_locked(fn, *args, **kwargs)

    def _spy_detect_beats(path):
        events.append("detect_beats")
        return {"beats_sec": [0.5, 1.0], "bpm": 120.0}

    bridge.run_locked = _spy_run_locked
    builder = TimelineBuilder(bridge)

    with patch.object(BeatDetector, "detect_beats", side_effect=_spy_detect_beats):
        res = builder.build_from_plan(
            {
                "timeline_name": "Beat_TL",
                "snap_to_beat": True,
                "music_path": str(wav),
                "shots": [{"clip_name": "A.mp4", "source_start": 0, "source_end": 10}],
            },
            backup_first=False,
        )

    assert res["success"] is True
    assert events[0] == "detect_beats"
    assert "run_locked_enter" in events
    assert events.index("detect_beats") < events.index("run_locked_enter")
