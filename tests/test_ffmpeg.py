from pathlib import Path
from unittest.mock import patch

from quote_video.composition.builder import build_quote_composition
from quote_video.media.ffmpeg import compose_video_from_composition, normalize_voice_clone_audio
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


def test_normalize_voice_clone_audio_builds_command(tmp_path: Path) -> None:
    source = tmp_path / "source.wav"
    target = tmp_path / "normalized.wav"
    source.write_bytes(b"wav")
    with patch("quote_video.media.ffmpeg.run_command") as run_command:
        output = normalize_voice_clone_audio("ffmpeg", source, target)
    assert output == target
    args = run_command.call_args.args[0]
    assert args[0] == "ffmpeg"
    assert "-ac" in args and args[args.index("-ac") + 1] == "1"
    assert "-ar" in args and args[args.index("-ar") + 1] == "24000"


def test_compose_video_from_composition_builds_command(tmp_path: Path) -> None:
    composition = build_quote_composition(
        _draft(),
        card_background="#fcfaf4",
        wallpaper_path=Path("wallpaper.png"),
        audio_path=Path("audio.wav"),
        output_path=tmp_path / "video" / "final.mp4",
        card_duration=4.0,
        wallpaper_duration=10.0,
    )
    with patch("quote_video.media.ffmpeg.run_command") as run_command:
        args = compose_video_from_composition("ffmpeg", composition)
    assert args[0] == "ffmpeg"
    assert str(composition.output_path) in args
    filter_complex = args[args.index("-filter_complex") + 1]
    assert "concat=n=2" in filter_complex
    assert "volume=1.00" in filter_complex
    assert "-shortest" not in args
    run_command.assert_called_once()
