from pathlib import Path

from quote_video.composition.builder import (
    ANNOTATION_LABEL_REGION,
    ANNOTATION_REGION,
    QUOTE_REGION,
    SOURCE_REGION,
    WALLPAPER_PREVIEW_REGION,
    build_quote_composition,
)
from quote_video.models import QuoteDraft


def test_build_quote_composition() -> None:
    draft = QuoteDraft(
        topic="手动输入",
        hook="很喜欢这句",
        quote="行到水穷处，坐看云起时。",
        source="王维《终南别业》",
        annotation="走到尽头时先稳住心境，转机常在从容与回望之间。",
        closing="转机常在从容处。",
        tts_script="行到水穷处，坐看云起时。出自王维《终南别业》。",
        wallpaper_prompt="生成完整竖版壁纸，暗红底白字，毛体横排。",
        visual_mood="沉静，通透，东方质感",
    )
    composition = build_quote_composition(
        draft,
        card_background="#fcfaf4",
        wallpaper_path=Path("wallpaper.png"),
        audio_path=Path("audio.wav"),
        output_path=Path("video/final.mp4"),
        card_duration=5.0,
        wallpaper_duration=9.0,
    )
    assert len(composition.scenes) == 2
    assert composition.scenes[0].name == "info-card"
    assert composition.scenes[1].name == "wallpaper-full"
    layer_map = {layer.name: layer for layer in composition.scenes[0].layers}
    assert layer_map["quote"].region == QUOTE_REGION
    assert layer_map["source"].region == SOURCE_REGION
    assert layer_map["annotation_label"].region == ANNOTATION_LABEL_REGION
    assert layer_map["annotation"].region == ANNOTATION_REGION
    assert layer_map["wallpaper_preview"].region == WALLPAPER_PREVIEW_REGION
