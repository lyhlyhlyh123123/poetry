from __future__ import annotations

from pathlib import Path

from quote_video.composition.models import CompositionSpec


def save_composition(composition: CompositionSpec, file_path: Path) -> Path:
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(composition.model_dump_json(indent=2), encoding="utf-8")
    return file_path


def load_composition(file_path: Path) -> CompositionSpec:
    return CompositionSpec.model_validate_json(file_path.read_text(encoding="utf-8"))
