"""Phase 1 tests: media ingestion, FFprobe metadata, single-pass shot analysis, SQLite cache, and hybrid search."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import numpy as np
from app.server import PROJECTS_DIR, app
from core.footage_index import CancellationToken, FootageIndex, stable_asset_id
from core.media_ingest import compute_media_fingerprint, discover_media_files, probe_media
from core.shot_analysis import sec_to_frame
from fastapi.testclient import TestClient


def _run_ffmpeg(args: list[str]) -> None:
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args], check=True, timeout=60)


def _create_synthetic_media_folder(media_dir: Path) -> dict[str, Path]:
    """Generate a compact, realistic mixed-media folder using ffmpeg."""
    media_dir.mkdir(parents=True, exist_ok=True)
    sub = media_dir / "broll"
    sub.mkdir(exist_ok=True)

    # 1. Multi-scene 16:9 24fps clip with hard cut at 2.0s + sine audio
    multi_scene = media_dir / "multi_scene_24fps.mp4"
    _run_ffmpeg([
        "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=24:duration=2",
        "-f", "lavfi", "-i", "color=c=white:size=320x180:rate=24:duration=2",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=4",
        "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0[v]",
        "-map", "[v]", "-map", "2:a",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
        str(multi_scene),
    ])

    # 2. Vertical 9:16 30fps silent clip
    vertical = sub / "vertical_30fps_silent.mp4"
    _run_ffmpeg([
        "-f", "lavfi", "-i", "smptebars=size=180x320:rate=30:duration=2",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-an",
        str(vertical),
    ])

    # 3. Exact duplicate copy under a different filename
    dup = sub / "vertical_copy.mp4"
    shutil.copy2(vertical, dup)

    # 4. Still image
    still = media_dir / "hero_still.png"
    _run_ffmpeg([
        "-f", "lavfi", "-i", "testsrc=size=320x180:duration=1",
        "-frames:v", "1",
        str(still),
    ])

    # 5. Corrupt video file (must be handled gracefully without crashing ingest)
    corrupt = media_dir / "corrupt_clip.mp4"
    corrupt.write_bytes(b"NOT_A_VALID_MP4_STREAM_0000")

    return {
        "multi_scene": multi_scene,
        "vertical": vertical,
        "duplicate": dup,
        "still": still,
        "corrupt": corrupt,
    }


def test_fingerprint_discovery_and_timecode_math(tmp_path: Path):
    f1 = tmp_path / "a.mp4"
    f2 = tmp_path / "b.mp4"
    f3 = tmp_path / "c.mp4"
    f1.write_bytes(b"A" * 200_000 + b"B" * 200_000)
    f2.write_bytes(b"A" * 200_000 + b"B" * 200_000)
    f3.write_bytes(b"A" * 200_000 + b"C" * 200_000)

    fp1 = compute_media_fingerprint(f1)
    fp2 = compute_media_fingerprint(f2)
    fp3 = compute_media_fingerprint(f3)
    assert fp1.startswith("f1-")
    assert fp1 == fp2
    assert fp1 != fp3
    assert stable_asset_id(f1) != stable_asset_id(f2)

    assert sec_to_frame(2.0, 24.0) == 48
    assert sec_to_frame(1.5, 30.0) == 45
    assert sec_to_frame(0.0, 0.0) == 0

    # Discovery ignores hidden & media_index folders
    ignored = tmp_path / "media_index"
    ignored.mkdir()
    (ignored / "skip.mp4").write_bytes(b"x")
    found = discover_media_files(tmp_path, recursive=True)
    assert [p.name for p in found] == ["a.mp4", "b.mp4", "c.mp4"]


def test_ingest_shot_detection_cache_resume_and_hybrid_search(tmp_path: Path):
    media_dir = tmp_path / "footage"
    files = _create_synthetic_media_folder(media_dir)

    # Probe check
    p_multi = probe_media(files["multi_scene"])
    assert p_multi["media_kind"] == "video"
    assert p_multi["aspect_ratio"] == "16:9"
    assert abs(p_multi["avg_fps"] - 24.0) < 0.1
    assert p_multi["has_audio"] is True

    p_vert = probe_media(files["vertical"])
    assert p_vert["aspect_ratio"] == "9:16"
    assert p_vert["has_audio"] is False

    # 1. Partial run with mid-batch cancellation
    idx_dir = tmp_path / "index"
    index = FootageIndex(idx_dir)
    tok = CancellationToken()
    seen_progress: list[dict] = []

    def _cancel_after_two(prog: dict) -> None:
        seen_progress.append(prog)
        if prog["done"] >= 2:
            tok.cancel()

    res_partial = index.ingest_folder(
        media_dir,
        max_workers=1,
        cancel_token=tok,
        progress_cb=_cancel_after_two,
    )
    assert res_partial["cancelled"] is True
    assert res_partial["processed"] + res_partial["failed"] == 2
    assert len(seen_progress) >= 2

    # 2. Resume run — already-completed files are cached, remaining files processed
    res_resume = index.ingest_folder(media_dir, max_workers=2)
    assert res_resume["cancelled"] is False
    assert res_resume["total_files"] == 5
    assert res_resume["cached"] >= 1
    assert res_resume["failed"] == 1  # corrupt_clip.mp4
    assert len(res_resume["contact_sheets"]) == 1
    assert Path(res_resume["contact_sheets"][0]).is_file()

    # 3. Full cache hit on re-run of unchanged folder (all 4 valid files cached, 1 corrupt fails)
    res_cached = index.ingest_folder(media_dir, max_workers=2)
    assert res_cached["processed"] == 0
    assert res_cached["cached"] == 4
    assert res_cached["failed"] == 1
    assert res_cached["cache_hit_rate"] == 0.8

    report = index.get_report()
    assert report["indexed_assets"] == 4
    assert report["error_assets"] == 1
    assert report["duplicate_assets"] == 1
    assert report["total_segments"] >= 4

    # Verify multi-scene clip detected >= 2 segments with preserved source ranges
    multi_hits = index.search(query="multi_scene", media_kind="video")
    assert len(multi_hits) >= 2
    assert all(h["source_fps"] == 24.0 for h in multi_hits)
    assert all(Path(h["thumb_path"]).is_file() for h in multi_hits)

    # Verify structured metadata filtering (9:16 silent, duplicates excluded)
    vert_hits = index.search(aspect_ratio="9:16", has_audio=False, exclude_duplicates=True)
    assert len(vert_hits) == 1
    assert "silent" in vert_hits[0]["technical"]["usability_flags"]

    # 4. Tier-2 semantic annotation + hybrid FTS5 + cosine RRF search
    seg_a = multi_hits[0]["segment_id"]
    seg_b = vert_hits[0]["segment_id"]

    ok_a = index.update_segment_semantics(
        seg_a,
        {"subject": "cinema camera lens", "shot_scale": "close-up", "role": "hero"},
        model_provenance="test-vlm-v1",
        embedding=np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float32),
        embedding_model="test-emb",
    )
    ok_b = index.update_segment_semantics(
        seg_b,
        {"subject": "city skyline", "shot_scale": "wide", "role": "establishing"},
        model_provenance="test-vlm-v1",
        embedding=np.array([0.0, 1.0, 0.0, 0.0], dtype=np.float32),
        embedding_model="test-emb",
    )
    assert ok_a and ok_b

    fts_hits = index.search(query="cinema lens close")
    assert len(fts_hits) == 1
    assert fts_hits[0]["segment_id"] == seg_a
    assert fts_hits[0]["semantic"]["role"] == "hero"

    vec_hits = index.search(query_embedding=[0.0, 0.99, 0.01, 0.0], limit=5)
    assert vec_hits[0]["segment_id"] == seg_b

    # 5. Cache invalidation when analysis_version bumps
    index_v2 = FootageIndex(idx_dir, analysis_version="2.0.0")
    res_v2 = index_v2.ingest_folder(media_dir, max_workers=2, generate_contact_sheets=False)
    assert res_v2["cached"] == 0
    assert res_v2["processed"] == 4


def test_media_ingest_search_report_endpoints(tmp_path: Path):
    media_dir = tmp_path / "api_footage"
    _create_synthetic_media_folder(media_dir)

    slug = "_pytest-phase1-footage"
    proj_dir = PROJECTS_DIR / slug
    if proj_dir.exists():
        shutil.rmtree(proj_dir, ignore_errors=True)
    try:
        client = TestClient(app)

        # Sync ingest
        r_ing = client.post(
            f"/api/projects/{slug}/media/ingest?sync=true",
            json={"folder_path": str(media_dir), "max_workers": 2},
        )
        assert r_ing.status_code == 200
        ing_data = r_ing.json()
        assert ing_data["total_files"] == 5
        assert ing_data["processed"] == 4
        assert ing_data["failed"] == 1

        # Report endpoint
        r_rep = client.get(f"/api/projects/{slug}/media/report")
        assert r_rep.status_code == 200
        rep = r_rep.json()
        assert rep["indexed"] is True
        assert rep["indexed_assets"] == 4
        assert rep["duplicate_assets"] == 1

        # Search endpoint
        r_srch = client.get(f"/api/projects/{slug}/media/search?aspect_ratio=16:9&media_kind=video")
        assert r_srch.status_code == 200
        srch = r_srch.json()
        assert srch["count"] >= 2

        # Async ingest + cancel endpoint smoke check
        r_async = client.post(
            f"/api/projects/{slug}/media/ingest",
            json={"folder_path": str(media_dir), "max_workers": 1},
        )
        assert r_async.status_code == 200
        jid = r_async.json()["job_id"]
        r_cancel = client.post(f"/api/jobs/{jid}/cancel")
        assert r_cancel.status_code == 200
        assert r_cancel.json()["cancelled"] is True
        # Wait briefly for worker thread to finish before cleanup
        for _ in range(30):
            st = client.get(f"/api/jobs/{jid}").json()["status"]
            if st in ("completed", "cancelled", "failed"):
                break
            import time
            time.sleep(0.05)
    finally:
        if proj_dir.exists():
            shutil.rmtree(proj_dir, ignore_errors=True)
