"""Reusable, JSON-driven DaVinci Resolve automation engine."""

from .resolve_bridge import ResolveBridge
from .timeline_builder import TimelineBuilder, PLATFORM_PRESETS, PACING_PRESETS
from .fusion_templates import FusionTemplateEngine
from .grade_and_render import GradeAndRenderEngine, RENDER_PRESETS
from .style_learner import StyleLearner

__all__ = [
    "ResolveBridge",
    "TimelineBuilder",
    "FusionTemplateEngine",
    "GradeAndRenderEngine",
    "StyleLearner",
    "PLATFORM_PRESETS",
    "PACING_PRESETS",
    "RENDER_PRESETS",
]
