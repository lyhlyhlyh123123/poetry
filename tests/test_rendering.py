from pathlib import Path

from PIL import Image

from quote_video.models import QuoteDraft
from quote_video.render.card_renderer import render_card
from quote_video.render.wallpaper_renderer import render_wallpaper


def _draft() -> QuoteDraft:
    return QuoteDraft(
        topic="古诗哲思",
        hook="很喜欢这句",
        quote="行到水穷处，坐看云起时。",
        source="王维《终南别业》",
        annotation="走到尽头时先稳住心境，转机常在从容与回望之间。",
        closing="转机常在从容处。",
        tts_script="行到水穷处，坐看云起时。出自王维《终南别业》。走到看似无路的时候，不妨先稳住心境，静待转机出现。",
        wallpaper_prompt="生成完整竖版壁纸，暗红底白字，毛体横排。",
        visual_mood="沉静，通透，东方质感",
    )


def test_render_card(tmp_path: Path) -> None:
    fonts = Path("C:/Windows/Fonts")
    output = tmp_path / "card.png"
    render_card(
        _draft(),
        output,
        fonts / "msyh.ttc",
        fonts / "msyhbd.ttc",
        fonts / "cour.ttf",
        "#fcfaf4",
    )
    assert output.exists()
    image = Image.open(output)
    assert image.size == (1080, 1920)


def test_render_wallpaper(tmp_path: Path) -> None:
    output = tmp_path / "wallpaper.png"
    render_wallpaper(
        "行到水穷处，坐看云起时。",
        output,
        Path("C:/Windows/Fonts/msyhbd.ttc"),
        None,
        "#7b1e1e",
    )
    assert output.exists()
    image = Image.open(output)
    assert image.size == (1080, 1920)
