"""Pydantic schemas for validating edit plans, creative treatments, and pipeline payloads."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ShotSchema(BaseModel):
    model_config = ConfigDict(extra="allow")

    clip_name: str | None = None
    name: str | None = None
    media_id: str | None = None
    asset_id: str | None = None
    segment_id: str | None = None
    source_start: int | None = None
    source_end: int | None = None
    source_start_sec: float | None = None
    source_end_sec: float | None = None
    record_start: int | None = None
    track_index: int = Field(default=1, ge=1)
    shot_role: str | None = None
    rationale: str | None = None
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)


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


class CreativeBriefSchema(BaseModel):
    """Structured creative brief with explicit, visible assumptions."""

    model_config = ConfigDict(extra="allow")

    title: str = ""
    purpose_and_message: str = Field(..., min_length=3)
    product_or_subject: str = Field(..., min_length=1)
    audience: str = "general audience"
    target_duration_sec: float = Field(default=30.0, gt=0.0, le=3600.0)
    platform: str = "instagram_reel"
    aspect_ratio: str = "9:16"
    tone: str = "cinematic"
    emotional_progression: str = ""
    brand_constraints: list[str] = Field(default_factory=list)
    language: str = "English"
    subtitle_required: bool = True
    music_direction: str = ""
    things_to_avoid: list[str] = Field(default_factory=list)
    reference_paths: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)


class ReferenceBreakdownSchema(BaseModel):
    """Abstract editorial analysis of a user-provided reference film (no copied assets)."""

    source_path: str
    source_name: str
    fingerprint: str
    duration_sec: float = Field(ge=0.0)
    aspect_ratio: str = "unknown"
    fps: float = Field(default=0.0, ge=0.0)
    shot_count: int = Field(default=0, ge=0)
    cuts_per_minute: float = Field(default=0.0, ge=0.0)
    shot_duration_stats: dict[str, float] = Field(default_factory=dict)
    pacing_curve: list[dict[str, Any]] = Field(default_factory=list)
    bpm: float | None = None
    beat_alignment_ratio: float | None = Field(default=None, ge=0.0, le=1.0)
    color_and_lighting: dict[str, Any] = Field(default_factory=dict)
    abstract_principles: list[str] = Field(default_factory=list)
    analyzed_at: str = ""


class CreativeTreatmentSchema(BaseModel):
    """12-part grounded creative treatment generated before touching any timeline."""

    working_title: str
    central_idea: str
    creative_premise: str
    emotional_journey: str
    visual_language: str
    color_and_lighting: str
    editing_rhythm: str
    sound_and_music: str
    opening_strategy: str
    development_escalation: str
    climax_and_ending: str
    reference_analysis: str
    practical_constraints_and_risks: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    footage_grounding: dict[str, Any] = Field(default_factory=dict)
    model_provenance: str = "local_structured_director"
    approval_status: Literal["draft", "approved", "revision_requested"] = "draft"
    approval_feedback: str = ""
    created_at: str = ""


class NarrativeBeatSchema(BaseModel):
    """Single narrative beat in an editorial strategy."""

    beat_index: int = Field(ge=0)
    name: str
    start_sec: float = Field(ge=0.0)
    end_sec: float = Field(gt=0.0)
    target_duration_sec: float = Field(gt=0.0)
    desired_shot_roles: list[str] = Field(default_factory=list)
    desired_shot_scales: list[str] = Field(default_factory=list)
    pacing_range_sec: tuple[float, float] = (1.5, 3.0)
    energy_level: str = "medium"
    audio_event: str = ""
    title_or_graphic: str = ""
    search_hints: list[str] = Field(default_factory=list)


class EditorialStrategySchema(BaseModel):
    """Structured edit plan translated from a CreativeTreatment before shot selection."""

    working_title: str
    target_duration_sec: float = Field(gt=0.0)
    aspect_ratio: str = "9:16"
    platform: str = "instagram_reel"
    beats: list[NarrativeBeatSchema] = Field(default_factory=list)
    shot_variety_rules: list[str] = Field(default_factory=list)
    continuity_principles: list[str] = Field(default_factory=list)
    music_and_sound_plan: str = ""
    ending_requirements: str = ""
    assumptions: list[str] = Field(default_factory=list)
    approval_status: Literal["draft", "approved", "revision_requested"] = "draft"
    created_at: str = ""
