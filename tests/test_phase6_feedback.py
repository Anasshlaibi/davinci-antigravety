"""Phase 6 tests: explicit human feedback capture, multi-sample promotion guard, and preference editing."""

from __future__ import annotations

import shutil
from pathlib import Path

from app import server
from core.resolve_bridge import ResolveBridge
from core.style_learner import StyleLearner
from fastapi.testclient import TestClient


def test_feedback_requires_multiple_confirmations_and_allows_user_edit(tmp_path: Path):
    learner = StyleLearner(ResolveBridge(), clients_dir=tmp_path)
    learner.create_profile("Cinema Studio")

    # 1. Single correction is logged with provenance, NOT promoted permanently
    r1 = learner.record_feedback(
        "cinema-studio",
        decision_type="correction",
        category="pacing",
        preference_key="opening_shot_sec",
        preference_value=2.5,
        note="Prefer slower opening shot",
        project_name="cam-ad-01",
    )
    assert r1["recorded"] is True
    assert r1["promoted"] is False
    assert r1["confirmations"] == 1
    prof1 = learner.get_profile("cinema-studio")
    assert "learned_preferences_structured" not in prof1

    # 2. Second consistent confirmation promotes with confidence & provenance
    r2 = learner.record_feedback(
        "cinema-studio",
        decision_type="approval",
        category="pacing",
        preference_key="opening_shot_sec",
        preference_value=2.5,
        note="Confirmed 2.5s opener works great",
        project_name="cam-ad-02",
    )
    assert r2["promoted"] is True
    assert r2["confirmations"] == 2
    prof2 = learner.get_profile("cinema-studio")
    pref = prof2["learned_preferences_structured"]["opening_shot_sec"]
    assert pref["value"] == 2.5
    assert pref["confidence"] > 0.4
    assert "confirmations" in pref["provenance"]

    # 3. Retrieval filtered by category
    pacing_fb = learner.list_feedback("cinema-studio", category="pacing")
    assert len(pacing_fb) == 2
    assert learner.list_feedback("cinema-studio", category="color") == []

    # 4. User can explicitly edit/remove learned preferences
    updated = learner.update_learned_preferences(
        "cinema-studio",
        preferences=["Keep opener steady and uncluttered."],
        structured_preferences={},
    )
    assert updated["learned_preferences"] == ["Keep opener steady and uncluttered."]
    assert updated["learned_preferences_structured"] == {}


def test_feedback_and_preferences_endpoints(tmp_path: Path, monkeypatch):
    clients_dir = tmp_path / "clients"
    learner = StyleLearner(ResolveBridge(), clients_dir=clients_dir)
    learner.create_profile("Test Brand")
    monkeypatch.setattr(server, "style_learner", learner)

    client = TestClient(server.app)
    r_fb = client.post(
        "/api/clients/test-brand/feedback",
        json={
            "decision_type": "correction",
            "category": "color",
            "preference_key": "highlight_rolloff",
            "preference_value": "soft",
            "note": "Avoid harsh highlight clipping",
        },
    )
    assert r_fb.status_code == 200
    assert r_fb.json()["promoted"] is False

    r_list = client.get("/api/clients/test-brand/feedback?category=color")
    assert r_list.status_code == 200
    assert len(r_list.json()["feedback"]) == 1

    r_put = client.put(
        "/api/clients/test-brand/preferences",
        json={"preferences": ["Soft highlight roll-off"]},
    )
    assert r_put.status_code == 200
    assert r_put.json()["profile"]["learned_preferences"] == ["Soft highlight roll-off"]
    shutil.rmtree(clients_dir, ignore_errors=True)
