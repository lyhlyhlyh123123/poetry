from __future__ import annotations

from pathlib import Path

from quote_video.composition.models import AudioTrack, CompositionSpec, ImageLayer, SceneSpec, TextLayer
from quote_video.models import QuoteDraft

QUOTE_REGION = (72, 220, 1008, 620)
SOURCE_REGION = (72, 660, 1008, 740)
ANNOTATION_LABEL_REGION = (72, 780, 1008, 840)
ANNOTATION_REGION = (72, 860, 1008, 1100)
WALLPAPER_PREVIEW_REGION = (72, 1036, 1008, 1816)


def build_quote_composition(
    draft: QuoteDraft,
    card_background: str,
    wallpaper_path: Path,
    audio_path: Path,
    output_path: Path,
    card_duration: float,
    wallpaper_duration: float,
    narration_volume: float = 1.0,
) -> CompositionSpec:
    info_scene = SceneSpec(
        name="info-card",
        duration_seconds=card_duration,
        background=card_background,
        layers=[
            TextLayer(name="quote", text=draft.quote, region=QUOTE_REGION, font_role="quote", align="center"),
            TextLayer(name="source", text=f"出自 {draft.source}" if draft.source else "", region=SOURCE_REGION, font_role="source", align="center"),
            TextLayer(name="annotation_label", text="【释义】", region=ANNOTATION_LABEL_REGION, font_role="label"),
            TextLayer(name="annotation", text=draft.annotation, region=ANNOTATION_REGION, font_role="annotation"),
            ImageLayer(name="wallpaper_preview", source_path=wallpaper_path, region=WALLPAPER_PREVIEW_REGION, fit_mode="cover_center"),
        ],
    )
    wallpaper_scene = SceneSpec(
        name="wallpaper-full",
        duration_seconds=wallpaper_duration,
        background="#000000",
        layers=[
            ImageLayer(name="wallpaper_full", source_path=wallpaper_path, region=(0, 0, 1080, 1920), fit_mode="full"),
        ],
    )
    return CompositionSpec(
        title=draft.quote,
        scenes=[info_scene, wallpaper_scene],
        audio=AudioTrack(source_path=audio_path, volume_multiplier=narration_volume),
        output_path=output_path,
    )
