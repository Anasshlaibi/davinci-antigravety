"""Phase 2 tests: Creative Director (Brief, Treatment, Editorial Strategy) & Reference-Film Analyzer."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest
from app.server import PROJECTS_DIR, app
from core.director_agent import DirectorAgent
from core.reference_analyzer import ReferenceAnalyzer
from fastapi.testclient import TestClient


def _make_reference_video(out_path: Path) -> Path:
    """Create a 4-second synthetic reference video with 2 distinct shots and rhythmic audio."""
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=24:duration=2",
            "-f", "lavfi", "-i", "color=c=navy:size=320x180:rate=24:duration=2",
            "-f", "lavfi", "-i", "sine=frequency=220:duration=4",
            "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0[v]",
            "-map", "[v]", "-map", "2:a",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
            str(out_path),
        ],
        check=True,
        timeout=60,
    )
    return out_path


def test_reference_analyzer_and_cache(tmp_path: Path):
    ref_vid = _make_reference_video(tmp_path / "ref_commercial.mp4")
    cache_dir = tmp_path / "refs_cache"

    rb = ReferenceAnalyzer.analyze_reference_video(ref_vid, cache_dir=cache_dir)
    assert rb.source_name == "ref_commercial.mp4"
    assert rb.fingerprint.startswith("f1-")
    assert rb.aspect_ratio == "16:9"
    assert rb.shot_count >= 2
    assert rb.cuts_per_minute > 0
    assert len(rb.pacing_curve) == 3
    assert rb.color_and_lighting["dominant_hex"].startswith("#")
    assert len(rb.abstract_principles) >= 2

    # Second run must hit cache without calling probe_media
    with patch("core.reference_analyzer.probe_media", side_effect=AssertionError("Should use cache!")):
        rb_cached = ReferenceAnalyzer.analyze_reference_video(ref_vid, cache_dir=cache_dir)
    assert rb_cached.fingerprint == rb.fingerprint
    assert rb_cached.shot_count == rb.shot_count


def test_creative_director_staged_pipeline_and_gate1(tmp_path: Path):
    ref_vid = _make_reference_video(tmp_path / "ref.mp4")
    rb = ReferenceAnalyzer.analyze_reference_video(ref_vid, cache_dir=tmp_path / "creative" / "refs_cache")

    footage_report = {
        "indexed_assets": 67,
        "total_segments": 89,
        "total_duration_sec": 1826.69,
        "by_aspect_ratio": {"9:16": 45, "16:9": 22},
        "vfr_assets": 0,
        "error_assets": 0,
    }

    # 1. Creative Brief with explicit visible assumptions
    brief = DirectorAgent.build_creative_brief(
        {
            "purpose_and_message": "Create a 30-second premium cinematic commercial for a professional cinema camera.",
            "product_or_subject": "Cinema Camera",
            "aspect_ratio": "16:9",
            "things_to_avoid": ["stock clichés"],
        },
        footage_report=footage_report,
    )
    assert brief.target_duration_sec == 30.0
    assert brief.tone == "premium cinematic"
    assert len(brief.assumptions) >= 3  # duration, platform, language, audience, etc.

    # 2. 12-part Grounded Treatment
    treatment = DirectorAgent.generate_treatment(
        tmp_path,
        brief,
        footage_report=footage_report,
        reference_breakdowns=[rb],
        use_ollama=False,
    )
    assert treatment.approval_status == "draft"
    assert "Cinema Camera" in treatment.creative_premise
    assert treatment.footage_grounding["indexed_assets"] == 67
    assert treatment.footage_grounding["matching_aspect_clips"] == 22
    assert "ref.mp4" in treatment.reference_analysis
    assert any("Mixed orientations" in r for r in treatment.practical_constraints_and_risks)
    assert any("stock clichés" in r for r in treatment.practical_constraints_and_risks)

    # 3. Editorial Strategy summing cleanly to target_duration_sec
    strategy = DirectorAgent.generate_editorial_strategy(
        tmp_path, brief, treatment, reference_breakdowns=[rb]
    )
    assert len(strategy.beats) == 5
    total_beat_dur = round(sum(b.target_duration_sec for b in strategy.beats), 3)
    assert total_beat_dur == pytest.approx(30.0, abs=0.05)
    assert strategy.beats[0].start_sec == 0.0
    assert strategy.beats[-1].end_sec == pytest.approx(30.0, abs=0.05)
    for i in range(1, len(strategy.beats)):
        assert strategy.beats[i].start_sec == pytest.approx(strategy.beats[i - 1].end_sec, abs=0.01)

    # 4. Gate 1 Human Approval
    approved = DirectorAgent.approve_creative_package(tmp_path, approved=True, feedback="Looks strong, proceed.")
    assert approved["approval_status"] == "approved"
    loaded = DirectorAgent.load_creative_package(tmp_path)
    assert loaded["treatment"]["approval_status"] == "approved"
    assert loaded["editorial_strategy"]["approval_status"] == "approved"
    assert len(loaded["references"]) == 1


def test_creative_phase2_endpoints(tmp_path: Path):
    ref_vid = _make_reference_video(tmp_path / "ref_api.mp4")
    slug = "_pytest-phase2-creative"
    proj_dir = PROJECTS_DIR / slug
    if proj_dir.exists():
        shutil.rmtree(proj_dir, ignore_errors=True)

    try:
        client = TestClient(app)

        # 1. Analyze reference video
        r_ref = client.post(
            f"/api/projects/{slug}/creative/reference",
            json={"video_path": str(ref_vid)},
        )
        assert r_ref.status_code == 200
        assert r_ref.json()["reference"]["shot_count"] >= 2

        # 2. Generate treatment + editorial strategy
        r_tr = client.post(
            f"/api/projects/{slug}/creative/treatment",
            json={
                "brief": {
                    "purpose_and_message": "30-second premium cinematic commercial for a cinema camera",
                    "product_or_subject": "Pro Cinema Camera",
                    "target_duration_sec": 30.0,
                    "aspect_ratio": "16:9",
                },
                "use_ollama": False,
            },
        )
        assert r_tr.status_code == 200
        body = r_tr.json()
        assert body["treatment"]["approval_status"] == "draft"
        assert "ref_api.mp4" in body["treatment"]["reference_analysis"]
        assert len(body["editorial_strategy"]["beats"]) == 5

        # 3. Approve (Gate 1)
        r_app = client.post(
            f"/api/projects/{slug}/creative/approve",
            json={"approved": True, "feedback": "Approved for Phase 3"},
        )
        assert r_app.status_code == 200
        assert r_app.json()["approval_status"] == "approved"

        # 4. GET creative package
        r_get = client.get(f"/api/projects/{slug}/creative")
        assert r_get.status_code == 200
        pkg = r_get.json()
        assert pkg["treatment"]["approval_status"] == "approved"
        assert len(pkg["references"]) == 1
    finally:
        if proj_dir.exists():
            shutil.rmtree(proj_dir, ignore_errors=True)
