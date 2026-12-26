"""Phase 4 tests: recursive bins, fail-fast missing clips, readback verification, version info, and OTIO export."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from core.otio_export import export_plan_to_otio
from core.resolve_bridge import ResolveBridge
from core.timeline_builder import TimelineBuilder
from tests.test_phase1 import FakeClip, make_fake_bridge


def test_recursive_bin_listing_and_lookup():
    leaf_clip = MagicMock()
    leaf_clip.GetName.return_value = "C001.MOV"

    leaf = MagicMock()
    leaf.GetName.return_value = "Day1"
    leaf.GetClipList.return_value = [leaf_clip]
    leaf.GetSubFolderList.return_value = []

    mid = MagicMock()
    mid.GetName.return_value = "B-Roll"
    mid.GetClipList.return_value = []
    mid.GetSubFolderList.return_value = [leaf]

    root = MagicMock()
    root.GetName.return_value = "Master"
    root.GetClipList.return_value = []
    root.GetSubFolderList.return_value = [mid]

    mp = MagicMock()
    mp.GetRootFolder.return_value = root
    proj = MagicMock()
    proj.GetMediaPool.return_value = mp

    bridge = ResolveBridge()
    bins = bridge.list_bins(proj)
    paths = [b["path"] for b in bins]
    assert paths == ["Master", "Master/B-Roll", "Master/B-Roll/Day1"]

    # Both flat leaf name and full path resolve cleanly
    assert TimelineBuilder._find_bin(mp, "Day1") is leaf
    assert TimelineBuilder._find_bin(mp, "Master/B-Roll/Day1") is leaf


def test_strict_missing_clips_and_readback_verification():
    bridge, state = make_fake_bridge([FakeClip("ShotA.mp4", "u1", fps=25.0)])
    builder = TimelineBuilder(bridge)

    # strict_missing_clips=True fails fast before AppendToTimeline
    with pytest.raises(RuntimeError, match="Missing clips"):
        builder.build_from_plan(
            {
                "platform": "youtube_16_9",
                "timeline_name": "Strict_TL",
                "shots": [
                    {"clip_name": "ShotA.mp4", "source_start_sec": 0.0, "source_end_sec": 2.0},
                    {"clip_name": "NonExistent.mp4", "source_start_sec": 0.0, "source_end_sec": 2.0},
                ],
            },
            backup_first=False,
            strict_missing_clips=True,
        )

    # Valid build returns post-build readback verification
    res = builder.build_from_plan(
        {
            "platform": "youtube_16_9",
            "timeline_name": "Verified_TL",
            "shots": [{"clip_name": "ShotA.mp4", "source_start_sec": 0.0, "source_end_sec": 2.0}],
        },
        backup_first=False,
        strict_missing_clips=True,
    )
    assert res["success"] is True
    assert res["missing_clips"] == []
    assert res["verification"]["verified"] is True
    assert res["verification"]["actual_v1_count"] == 1


def test_resolve_bridge_get_version_info():
    bridge = ResolveBridge()
    assert bridge.get_version_info() == {"connected": False, "product": None, "version": None}

    fake_r = MagicMock()
    fake_r.GetProductName.return_value = "DaVinci Resolve Studio"
    fake_r.GetVersionString.return_value = "20.1.0"
    bridge._resolve = fake_r
    info = bridge.get_version_info()
    assert info["connected"] is True
    assert info["product"] == "DaVinci Resolve Studio"
    assert info["version"] == "20.1.0"


def test_export_plan_to_otio(tmp_path: Path):
    plan = {
        "platform": "youtube_16_9",
        "timeline_name": "Cinema_Commercial_v1",
        "fps": 25.0,
        "shots": [
            {
                "clip_name": "DJI_001.MP4",
                "file_path": str(tmp_path / "DJI_001.MP4"),
                "asset_id": "a_1234",
                "segment_id": "a_1234_s000",
                "source_start_sec": 1.0,
                "source_end_sec": 3.5,
                "source_fps": 25.0,
                "track_index": 1,
                "shot_role": "opening",
                "rationale": "Strong wide establishing frame",
                "confidence": 0.88,
            }
        ],
    }
    out = export_plan_to_otio(plan, tmp_path / "commercial.otio")
    assert out.is_file()
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["OTIO_SCHEMA"] == "Timeline.1"
    assert data["name"] == "Cinema_Commercial_v1"
    tracks = data["tracks"]["children"]
    assert len(tracks) == 1
    clip = tracks[0]["children"][0]
    assert clip["OTIO_SCHEMA"] == "Clip.2"
    assert clip["source_range"]["start_time"]["value"] == 25.0
    assert clip["source_range"]["duration"]["value"] == 62.5
    assert clip["media_reference"]["metadata"]["asset_id"] == "a_1234"
