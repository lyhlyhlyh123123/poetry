from pathlib import Path

from quote_video.composition.models import AudioTrack, CompositionSpec, ImageLayer, SceneSpec, TextLayer


def test_composition_spec_model() -> None:
    spec = CompositionSpec(
        title="行到水穷处，坐看云起时。",
        scenes=[
            SceneSpec(
                name="info-card",
                duration_seconds=5.0,
                background="#fcfaf4",
                layers=[
                    TextLayer(name="quote", text="行到水穷处，坐看云起时。", region=(0, 0, 100, 100), font_role="quote"),
                    ImageLayer(name="preview", source_path=Path("wallpaper.png"), region=(0, 100, 100, 200), fit_mode="cover_center"),
                ],
            )
        ],
        audio=AudioTrack(source_path=Path("audio.wav")),
        output_path=Path("video/final.mp4"),
    )
    assert spec.scenes[0].name == "info-card"
    assert spec.audio.source_path == Path("audio.wav")
    assert spec.audio.volume_multiplier == 1.0
