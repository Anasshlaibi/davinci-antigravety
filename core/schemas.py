"""Pydantic schemas for validating edit plans and pipeline payloads."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ShotSchema(BaseModel):
    model_config = ConfigDict(extra="allow")

    clip_name: str | None = None
    name: str | None = None
    media_id: str | None = None
    source_start: int | None = None
    source_end: int | None = None
    source_start_sec: float | None = None
    source_end_sec: float | None = None
    record_start: int | None = None
    track_index: int = Field(default=1, ge=1)


class EditPlanSchema(BaseModel):
    model_config = ConfigDict(extra="allow")

    platform: str = "instagram_reel"
    timeline_name: str | None = None
    target_bin: str = "Master"
    pacing: str = "fast_reel"
    rebuild: bool = False
    snap_to_beat: bool = False
    music_path: str | None = None
    shots: list[ShotSchema] = Field(default_factory=list)
    client_id: str | None = None
    subtitle_language: str = "English"
    subtitle_cue_mode: str = "phrase"
    target_lufs: float = Field(default=-14.0, le=0.0, ge=-30.0)
    music_bed_db: float = Field(default=-16.0, le=0.0, ge=-48.0)

    @classmethod
    def validate_plan(cls, plan: dict[str, Any]) -> dict[str, Any]:
        """Validate a plan dict and return a normalized dict preserving extra fields."""
        model = cls.model_validate(plan)
        return model.model_dump(exclude_none=False)
