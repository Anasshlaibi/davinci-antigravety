"""Reusable, JSON-driven DaVinci Resolve automation engine."""

from .audio_engine import AudioEngine
from .beat_detect import BeatDetector
from .director_agent import DirectorAgent
from .fusion_templates import FusionTemplateEngine
from .grade_and_render import RENDER_PRESETS, GradeAndRenderEngine
from .project_logger import ProjectLogger
from .resolve_bridge import ResolveBridge
from .schemas import EditPlanSchema, ShotSchema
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
    "ProjectLogger",
    "EditPlanSchema",
    "ShotSchema",
    "PLATFORM_PRESETS",
    "PACING_PRESETS",
    "RENDER_PRESETS",
]
