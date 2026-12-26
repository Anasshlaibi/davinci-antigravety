"""Phase 5 tests: RenderEvaluator technical defect detection, cut contact sheets, InspectionGuard, and API."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from app.server import PROJECTS_DIR, app
from core.render_evaluator import InspectionGuard, RenderEvaluator
from fastapi.testclient import TestClient


def _run_ffmpeg(args: list[str]) -> None:
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args], check=True, timeout=60)


def test_inspection_guard_quantizes_and_deduplicates():
    g = InspectionGuard(fps=25.0, duration_sec=10.0, max_samples=5)
    # 1.001 and 1.005 both quantize to frame 25 (1.0s)
    times = g.filter_times([1.001, 1.005, 2.0, 2.002, 5.0])
    assert len(times) == 3
    assert times[0] == 1.0
    assert times[1] == 2.0
    assert times[2] == 5.0


def test_render_evaluator_detects_injected_defects_and_passes_clean_render(tmp_path: Path):
    # 1. Render WITH injected defects: 1.5s motion -> 1.0s pure black -> 1.5s frozen static color, no audio
    defective = tmp_path / "defective_render.mp4"
    _run_ffmpeg([
        "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=25:duration=1.5",
        "-f", "lavfi", "-i", "color=c=black:size=320x180:rate=25:duration=1.0",
        "-f", "lavfi", "-i", "color=c=blue:size=320x180:rate=25:duration=1.5",
        "-filter_complex", "[0:v][1:v][2:v]concat=n=3:v=1:a=0[v]",
        "-map", "[v]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-an",
        str(defective),
    ])

    qc_dir = tmp_path / "qc_defective"
    rep = RenderEvaluator.evaluate_render(
        defective,
        out_dir=qc_dir,
        expected_duration_sec=4.0,
        expected_aspect_ratio="16:9",
        expect_audio=True,
        revision_cycle=1,
    )
    assert rep["passed"] is False
    codes = {i["code"] for i in rep["issues"]}
    assert "black_frames" in codes
    assert "frozen_frames" in codes
    assert "missing_audio_stream" in codes
    assert rep["revision_plan"]["approval_status"] == "draft"
    assert rep["revision_plan"]["auto_revision_allowed"] is True
    assert rep["cut_contact_sheet"] is not None
    assert Path(rep["cut_contact_sheet"]).is_file()

    # Revision cycle cap check
    rep_capped = RenderEvaluator.evaluate_render(
        defective,
        expect_audio=True,
        generate_cut_sheet=False,
        revision_cycle=3,
        max_cycles=2,
    )
    assert rep_capped["revision_plan"]["auto_revision_allowed"] is False

    # 2. Clean render: 3s animated testsrc2 + -14 LUFS sine audio
    clean = tmp_path / "clean_render.mp4"
    _run_ffmpeg([
        "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=25:duration=3",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=3",
        "-af", "volume=-12dB",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
        str(clean),
    ])

    rep_clean = RenderEvaluator.evaluate_render(
        clean,
        expected_duration_sec=3.0,
        expected_aspect_ratio="16:9",
        expect_audio=True,
        generate_cut_sheet=False,
    )
    assert rep_clean["passed"] is True
    assert rep_clean["objective_error_count"] == 0

    # 3. API endpoint check
    slug = "_pytest-phase5-qc"
    proj_dir = PROJECTS_DIR / slug
    if proj_dir.exists():
        shutil.rmtree(proj_dir, ignore_errors=True)
    try:
        client = TestClient(app)
        r = client.post(
            f"/api/projects/{slug}/render/evaluate",
            json={"render_path": str(defective), "expected_duration_sec": 4.0, "expect_audio": True},
        )
        assert r.status_code == 200
        assert r.json()["report"]["passed"] is False
    finally:
        if proj_dir.exists():
            shutil.rmtree(proj_dir, ignore_errors=True)
