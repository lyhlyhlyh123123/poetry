from __future__ import annotations

import json
import subprocess
from pathlib import Path

from quote_video.composition.models import CompositionSpec, ImageLayer, SceneSpec, TextLayer


def run_command(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def probe_duration(ffprobe_bin: str, file_path: Path) -> float:
    result = run_command([
        ffprobe_bin,
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "json",
        str(file_path),
    ])
    payload = json.loads(result.stdout)
    return float(payload["format"]["duration"])


def verify_video(ffprobe_bin: str, file_path: Path) -> dict:
    result = run_command([
        ffprobe_bin,
        "-v",
        "error",
        "-show_streams",
        "-show_format",
        "-of",
        "json",
        str(file_path),
    ])
    return json.loads(result.stdout)


def normalize_voice_clone_audio(ffmpeg_bin: str, source_path: Path, output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    run_command([
        ffmpeg_bin,
        "-y",
        "-i",
        str(source_path),
        "-ac",
        "1",
        "-ar",
        "24000",
        "-vn",
        str(output_path),
    ])
    return output_path


def _scene_image_path(composition: CompositionSpec, scene: SceneSpec) -> Path:
    return composition.output_path.parent.parent / "images" / f"scene_{scene.name}.png"


def compose_video_from_composition(ffmpeg_bin: str, composition: CompositionSpec) -> list[str]:
    output_path = composition.output_path
    output_path.parent.mkdir(parents=True, exist_ok=True)
    args = [ffmpeg_bin, "-y"]
    filter_parts: list[str] = []
    concat_refs: list[str] = []
    total_duration = 0.0

    for index, scene in enumerate(composition.scenes):
        scene_path = _scene_image_path(composition, scene)
        total_duration += scene.duration_seconds
        args.extend([
            "-loop",
            "1",
            "-t",
            f"{scene.duration_seconds:.2f}",
            "-i",
            str(scene_path),
        ])
        filter_parts.append(f"[{index}:v]scale=1080:1920,setsar=1[v{index}]")
        concat_refs.append(f"[v{index}]")

    audio_index = len(composition.scenes)
    args.extend(["-i", str(composition.audio.source_path)])
    audio_filter = f"[{audio_index}:a]volume={composition.audio.volume_multiplier:.2f}[a]"
    filter_complex = ";".join(filter_parts + [f"{''.join(concat_refs)}concat=n={len(composition.scenes)}:v=1:a=0[v]", audio_filter])
    args.extend([
        "-filter_complex",
        filter_complex,
        "-map",
        "[v]",
        "-map",
        "[a]",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-t",
        f"{total_duration:.2f}",
        str(output_path),
    ])
    run_command(args)
    return args
