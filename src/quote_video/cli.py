from __future__ import annotations

import shutil
from pathlib import Path

import typer
from PIL import ImageFont

from quote_video.config import load_settings
from quote_video.env_utils import upsert_env_value
from quote_video.pipeline.orchestrator import PipelineOrchestrator

app = typer.Typer(add_completion=False, no_args_is_help=True)


def _check_font(path: Path, sample: str = "行到水穷处") -> None:
    if not path.exists():
        raise FileNotFoundError(f"Missing font: {path}")
    font = ImageFont.truetype(str(path), size=48)
    mask = font.getmask(sample)
    if mask.size[0] <= 0 or mask.size[1] <= 0:
        raise RuntimeError(f"Font does not render sample text: {path}")


@app.command()
def preflight() -> None:
    settings = load_settings()
    required_env = {
        "DEEPSEEK_API_KEY": settings.deepseek_api_key,
        "DASHSCOPE_API_KEY": settings.dashscope_api_key,
        "VOLCENGINE_ARK_API_KEY": settings.volcengine_ark_api_key,
    }
    missing = [name for name, value in required_env.items() if not value]
    if missing:
        typer.echo(f"Missing required environment variables: {', '.join(missing)}", err=True)
        raise typer.Exit(code=1)

    for tool_name, tool_value in [("ffmpeg", settings.ffmpeg_bin), ("ffprobe", settings.ffprobe_bin)]:
        if not shutil.which(tool_value) and not Path(tool_value).exists():
            typer.echo(f"Missing executable for {tool_name}: {tool_value}", err=True)
            raise typer.Exit(code=1)

    for font_path in [
        settings.font_sc_path,
        settings.font_sc_bold_path,
        settings.font_mono_path,
        settings.font_calligraphy_path,
    ]:
        _check_font(font_path)

    settings.output_root.mkdir(parents=True, exist_ok=True)
    typer.echo("Preflight OK")


@app.command("voice-clone")
def voice_clone(
    audio_path: Path = typer.Option(..., exists=True, file_okay=True, dir_okay=False, help="Local audio file for voice cloning"),
    preferred_name: str = typer.Option("", help="Optional preferred voice name override"),
) -> None:
    settings = load_settings()
    orchestrator = PipelineOrchestrator(settings)
    voice_id, _ = orchestrator.clone_voice(audio_path.resolve(), preferred_name or None)
    upsert_env_value(settings.root_dir / ".env", "DASHSCOPE_VOICE_ID", voice_id)
    typer.echo(f"Cloned voice ID: {voice_id}")
    typer.echo(f"Saved DASHSCOPE_VOICE_ID to: {settings.root_dir / '.env'}")
    typer.echo(f"Audio source: {audio_path}")


@app.command()
def resume(run_dir: Path = typer.Option(..., exists=True, file_okay=False, dir_okay=True)) -> None:
    settings = load_settings()
    orchestrator = PipelineOrchestrator(settings)
    manifest = orchestrator.resume(run_dir.resolve())
    typer.echo(f"Run resumed and completed: {manifest.run_dir}")


@app.command("verify-run")
def verify_run(run_dir: Path = typer.Option(..., exists=True, file_okay=False, dir_okay=True)) -> None:
    manifest_path = run_dir.resolve() / "manifest.json"
    if not manifest_path.exists():
        typer.echo(f"Missing manifest: {manifest_path}", err=True)
        raise typer.Exit(code=1)
    typer.echo(f"Manifest OK: {manifest_path}")
    video_path = run_dir / "video" / "final.mp4"
    if not video_path.exists():
        typer.echo(f"Missing final video: {video_path}", err=True)
        raise typer.Exit(code=1)
    typer.echo(f"Video OK: {video_path}")


@app.command("manual-run")
def manual_run(
    quote: str = typer.Option(..., help="Manual poem or quote text"),
    source: str = typer.Option("", help="Optional source"),
    topic: str = typer.Option("手动输入", help="Optional topic label"),
) -> None:
    from quote_video.models import ManualQuoteInput

    settings = load_settings()
    orchestrator = PipelineOrchestrator(settings)
    manifest = orchestrator.run_from_manual_input(ManualQuoteInput(quote=quote, source=source, topic=topic))
    typer.echo(f"Manual run complete: {manifest.run_dir}")


if __name__ == "__main__":
    app()
