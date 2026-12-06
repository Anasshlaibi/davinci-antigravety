"""Phase 1 unit tests (fake Resolve bridge — no live Resolve required)."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from core.fusion_templates import FusionTemplateEngine
from core.resolve_bridge import ResolveBridge, _candidate_resolve_paths
from core.timeline_builder import TimelineBuilder


ROOT = Path(__file__).resolve().parent.parent
TEMPLATES_COMP = ROOT / "templates" / "comp"


# ── Fake Resolve Objects ──────────────────────────────────────────────────────

class FakeClip:
    def __init__(self, name: str, uid: str, ctype: str = "Video", res: str = "1920x1080", fps: str = "24.0") -> None:
        self._name = name
        self._uid = uid
        self._props = {"Type": ctype, "Resolution": res, "FPS": fps, "Video Codec": "H264" if ctype == "Video" else ""}

    def GetName(self) -> str:
        return self._name

    def GetUniqueId(self) -> str:
        return self._uid

    def GetClipProperty(self, key: str | None = None):
        return self._props if key is None else self._props.get(key, "")


class FakeTimelineItem:
    def __init__(self, name: str, start: int, end: int) -> None:
        self._name = name
        self._start = start
        self._end = end
        self.props: dict[str, float] = {}

    def GetName(self) -> str:
        return self._name

    def GetStart(self) -> int:
        return self._start

    def GetEnd(self) -> int:
        return self._end

    def SetProperty(self, k: str, v: float) -> bool:
        self.props[k] = v
        return True


class FakeTimeline:
    def __init__(self, name: str, uid: str = "tl-1", fps: float = 50.0) -> None:
        self._name = name
        self._uid = uid
        self._settings = {
            "timelineResolutionWidth": "1080",
            "timelineResolutionHeight": "1920",
            "timelineFrameRate": str(fps),
        }
        self.markers: dict[int, dict] = {}
        self.tracks: dict[tuple[str, int], list[FakeTimelineItem]] = {("video", 1): [], ("audio", 1): []}

    def GetName(self) -> str:
        return self._name

    def GetUniqueId(self) -> str:
        return self._uid

    def GetStartFrame(self) -> int:
        return 0

    def GetEndFrame(self) -> int:
        v1 = self.tracks.get(("video", 1), [])
        return v1[-1].GetEnd() if v1 else 0

    def GetSetting(self, k: str) -> str:
        return self._settings.get(k, "")

    def SetSetting(self, k: str, v: str) -> bool:
        self._settings[k] = str(v)
        return True

    def GetTrackCount(self, kind: str) -> int:
        return 1 if kind in ("video", "audio") else 0

    def GetItemListInTrack(self, kind: str, idx: int) -> list[FakeTimelineItem]:
        return list(self.tracks.get((kind, idx), []))

    def DeleteClips(self, items: list[FakeTimelineItem], ripple: bool = False) -> bool:
        for key in list(self.tracks):
            self.tracks[key] = [x for x in self.tracks[key] if x not in items]
        return True

    def AddMarker(self, frame_id: int, color: str, name: str, note: str, duration: int, custom_data: str = "") -> bool:
        self.markers[frame_id] = {"color": color, "name": name, "note": note, "duration": duration, "customData": custom_data}
        return True

    def GetMarkers(self) -> dict[int, dict]:
        return dict(self.markers)

    def DeleteMarkersByColor(self, color: str) -> bool:
        self.markers = {k: v for k, v in self.markers.items() if v.get("color") != color}
        return True

    def DeleteMarkerByCustomData(self, custom_data: str) -> bool:
        for fid, info in list(self.markers.items()):
            if info.get("customData") == custom_data:
                del self.markers[fid]
                return True
        return False

    def GetCurrentTimecode(self) -> str:
        return "01:00:00:00"

    def DuplicateTimeline(self, name: str) -> FakeTimeline:
        return FakeTimeline(name, uid=f"dup-{name}")


class FakeFolder:
    def __init__(self, name: str, clips: list[FakeClip]) -> None:
        self._name = name
        self._clips = clips

    def GetName(self) -> str:
        return self._name

    def GetClipList(self) -> list[FakeClip]:
        return list(self._clips)

    def GetSubFolderList(self) -> list:
        return []


class FakeMediaPool:
    def __init__(self, root: FakeFolder, proj: FakeProject) -> None:
        self._root = root
        self._proj = proj
        self.append_calls: list[list[dict]] = []

    def GetRootFolder(self) -> FakeFolder:
        return self._root

    def CreateEmptyTimeline(self, name: str) -> FakeTimeline:
        tl = FakeTimeline(name)
        self._proj.timelines.append(tl)
        return tl

    def AppendToTimeline(self, specs: list[dict]) -> list[FakeTimelineItem]:
        self.append_calls.append(specs)
        tl = self._proj.GetCurrentTimeline()
        out: list[FakeTimelineItem] = []
        cursor = tl.GetEndFrame()
        for sp in specs:
            dur = max(1, sp["endFrame"] - sp["startFrame"])
            start = sp.get("recordFrame", cursor)
            item = FakeTimelineItem(sp["mediaPoolItem"].GetName(), start, start + dur)
            tl.tracks.setdefault(("video", sp.get("trackIndex", 1)), []).append(item)
            out.append(item)
            cursor = start + dur
        return out


class FakeProject:
    def __init__(self, clips: list[FakeClip]) -> None:
        self.timelines: list[FakeTimeline] = [FakeTimeline("Main")]
        self._current_idx = 0
        self._mp = FakeMediaPool(FakeFolder("Master", clips), self)

    def GetName(self) -> str:
        return "FakeProject"

    def GetMediaPool(self) -> FakeMediaPool:
        return self._mp

    def GetTimelineCount(self) -> int:
        return len(self.timelines)

    def GetTimelineByIndex(self, idx: int) -> FakeTimeline:
        return self.timelines[idx - 1]

    def GetCurrentTimeline(self) -> FakeTimeline:
        return self.timelines[self._current_idx]

    def SetCurrentTimeline(self, tl: FakeTimeline) -> bool:
        self._current_idx = self.timelines.index(tl)
        return True


def make_fake_bridge(clips: list[FakeClip]) -> tuple[ResolveBridge, FakeProject]:
    proj = FakeProject(clips)
    pm = SimpleNamespace(GetCurrentProject=lambda: proj, SaveProject=lambda: True)
    resolve = SimpleNamespace(GetProjectManager=lambda: pm, GetCurrentPage=lambda: "edit", OpenPage=lambda p: True)
    bridge = ResolveBridge(state_cache_ttl=1.5)
    bridge._resolve = resolve
    return bridge, proj


# ── 1. Fusion Manifests & Templates ───────────────────────────────────────────

def test_all_8_templates_have_manifests_and_customize_each_field(tmp_path: Path) -> None:
    engine = FusionTemplateEngine(TEMPLATES_COMP)
    templates = engine.list_templates()
    assert len(templates) == 8
    sample_values = {
        "title": "CUSTOM TITLE TEST",
        "subtitle": "CUSTOM SUBTITLE TEST",
        "font": "Kufam",
        "font_style": "Light",
        "accent_color": "#12AB34",
        "logo_path": "C:/Assets/CustomLogo.png",
        "position_y": 0.42,
        "glow_gain": 1.75,
    }
    for tpl in templates:
        assert tpl["has_manifest"], f"Missing manifest for {tpl['name']}"
        src_text = (TEMPLATES_COMP / tpl["name"]).read_text(encoding="utf-8", errors="ignore")
        for field in tpl["fields"]:
            out_p = tmp_path / f"{tpl['name']}_{field}.comp"
            report = engine.build_customized_comp(tpl["name"], {field: sample_values[field]}, out_p)
            assert report["changed_count"] >= 1, f"{tpl['name']} failed to update {field}"
            assert out_p.read_text(encoding="utf-8") != src_text


def test_unmatched_override_raises_loudly(tmp_path: Path) -> None:
    engine = FusionTemplateEngine(TEMPLATES_COMP)
    with pytest.raises(ValueError, match="No fields matched"):
        engine.build_customized_comp(
            "Iris-Logo-Pop-Outro.comp",
            {"title": "Should Fail Because No Text Node"},
            tmp_path / "fail.comp",
        )


# ── 2. TimelineBuilder Idempotency, Batching, Clip FPS, Video Filter ──────────

def test_timeline_builder_idempotent_batched_and_clip_fps() -> None:
    clips = [
        FakeClip("A_Cam.MOV", "id-1", ctype="Video", res="3840x2160", fps="23.976"),
        FakeClip("AudioOnly.wav", "id-2", ctype="Audio", res="", fps="48.0"),
        FakeClip("OldTimeline", "id-3", ctype="Timeline", res="1080x1920", fps="50.0"),
        FakeClip("B_Cam.MOV", "id-4", ctype="Video", res="1920x1080", fps="29.97"),
    ]
    bridge, proj = make_fake_bridge(clips)
    builder = TimelineBuilder(bridge)

    plan = {
        "platform": "instagram_reel",
        "target_bin": "Master",
        "timeline_name": "Test_Reel",
        "pacing": "fast_reel",
    }

    r1 = builder.build_from_plan(plan, backup_first=False)
    assert r1["success"] is True
    assert r1["skipped"] is False
    # AudioOnly.wav and OldTimeline must be skipped -> only 2 video clips placed
    assert r1["placed_shots"] == 2
    # Must be ONE batched AppendToTimeline call!
    assert len(proj.GetMediaPool().append_calls) == 1
    specs = proj.GetMediaPool().append_calls[0]
    # Clip 1 uses 23.976 fps * 1.8s = 43 frames; Clip 2 uses 29.97 fps * 1.8s = 54 frames
    assert specs[0]["endFrame"] == round(1.8 * 23.976)
    assert specs[1]["endFrame"] == round(1.8 * 29.97)

    # Re-running the same plan is idempotent (skipped, no duplicate AppendToTimeline call)
    r2 = builder.build_from_plan(plan, backup_first=False)
    assert r2["skipped"] is True
    assert len(proj.GetMediaPool().append_calls) == 1

    # Explicit rebuild=True clears and rebuilds cleanly
    r3 = builder.build_from_plan({**plan, "rebuild": True}, backup_first=False)
    assert r3["skipped"] is False
    assert r3["rebuilt"] is True
    assert len(proj.GetMediaPool().append_calls) == 2


# ── 3. ResolveBridge Env Paths, Lock, and State Cache ─────────────────────────

def test_resolve_bridge_env_paths_and_ttl_cache(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RESOLVE_SCRIPT_LIB", "/custom/lib/fusionscript.so")
    monkeypatch.setenv("RESOLVE_MODULES_DIR", "/custom/modules")
    cands = _candidate_resolve_paths()
    assert cands["libs"][0] == "/custom/lib/fusionscript.so"
    assert cands["modules"][0] == "/custom/modules"

    bridge, proj = make_fake_bridge([FakeClip("Shot1.MOV", "id-1")])
    calls = 0
    orig_fetch = bridge._fetch_live_state_unlocked

    def counted_fetch():
        nonlocal calls
        calls += 1
        return orig_fetch()

    bridge._fetch_live_state_unlocked = counted_fetch  # type: ignore[method-assign]
    s1 = bridge.get_live_state()
    s2 = bridge.get_live_state()
    assert s1 == s2
    assert calls == 1  # Second call served from 1.5s TTL cache


def test_resolve_bridge_missing_modules_reports_paths_tried(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RESOLVE_MODULES_DIR", "/nonexistent/resolve/modules")
    bridge = ResolveBridge()
    # Force connect check with impossible modules list
    import core.resolve_bridge as rb_mod

    monkeypatch.setattr(
        rb_mod,
        "_candidate_resolve_paths",
        lambda: {"libs": ["/no/lib"], "modules": ["/no/modules"], "app_dirs": []},
    )
    assert bridge.connect() is None
    assert bridge.last_connect_error is not None
    assert "/no/modules" in bridge.last_connect_error


# ── 4. Server Background Job Queue & XSS Check ───────────────────────────────

def test_server_background_job_queue_and_no_raw_innerhtml_interpolation() -> None:
    import app.server as srv

    bridge, _ = make_fake_bridge([FakeClip("Shot1.MOV", "id-1")])
    srv.bridge = bridge
    srv.timeline_builder = TimelineBuilder(bridge)

    client = TestClient(srv.app)
    resp = client.post(
        "/api/resolve/execute",
        json={
            "project_name": "demo-client",
            "run_assembly": True,
            "backup_first": False,
            "config": {
                "name": "demo-client",
                "platform": "instagram_reel",
                "target_bin": "Master",
                "timeline_name": "Job_Queue_Test",
                "pacing": "fast_reel",
            },
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "job_id" in data

    # Poll job until completed
    for _ in range(20):
        jr = client.get(f"/api/jobs/{data['job_id']}").json()
        if jr["status"] in ("completed", "failed"):
            break
    assert jr["status"] == "completed"
    assert jr["result"]["success"] is True

    js_text = (ROOT / "app" / "static" / "app.js").read_text(encoding="utf-8")
    assert "client-summary" in js_text
    assert ".innerHTML = `" not in js_text
