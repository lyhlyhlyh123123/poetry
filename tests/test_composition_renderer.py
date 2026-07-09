from pathlib import Path
from unittest.mock import patch

from quote_video.composition.builder import build_quote_composition
from quote_video.composition.renderer import render_composition
from quote_video.models import QuoteDraft


def _draft() -> QuoteDraft:
    return QuoteDraft(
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


def test_render_composition_delegates_to_ffmpeg(tmp_path: Path) -> None:
    composition = build_quote_composition(
        _draft(),
        card_background="#fcfaf4",
        wallpaper_path=Path("wallpaper.png"),
        audio_path=Path("audio.wav"),
        output_path=tmp_path / "video" / "final.mp4",
        card_duration=5.0,
        wallpaper_duration=9.0,
    )
    with patch("quote_video.composition.renderer.compose_video_from_composition") as compose:
        output = render_composition("ffmpeg", composition)
    compose.assert_called_once()
    assert output == composition.output_path
