from pathlib import Path
from unittest.mock import patch

from quote_video.config import Settings
from quote_video.models import ManualQuoteInput, QuoteDraft
from quote_video.pipeline.orchestrator import PipelineOrchestrator


def _settings(tmp_path: Path) -> Settings:
    return Settings(
        root_dir=tmp_path,
        deepseek_api_key="x",
        deepseek_base_url="https://api.deepseek.com",
        deepseek_model="deepseek-v4-flash",
        dashscope_api_key="x",
        dashscope_base_url="https://dashscope.aliyuncs.com/api/v1",
        dashscope_voice_enrollment_model="qwen-voice-enrollment",
        dashscope_tts_model="qwen3-tts-vc-2026-01-22",
        dashscope_voice_clone_target_model="qwen3-tts-vc-2026-01-22",
        dashscope_preferred_voice_name="poetry_reader",
        dashscope_voice_id="voice-id",
        volcengine_ark_api_key="x",
        volcengine_ark_base_url="https://ark.cn-beijing.volces.com/api/v3",
        volcengine_ark_image_model="model",
        volcengine_ark_image_size="2K",
        volcengine_disable_watermark=True,
        ffmpeg_bin="ffmpeg",
        ffprobe_bin="ffprobe",
        font_sc_path=Path("C:/Windows/Fonts/msyh.ttc"),
        font_sc_bold_path=Path("C:/Windows/Fonts/msyhbd.ttc"),
        font_mono_path=Path("C:/Windows/Fonts/cour.ttf"),
        font_calligraphy_path=Path("C:/Windows/Fonts/simhei.ttf"),
        output_root=tmp_path / "runs",
        export_root=tmp_path / "exports",
        default_topic="古诗哲思",
        card_background="#fcfaf4",
        card_text="#111111",
        wallpaper_background="#7b1e1e",
        narration_volume=1.35,
    )


def test_run_from_manual_input_creates_selected_draft(tmp_path: Path) -> None:
    orchestrator = PipelineOrchestrator(_settings(tmp_path))
    draft = QuoteDraft(
        topic="手动输入",
        hook="很喜欢这句",
        quote="人生如逆旅，我亦是行人。",
        source="苏轼",
        annotation="把人生看作旅途。",
        closing="皆是行路人。",
        tts_script="人生如逆旅，我亦是行人。",
        wallpaper_prompt="prompt",
        visual_mood="沉静",
    )
    with patch.object(orchestrator.deepseek, "enrich_manual_quote", return_value=(draft, {"ok": True})):
        with patch.object(orchestrator, "_finish_pipeline", return_value=None):
            manifest = orchestrator.run_from_manual_input(ManualQuoteInput(quote=draft.quote, source=draft.source, topic=draft.topic))
    assert (manifest.run_dir / "content" / "selected_draft.json").exists()
