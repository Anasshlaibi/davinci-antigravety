"""Phase 4 tests: Pydantic EditPlanSchema validation and per-project JSONL logging."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.server import PROJECTS_DIR, app
from core.project_logger import ProjectLogger
from core.schemas import EditPlanSchema
from core.timeline_builder import TimelineBuilder
from tests.test_phase1 import make_fake_bridge


def test_edit_plan_schema_validation():
    valid = EditPlanSchema.validate_plan({
        "platform": "instagram_reel",
        "timeline_name": "Valid_TL",
        "target_lufs": -14.0,
        "shots": [{"clip_name": "A.mp4", "source_start": 0, "source_end": 24}],
        "custom_extra": "preserved",
    })
    assert valid["custom_extra"] == "preserved"
    assert len(valid["shots"]) == 1

    # Invalid shots type or out-of-range LUFS fails loudly
    with pytest.raises(ValidationError):
        EditPlanSchema.validate_plan({"shots": "not-a-list"})

    bridge, _ = make_fake_bridge([])
    builder = TimelineBuilder(bridge)
    with pytest.raises(ValidationError):
        builder.build_from_plan({"target_lufs": 5.0})


def test_project_logger_and_logs_endpoint(tmp_path: Path):
    logger = ProjectLogger(tmp_path)
    logger.log("resolve_execute", status="queued", job_id="job-1", details={"timeline": "Main"})
    logger.log("resolve_execute", status="completed", job_id="job-1", details={"shots": 4})

    recent = logger.read_recent(limit=10)
    assert len(recent) == 2
    assert recent[0]["event"] == "resolve_execute"
    assert recent[1]["status"] == "completed"

    # Test /api/projects/{name}/logs endpoint
    test_proj = PROJECTS_DIR / "_pytest-phase4-log-check"
    try:
        ProjectLogger(test_proj).log("unit_test_event", status="ok", details={"check": True})
        client = TestClient(app)
        resp = client.get("/api/projects/_pytest-phase4-log-check/logs?limit=5")
        assert resp.status_code == 200
        data = resp.json()
        assert data["name"] == "_pytest-phase4-log-check"
        assert len(data["logs"]) >= 1
        assert data["logs"][-1]["event"] == "unit_test_event"
    finally:
        # Clean up temporary test project directory
        log_file = test_proj / "logs" / "pipeline.jsonl"
        if log_file.exists():
            log_file.unlink()
        if (test_proj / "logs").exists():
            (test_proj / "logs").rmdir()
        if test_proj.exists():
            test_proj.rmdir()
