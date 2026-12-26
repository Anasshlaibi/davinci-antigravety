"""Reusable, JSON-driven DaVinci Resolve automation engine."""

from .audio_engine import AudioEngine
from .beat_detect import BeatDetector
from .director_agent import DirectorAgent
from .editorial_director import EditorialDirector, score_plan_quality, validate_edit_plan_strict
from .footage_index import ANALYSIS_VERSION, CancellationToken, FootageIndex
from .fusion_templates import FusionTemplateEngine
from .grade_and_render import RENDER_PRESETS, GradeAndRenderEngine
from .media_ingest import MediaProbeError, compute_media_fingerprint, discover_media_files, probe_media
from .otio_export import export_plan_to_otio
from .path_safety import ensure_within_dir, validate_media_path
from .project_logger import ProjectLogger
from .reference_analyzer import ReferenceAnalyzer
from .render_evaluator import InspectionGuard, RenderEvaluator
from .resolve_bridge import ResolveBridge
from .schemas import (
    CreativeBriefSchema,
    CreativeTreatmentSchema,
    EditorialStrategySchema,
    EditPlanSchema,
    NarrativeBeatSchema,
    ReferenceBreakdownSchema,
    ShotSchema,
)
from .shot_analysis import analyze_asset_segments, build_contact_sheet, extract_thumbnail
from .shot_selector import DiversityMemory, ShotSelector
from .style_learner import StyleLearner
from .subtitles import SubtitleEngine
from .timeline_builder import PACING_PRESETS, PLATFORM_PRESETS, TimelineBuilder

__all__ = [
    "ResolveBridge",
    "TimelineBuilder",
    "FusionTemplateEngine",
    "GradeAndRenderEngine",
    "StyleLearner",
    "SubtitleEngine",
    "AudioEngine",
    "BeatDetector",
    "DirectorAgent",
    "EditorialDirector",
    "validate_edit_plan_strict",
    "score_plan_quality",
    "DiversityMemory",
    "ShotSelector",
    "FootageIndex",
    "CancellationToken",
    "ANALYSIS_VERSION",
    "MediaProbeError",
    "compute_media_fingerprint",
    "discover_media_files",
    "probe_media",
    "export_plan_to_otio",
    "analyze_asset_segments",
    "build_contact_sheet",
    "extract_thumbnail",
    "ProjectLogger",
    "ReferenceAnalyzer",
    "RenderEvaluator",
    "InspectionGuard",
    "EditPlanSchema",
    "ShotSchema",
    "CreativeBriefSchema",
    "ReferenceBreakdownSchema",
    "CreativeTreatmentSchema",
    "NarrativeBeatSchema",
    "EditorialStrategySchema",
    "ensure_within_dir",
    "validate_media_path",
    "PLATFORM_PRESETS",
    "PACING_PRESETS",
    "RENDER_PRESETS",
]
