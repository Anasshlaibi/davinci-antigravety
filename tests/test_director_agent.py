"""Tests for the local Creative Director Chat & Inspiration moodboard."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from app.server import PROJECTS_DIR, app
from core.director_agent import DirectorAgent
from fastapi.testclient import TestClient


def _make_orange_png(out_path: Path) -> Path:
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", "color=c=#FF5500:s=32x32:d=1",
            "-frames:v", "1", str(out_path),
        ],
        check=True,
    )
    return out_path


def test_director_agent_unit_and_endpoints(tmp_path: Path):
    png = _make_orange_png(tmp_path / "mood.png")
    saved = DirectorAgent.save_reference_image(tmp_path, "mood.png", png.read_bytes())
    assert saved["filename"] == "mood.png"
    assert saved["accent_hex"].startswith("#")
    # Orange should have high R and low B
    r = int(saved["accent_hex"][1:3], 16)
    b = int(saved["accent_hex"][5:7], 16)
    assert r > 200 and b < 40

    state = DirectorAgent.save_notes(tmp_path, "Bold White Friday look", "Hook: Marhaba bikom!")
    assert state["notes"] == "Bold White Friday look"
    assert state["script_draft"] == "Hook: Marhaba bikom!"

    greet = DirectorAgent.chat(tmp_path, "hi")
    assert greet["suggested_config"] is None
    assert "reference image" in greet["reply"].lower()

    res = DirectorAgent.chat(
        tmp_path,
        "Make a fast Darija promo reel for White Friday",
        available_templates=["Iris-Black-Friday-Editable.comp"],
        available_drx=[{"name": "Commercial-Final.drx", "path": "/tmp/Commercial-Final.drx"}],
    )
    assert res["suggested_config"]["pacing"] == "fast_reel"
    assert res["suggested_config"]["subtitle_language"] == "Darija"
    assert res["suggested_config"]["fusion_template"] == "Iris-Black-Friday-Editable.comp"
    assert res["suggested_config"]["drx_grade"] == "Commercial-Final.drx"
    assert len(res["chat"]) == 4

    # FastAPI endpoints test
    slug = "_pytest-director-tab"
    proj_dir = PROJECTS_DIR / slug
    try:
        client = TestClient(app)
        up = client.post(
            f"/api/projects/{slug}/inspiration/refs",
            files={"file": ("ref.png", png.read_bytes(), "image/png")},
        )
        assert up.status_code == 200
        assert up.json()["filename"] == "ref.png"

        got_img = client.get(f"/api/projects/{slug}/inspiration/refs/ref.png")
        assert got_img.status_code == 200

        put_notes = client.put(
            f"/api/projects/{slug}/inspiration",
            json={"notes": "Urban streetwear", "script_draft": "3-beat reel"},
        )
        assert put_notes.status_code == 200
        assert put_notes.json()["notes"] == "Urban streetwear"

        chat_res = client.post(
            f"/api/projects/{slug}/agent/chat",
            json={"message": "Write a punchy hook script in Darija"},
        )
        assert chat_res.status_code == 200
        assert "suggested_config" in chat_res.json()
    finally:
        if proj_dir.exists():
            shutil.rmtree(proj_dir, ignore_errors=True)
