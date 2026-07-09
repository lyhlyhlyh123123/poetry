from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(slots=True)
class Settings:
    root_dir: Path
    deepseek_api_key: str
    deepseek_base_url: str
    deepseek_model: str
    dashscope_api_key: str
    dashscope_base_url: str
    dashscope_voice_enrollment_model: str
    dashscope_tts_model: str
    dashscope_voice_clone_target_model: str
    dashscope_preferred_voice_name: str
    dashscope_voice_id: str
    volcengine_ark_api_key: str
    volcengine_ark_base_url: str
    volcengine_ark_image_model: str
    volcengine_ark_image_size: str
    volcengine_disable_watermark: bool
    ffmpeg_bin: str
    ffprobe_bin: str
    font_sc_path: Path
    font_sc_bold_path: Path
    font_mono_path: Path
    font_calligraphy_path: Path
    output_root: Path
    export_root: Path
    default_topic: str
    card_background: str
    card_text: str
    wallpaper_background: str
    narration_volume: float


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _resolve_path(root: Path, value: str) -> Path:
    candidate = Path(value)
    if candidate.is_absolute():
        return candidate.resolve()
    return (root / candidate).resolve()


def load_settings(root_dir: Path | None = None) -> Settings:
    root = (root_dir or Path.cwd()).resolve()
    load_dotenv(root / ".env", override=True)

    def req(name: str, default: str = "") -> str:
        return os.getenv(name, default).strip()

    def req_float(name: str, default: float) -> float:
        raw = os.getenv(name)
        if raw is None or not raw.strip():
            return default
        return float(raw.strip())

    return Settings(
        root_dir=root,
        deepseek_api_key=req("DEEPSEEK_API_KEY"),
        deepseek_base_url=req("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        deepseek_model=req("DEEPSEEK_MODEL", "deepseek-v4-flash"),
        dashscope_api_key=req("DASHSCOPE_API_KEY"),
        dashscope_base_url=req("DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/api/v1"),
        dashscope_voice_enrollment_model=req("DASHSCOPE_VOICE_ENROLLMENT_MODEL", "qwen-voice-enrollment"),
        dashscope_tts_model=req("DASHSCOPE_TTS_MODEL", "qwen3-tts-vc-2026-01-22"),
        dashscope_voice_clone_target_model=req("DASHSCOPE_VOICE_CLONE_TARGET_MODEL", "qwen3-tts-vc-2026-01-22"),
        dashscope_preferred_voice_name=req("DASHSCOPE_PREFERRED_VOICE_NAME", "poetry_reader"),
        dashscope_voice_id=req("DASHSCOPE_VOICE_ID"),
        volcengine_ark_api_key=req("VOLCENGINE_ARK_API_KEY"),
        volcengine_ark_base_url=req("VOLCENGINE_ARK_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3"),
        volcengine_ark_image_model=req("VOLCENGINE_ARK_IMAGE_MODEL"),
        volcengine_ark_image_size=req("VOLCENGINE_ARK_IMAGE_SIZE", "2K"),
        volcengine_disable_watermark=_env_bool("VOLCENGINE_ARK_DISABLE_WATERMARK", True),
        ffmpeg_bin=req("FFMPEG_BIN", "ffmpeg"),
        ffprobe_bin=req("FFPROBE_BIN", "ffprobe"),
        font_sc_path=_resolve_path(root, req("FONT_SC_PATH", "assets/fonts/NotoSerifSC-Regular.otf")),
        font_sc_bold_path=_resolve_path(root, req("FONT_SC_BOLD_PATH", "assets/fonts/NotoSerifSC-Bold.otf")),
        font_mono_path=_resolve_path(root, req("FONT_MONO_PATH", "assets/fonts/CourierNew.ttf")),
        font_calligraphy_path=_resolve_path(root, req("FONT_CALLIGRAPHY_PATH", "assets/fonts/NotoSerifSC-Bold.otf")),
        output_root=_resolve_path(root, req("OUTPUT_ROOT", "runs")),
        export_root=_resolve_path(root, req("EXPORT_ROOT", "exports")),
        default_topic=req("DEFAULT_TOPIC", "古诗哲思"),
        card_background=req("CARD_BACKGROUND", "#fcfaf4"),
        card_text=req("CARD_TEXT", "#111111"),
        wallpaper_background=req("WALLPAPER_BACKGROUND", "#7b1e1e"),
        narration_volume=req_float("NARRATION_VOLUME", 1.35),
    )
