"""Reusable, JSON-driven DaVinci Resolve automation engine."""

from .resolve_bridge import ResolveBridge
from .timeline_builder import TimelineBuilder, PLATFORM_PRESETS, PACING_PRESETS
from .fusion_templates import FusionTemplateEngine
from .grade_and_render import GradeAndRenderEngine, RENDER_PRESETS
from .style_learner import StyleLearner
from .subtitles import SubtitleEngine
from .audio_engine import AudioEngine
from .beat_detect import BeatDetector
from .project_logger import ProjectLogger
from .schemas import EditPlanSchema, ShotSchema

__all__ = [
    "ResolveBridge",
    "TimelineBuilder",
    "FusionTemplateEngine",
    "GradeAndRenderEngine",
    "StyleLearner",
    "SubtitleEngine",
    "AudioEngine",
    "BeatDetector",
    "ProjectLogger",
    "EditPlanSchema",
    "ShotSchema",
    "PLATFORM_PRESETS",
    "PACING_PRESETS",
    "RENDER_PRESETS",
]
