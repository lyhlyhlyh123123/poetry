from __future__ import annotations

from pathlib import Path

from quote_video.composition.models import CompositionSpec
from quote_video.media.ffmpeg import compose_video_from_composition


def render_composition(ffmpeg_bin: str, composition: CompositionSpec) -> Path:
    compose_video_from_composition(ffmpeg_bin, composition)
    return composition.output_path
