"""Stage 0.5 hardening tests: ResolveBridge.is_connected, path safety, timeouts, GradeAndRenderEngine."""

from __future__ import annotations

import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from app import server
from core.audio_engine import AudioEngine
from core.beat_detect import BeatDetector
from core.fusion_templates import FusionTemplateEngine
from core.grade_and_render import GradeAndRenderEngine
from core.path_safety import MEDIA_AUDIO_EXTS, ensure_within_dir, validate_media_path
from core.resolve_bridge import ResolveBridge
from fastapi.testclient import TestClient


def test_resolve_bridge_is_connected_and_bin_clips_endpoint(monkeypatch: pytest.MonkeyPatch):
    bridge = ResolveBridge()
    assert bridge.is_connected() is False

    # Offline endpoint check (previously crashed with AttributeError)
    monkeypatch.setattr(server, "bridge", bridge)
    client = TestClient(server.app)
    resp = client.get("/api/resolve/bin-clips?bin_name=Master")
    assert resp.status_code == 200
    data = resp.json()
    assert data["connected"] is False
    assert data["clips"] == []

    # Connected mocked Resolve check
    fake_clip = MagicMock()
    fake_clip.GetName.return_value = "A001_C001.MOV"
    fake_clip.GetClipProperty.side_effect = lambda k: {
        "Type": "Video",
        "FPS": "24.0",
        "Resolution": "3840x2160",
        "Duration": "00:00:05:00",
    }.get(k, "")

    fake_root = MagicMock()
    fake_root.GetName.return_value = "Master"
    fake_root.GetSubFolderList.return_value = []
    fake_root.GetClipList.return_value = [fake_clip]

    fake_mp = MagicMock()
    fake_mp.GetRootFolder.return_value = fake_root

    fake_proj = MagicMock()
    fake_proj.GetMediaPool.return_value = fake_mp
    fake_proj.GetCurrentTimeline.return_value = None

    fake_pm = MagicMock()
    fake_pm.GetCurrentProject.return_value = fake_proj

    fake_resolve = MagicMock()
    fake_resolve.GetProjectManager.return_value = fake_pm

    bridge._resolve = fake_resolve
    assert bridge.is_connected() is True

    resp_ok = client.get("/api/resolve/bin-clips?bin_name=Master")
    assert resp_ok.status_code == 200
    body = resp_ok.json()
    assert body["connected"] is True
    assert body["bin"] == "Master"
    assert len(body["clips"]) == 1
    assert body["clips"][0]["name"] == "A001_C001.MOV"


def test_path_safety_rejects_traversal_and_null_bytes(tmp_path: Path):
    base = tmp_path / "templates"
    base.mkdir()
    ok_file = ensure_within_dir(base, "demo.comp")
    assert ok_file == (base / "demo.comp").resolve()

    for bad in ("../secret.txt", "..\\secret.txt", "sub/file.comp", "", "a\x00b.comp", str(tmp_path / "abs.comp")):
        with pytest.raises(ValueError):
            ensure_within_dir(base, bad)

    # allow_subdirs permits nested relative path inside base, still rejects escape
    nested = ensure_within_dir(base, "sub/file.comp", allow_subdirs=True)
    assert nested.is_relative_to(base.resolve())
    with pytest.raises(ValueError):
        ensure_within_dir(base, "sub/../../escape.comp", allow_subdirs=True)

    # validate_media_path checks file existence, regular file, and extension allowlist
    wav = tmp_path / "voice.wav"
    wav.write_bytes(b"RIFF")
    assert validate_media_path(wav, allowed_exts=MEDIA_AUDIO_EXTS) == wav.resolve()

    with pytest.raises(ValueError):
        validate_media_path(wav, allowed_exts={".mp4"})
    with pytest.raises(ValueError):
        validate_media_path(tmp_path)  # directory, not a regular file
    with pytest.raises(FileNotFoundError):
        validate_media_path(tmp_path / "missing.wav")
    with pytest.raises(ValueError):
        validate_media_path("bad\x00path.wav", must_exist=False)


def test_fusion_and_grade_engines_reject_path_traversal(tmp_path: Path):
    fe = FusionTemplateEngine(templates_dir=tmp_path)
    with pytest.raises(ValueError):
        fe.build_customized_comp("../escape.comp", {"title": "Hi"}, tmp_path / "out.comp")
    with pytest.raises(ValueError):
        fe.manifest_path_for("../../evil.comp")

    ge = GradeAndRenderEngine(drx_dir=tmp_path)
    bridge = ResolveBridge()
    with pytest.raises(ValueError):
        ge.apply_drx_grade(bridge, "../escape.drx")


def test_subprocess_timeouts_propagate(tmp_path: Path):
    dummy = tmp_path / "clip.wav"
    dummy.write_bytes(b"RIFF")

    with patch("core.audio_engine.subprocess.run", side_effect=subprocess.TimeoutExpired("ffmpeg", 180)):
        with pytest.raises(subprocess.TimeoutExpired):
            AudioEngine.measure_lufs(dummy)

    with patch("core.beat_detect.subprocess.run", side_effect=subprocess.TimeoutExpired("ffmpeg", 120)):
        with pytest.raises(subprocess.TimeoutExpired):
            BeatDetector.detect_silences(dummy)


def test_grade_and_render_engine_unit(tmp_path: Path):
    drx = tmp_path / "Cinema-Look.drx"
    drx.write_text("<drx/>", encoding="utf-8")
    ge = GradeAndRenderEngine(drx_dir=tmp_path)

    listed = ge.list_drx_grades()
    assert len(listed) == 1
    assert listed[0]["name"] == "Cinema-Look.drx"

    # Build mocked Resolve timeline + item + node graph
    ng = MagicMock()
    ng.ApplyGradeFromDRX.return_value = True
    ng.GetNumNodes.return_value = 6

    item = MagicMock()
    item.GetName.return_value = "Shot_01.MOV"
    versions: list[str] = []
    item.GetVersionNameList.side_effect = lambda _: list(versions)
    item.AddVersion.side_effect = lambda name, _: versions.append(name) or True
    item.LoadVersionByName.return_value = True
    item.GetNodeGraph.return_value = ng

    tl = MagicMock()
    tl.GetItemListInTrack.return_value = [item]
    tl.GetStartFrame.return_value = 86400
    tl.GetEndFrame.return_value = 87120
    tl.GetSetting.side_effect = lambda k: {
        "timelineResolutionWidth": "1080",
        "timelineResolutionHeight": "1920",
        "timelineFrameRate": "24.0",
    }.get(k)

    proj = MagicMock()
    proj.GetCurrentTimeline.return_value = tl
    proj.IsRenderingInProgress.return_value = False
    proj.SetRenderSettings.return_value = True
    proj.AddRenderJob.return_value = "job-42"
    proj.StartRendering.return_value = True

    pm = MagicMock()
    pm.GetCurrentProject.return_value = proj
    pm.SaveProject.return_value = True

    resolve = MagicMock()
    resolve.GetProjectManager.return_value = pm

    bridge = ResolveBridge()
    bridge._resolve = resolve

    grade_res = ge.apply_drx_grade(bridge, "Cinema-Look.drx", backup_version=True)
    assert grade_res["success"] is True
    assert grade_res["clips_graded"] == 1
    assert "00_Ungraded_Backup" in versions
    assert any(v.startswith("01_") for v in versions)
    ng.ResetAllGrades.assert_called_once()
    ng.ApplyGradeFromDRX.assert_called_once_with(str(drx.resolve()), 0)

    out_dir = tmp_path / "renders"
    render_res = ge.queue_render(bridge, out_dir, "camera_commercial_v1", start_render=True)
    assert render_res["success"] is True
    assert render_res["job_id"] == "job-42"
    assert render_res["started"] is True
    proj.StartRendering.assert_called_once_with("job-42")

    # Busy-render guard
    proj.IsRenderingInProgress.return_value = True
    with pytest.raises(RuntimeError, match="already in progress"):
        ge.queue_render(bridge, out_dir, "camera_commercial_v2")
