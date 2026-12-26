"""Phase 3 tests: ShotSelector, DiversityMemory, EditorialDirector, strict EDL validation, and quality scoring."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from app.server import PROJECTS_DIR, app
from core.director_agent import DirectorAgent
from core.editorial_director import EditorialDirector, score_plan_quality, validate_edit_plan_strict
from core.footage_index import FootageIndex
from core.shot_selector import DiversityMemory
from fastapi.testclient import TestClient


def _make_clips(media_dir: Path, count: int = 8) -> None:
    media_dir.mkdir(parents=True, exist_ok=True)
    for i in range(count):
        out = media_dir / f"cam_shot_{i:02d}.mp4"
        hue_deg = i * 42
        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=25:duration=5",
                "-vf", f"hue=h={hue_deg}",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-an",
                str(out),
            ],
            check=True,
            timeout=60,
        )


def test_diversity_memory_penalizes_repeats_and_overlaps():
    dm = DiversityMemory(cooldown_slots=2, min_temporal_gap_secs=2.5)
    assert dm.penalty_multiplier("a1", 0, 0.0, 2.0) == 1.0

    dm.record_use("a1", 0, 0.0, 2.0)
    # Consecutive slot with overlapping window -> heavily penalized
    assert dm.has_window_overlap("a1", 0.5, 2.5) is True
    assert dm.penalty_multiplier("a1", 1, 0.5, 2.5) == 0.05
    # Non-overlapping window 5s later after cooldown -> mild frequency decay only
    later_mult = dm.penalty_multiplier("a1", 4, 6.0, 8.0)
    assert 0.5 < later_mult < 1.0


def test_strict_validation_catches_bad_ranges_and_overlaps():
    bad_plan = {
        "platform": "youtube_16_9",
        "fps": 25.0,
        "shots": [
            {"clip_name": "a.mp4", "source_start_sec": 2.0, "source_end_sec": 1.0, "record_start": 0, "track_index": 1},
            {"clip_name": "b.mp4", "source_start_sec": -1.0, "source_end_sec": 2.0, "record_start": 10, "track_index": 1},
        ],
    }
    res = validate_edit_plan_strict(bad_plan)
    assert res["valid"] is False
    assert len(res["errors"]) >= 2


def test_editorial_director_builds_valid_30s_plan_and_endpoint(tmp_path: Path):
    media_dir = tmp_path / "footage"
    _make_clips(media_dir, count=8)

    slug = "_pytest-phase3-editorial"
    proj_dir = PROJECTS_DIR / slug
    if proj_dir.exists():
        shutil.rmtree(proj_dir, ignore_errors=True)

    try:
        index = FootageIndex(proj_dir / "media_index")
        index.ingest_folder(media_dir, max_workers=2, generate_contact_sheets=False)
        report = index.get_report()

        brief = DirectorAgent.build_creative_brief(
            {
                "purpose_and_message": "Create a 30-second premium cinematic commercial for a cinema camera.",
                "product_or_subject": "Cinema Camera",
                "target_duration_sec": 30.0,
                "aspect_ratio": "16:9",
                "platform": "youtube_16_9",
            },
            footage_report=report,
        )
        treatment = DirectorAgent.generate_treatment(proj_dir, brief, footage_report=report)
        strategy = DirectorAgent.generate_editorial_strategy(proj_dir, brief, treatment)

        res = EditorialDirector.build_edit_plan(proj_dir, index, strategy, brief=brief, fps=25.0)
        assert res["validation"]["valid"] is True
        assert res["validation"]["errors"] == []
        assert res["validation"]["shot_count"] >= 6
        assert 27.0 <= res["validation"]["total_duration_sec"] <= 33.0
        assert res["quality_report"]["diversity_score"] >= 50.0
        assert res["quality_report"]["overall_score"] >= 60.0
        assert (proj_dir / "edit-plan.json").is_file()

        # Verify every shot has asset_id, valid source range, rationale, and factor_breakdown
        for sh in res["plan"]["shots"]:
            assert sh["asset_id"]
            assert sh["source_end_sec"] > sh["source_start_sec"]
            assert sh["rationale"]
            assert "usability" in sh["factor_breakdown"]

        # Verify FastAPI endpoint
        client = TestClient(app)
        r_api = client.post(f"/api/projects/{slug}/editorial/plan", json={"fps": 25.0})
        assert r_api.status_code == 200
        assert r_api.json()["success"] is True

        # Standalone quality check
        q = score_plan_quality(res["plan"])
        assert q["overall_score"] > 0
    finally:
        if proj_dir.exists():
            shutil.rmtree(proj_dir, ignore_errors=True)
