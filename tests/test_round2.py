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


def test_item4_apply_to_live_item_validation_types_targeting_and_import(tmp_path: Path):
    import pytest
    from core.fusion_templates import FusionTemplateEngine
    from tests.test_phase1 import TEMPLATES_COMP

    class FakeTool:
        def __init__(self, name: str):
            self._name = name
            self.inputs = {"Center": {1: 0.25, 2: 0.5}}

        def GetAttrs(self, k: str):
            return self._name if k == "TOOLS_Name" else ""

        def GetInput(self, k: str):
            return self.inputs.get(k)

        def SetInput(self, k: str, v):
            self.inputs[k] = v

    class FakeComp:
        def __init__(self, tools_dict):
            self._tools = tools_dict

        def Lock(self):
            pass

        def Unlock(self):
            pass

        def GetToolList(self, _sel: bool):
            return self._tools

    class FakeItem:
        def __init__(self, name: str, comp):
            self._name = name
            self._comp = comp
            self.imported_paths = []

        def GetName(self):
            return self._name

        def GetFusionCompCount(self):
            return 1

        def GetFusionCompByIndex(self, _idx: int):
            return self._comp

        def ImportFusionComp(self, path: str):
            self.imported_paths.append(path)
            return self._comp

    engine = FusionTemplateEngine(TEMPLATES_COMP)
    manifest = engine.get_manifest("Iris-Sign-Flight-Editable.comp")
    # Build tools matching Iris-Sign-Flight-Editable manifest (logo_path + position_y + accent_color)
    tools_map = {}
    for idx, targets in enumerate(manifest["fields"].values()):
        for j, t in enumerate(targets):
            tools_map[f"t{idx}_{j}"] = FakeTool(t["tool"])

    item_v2_a = FakeItem("OtherClip", FakeComp({}))
    item_v2_b = FakeItem("TargetLogoClip", FakeComp(tools_map))
    bridge, proj = make_fake_bridge([])
    tl = proj.GetCurrentTimeline()
    tl.GetItemListInTrack = lambda kind, idx: [item_v2_a, item_v2_b] if (kind == "video" and idx == 2) else []

    # 1. Empty tools on OtherClip -> updated_count == 0 raises ValueError loudly
    with pytest.raises(ValueError, match="No manifest tools updated"):
        engine.apply_to_live_item(
            bridge,
            "Iris-Sign-Flight-Editable.comp",
            {"logo_path": "C:/Assets/NewLogo.png"},
            track_index=2,
            clip_name="OtherClip",
        )

    # 2. logo_path + glow_gain + track_index + clip_name + comp_path import
    comp_file = tmp_path / "custom.comp"
    comp_file.write_text("-- comp", encoding="utf-8")
    res = engine.apply_to_live_item(
        bridge,
        "IRIS-Sign-Flight-Editable.comp",
        {"logo_path": "C:/Assets/NewLogo.png", "glow_gain": 1.8},
        track_index=2,
        clip_name="TargetLogoClip",
        comp_path=comp_file,
    )
    assert res["success"] is True
    assert res["clip"] == "TargetLogoClip"
    assert res["imported_comp"] is True
    assert item_v2_b.imported_paths == [str(comp_file)]
    assert res["updated_count"] >= 2

    # 3. position_y (point_y) on Iris-Logo-Pop-Outro.comp preserves X and updates Y
    outro_manifest = engine.get_manifest("Iris-Logo-Pop-Outro.comp")
    outro_tools = {
        f"o{i}": FakeTool(t["tool"])
        for i, targets in enumerate(outro_manifest["fields"].values())
        for t in targets
    }
    outro_item = FakeItem("OutroClip", FakeComp(outro_tools))
    tl.GetItemListInTrack = lambda kind, idx: [outro_item] if (kind == "video" and idx == 1) else []
    res_y = engine.apply_to_live_item(
        bridge,
        "Iris-Logo-Pop-Outro.comp",
        {"position_y": 0.42},
        track_index=1,
        item_index=0,
    )
    assert res_y["success"] is True
    assert res_y["updated_count"] >= 1
    assert any(t.inputs.get("Center") == {1: 0.25, 2: 0.42} for t in outro_tools.values())


def test_item5_job_cap_and_worker_logging(tmp_path: Path):
    import time

    from app import server
    from core.project_logger import ProjectLogger

    logger = ProjectLogger(tmp_path)
    with server._JOBS_LOCK:
        server._JOBS.clear()

    # Submit 205 tiny jobs -> _JOBS must be capped at 200
    last_job_id = None
    for i in range(205):
        j = server._submit_job("noop", lambda idx=i: {"i": idx})
        last_job_id = j["job_id"]

    # Wait briefly for last job
    for _ in range(50):
        with server._JOBS_LOCK:
            if server._JOBS.get(last_job_id, {}).get("status") == "completed":
                break
        time.sleep(0.02)

    with server._JOBS_LOCK:
        assert len(server._JOBS) <= server.MAX_JOBS == 200

    # Verify completed and failed job logging
    j_ok = server._submit_job("test_ok", lambda: {"ok": True}, project_logger=logger)
    j_fail = server._submit_job("test_fail", lambda: (_ for _ in ()).throw(RuntimeError("boom")), project_logger=logger)
    for _ in range(50):
        with server._JOBS_LOCK:
            s1 = server._JOBS.get(j_ok["job_id"], {}).get("status")
            s2 = server._JOBS.get(j_fail["job_id"], {}).get("status")
            if s1 == "completed" and s2 == "failed":
                break
        time.sleep(0.02)

    logs = logger.read_recent(limit=10)
    statuses = {(e["job_id"], e["status"]) for e in logs}
    assert (j_ok["job_id"], "completed") in statuses
    assert (j_fail["job_id"], "failed") in statuses


def test_item6_subtitles_logical_unicode_alignment_transcript_env_and_resolve_landing(tmp_path: Path, monkeypatch):
    import json
    from unittest.mock import patch

    from core.subtitles import SubtitleEngine, shape_rtl_text
    from tests.test_phase2 import _enable_import_and_tracks

    # 1. Logical-order Unicode (no RLE/bidi)
    assert shape_rtl_text("  مرحبا   بكم  ", language="Darija") == "مرحبا بكم"

    # 2. RESOLVE_ASR_PYTHON env var honored
    monkeypatch.setenv("RESOLVE_ASR_PYTHON", str(tmp_path / "custom-python"))
    eng = SubtitleEngine()
    assert eng.asr_python == tmp_path / "custom-python"

    # 3. Forced alignment of script_text + editable transcript.json + device/compute_type + landed report
    audio = tmp_path / "voice.wav"
    audio.write_bytes(b"RIFF")
    srt_out = tmp_path / "subs.srt"
    t_out = tmp_path / "transcript.json"

    mocked_asr = [
        {"word": "marhaba", "start": 0.0, "end": 0.4},
        {"word": "bikoum", "start": 0.45, "end": 0.9},
        {"word": "f", "start": 0.95, "end": 1.1},
        {"word": "town", "start": 1.15, "end": 1.5},
    ]
    bridge, proj = make_fake_bridge([])
    _enable_import_and_tracks(proj)

    with patch.object(SubtitleEngine, "transcribe_words", return_value=mocked_asr) as m_tr:
        res = eng.generate_and_import(
            bridge=bridge,
            audio_path=audio,
            out_path=srt_out,
            model_size="medium",
            device="cuda",
            compute_type="float16",
            language="Darija",
            fallback_script="Marhaba bikom f Town Team",
            transcript_path=t_out,
            import_to_resolve=True,
        )

    m_tr.assert_called_once()
    assert m_tr.call_args.kwargs["device"] == "cuda"
    assert m_tr.call_args.kwargs["compute_type"] == "float16"
    assert m_tr.call_args.kwargs["model_size"] == "medium"
    assert res["mode"] == "asr_script_aligned"
    assert t_out.exists()
    assert "Town Team" in srt_out.read_text(encoding="utf-8")
    assert res["resolve_import"]["landed"].startswith("S1 @ frame ")

    # 4. Edit transcript.json and re-run with use_existing_transcript=True (no ASR call)
    data = json.loads(t_out.read_text(encoding="utf-8"))
    data["words"][-1]["word"] = "TEAM!"
    t_out.write_text(json.dumps(data), encoding="utf-8")

    with patch.object(SubtitleEngine, "transcribe_words", side_effect=AssertionError("Should not re-run ASR")):
        res2 = eng.generate_and_import(
            bridge=bridge,
            audio_path=audio,
            out_path=srt_out,
            transcript_path=t_out,
            use_existing_transcript=True,
            import_to_resolve=False,
        )
    assert res2["mode"] == "edited_transcript"
    assert "TEAM!" in srt_out.read_text(encoding="utf-8")


def test_item7_two_pass_loudnorm_mix_import_and_sfx_pipeline(tmp_path: Path):
    from core.audio_engine import AudioEngine
    from tests.test_phase2 import _enable_import_and_tracks, _make_tone_wav

    dlg = _make_tone_wav(tmp_path / "dlg.wav", freq=440, duration=1.2, amp=0.1)
    bgm = _make_tone_wav(tmp_path / "bgm.wav", freq=110, duration=1.2, amp=0.35)
    sfx = _make_tone_wav(tmp_path / "sfx.wav", freq=880, duration=0.2, amp=0.3)

    # 1. Two-pass loudnorm
    norm_out = tmp_path / "norm.wav"
    nres = AudioEngine.normalize_lufs(dlg, norm_out, target_lufs=-14.0)
    assert nres["two_pass"] is True
    measured = AudioEngine.measure_lufs(norm_out)
    assert abs(measured["input_i"] - (-14.0)) < 1.5

    # 2. Two-pass ducked_mix + Resolve import onto A2 + SFX on A3
    mix_out = tmp_path / "ducked_mix.wav"
    dres = AudioEngine.duck_music_under_dialogue(dlg, bgm, mix_out, target_lufs=-14.0, music_bed_db=-16.0)
    assert dres["two_pass"] is True
    assert mix_out.exists()

    bridge, proj = make_fake_bridge([])
    _enable_import_and_tracks(proj)
    imp = AudioEngine.import_audio_to_resolve(bridge, mix_out, track_index=2)
    assert imp["success"] is True
    assert imp["track"] == "A2"

    sfx_res = AudioEngine.place_sfx_at_cuts(bridge, sfx, cut_frames=[24, 48], track_index=3)
    assert sfx_res["placed"] == 2
    assert sfx_res["track"] == "A3"


def test_item8_honest_heuristics_naming_and_docs_alignment():
    from pathlib import Path

    from core.style_learner import StyleLearner

    assert hasattr(StyleLearner, "score_media_heuristics")
    assert not hasattr(StyleLearner, "score_media_dl")

    root = Path(__file__).resolve().parent.parent
    readme = (root / "README.md").read_text(encoding="utf-8")
    assert "enable_dl_scoring" not in readme
    assert "score_media_heuristics" in readme
    assert "import_audio_to_resolve" in readme


def test_item9_ruff_config_and_ci():
    root = Path(__file__).resolve().parent.parent
    pyproj = (root / "pyproject.toml").read_text(encoding="utf-8")
    ci = (root / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "[tool.ruff]" in pyproj
    assert "ruff check" in ci


def test_item10_verification_doc_exists_and_covers_checklist():
    root = Path(__file__).resolve().parent.parent
    ver_doc = (root / "docs" / "VERIFICATION.md").read_text(encoding="utf-8")
    for required in (
        "Idempotent Re-Run",
        "Changed Plan",
        "Explicit Rebuild",
        "One Clip Per Template",
        "SRT Import",
        "Ducked Mix Import",
        "PASS / FAIL",
    ):
        assert required.lower() in ver_doc.lower()
