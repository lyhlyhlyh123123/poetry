from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field


class TextLayer(BaseModel):
    kind: Literal["text"] = "text"
    name: str
    text: str
    region: tuple[int, int, int, int]
    font_role: Literal["quote", "source", "annotation", "label"]
    align: Literal["left", "center"] = "left"


class ImageLayer(BaseModel):
    kind: Literal["image"] = "image"
    name: str
    source_path: Path
    region: tuple[int, int, int, int]
    fit_mode: Literal["contain", "cover_center", "full"] = "contain"


LayerSpec = TextLayer | ImageLayer


class SceneSpec(BaseModel):
    name: str
    duration_seconds: float
    background: str
    layers: list[LayerSpec] = Field(default_factory=list)


class AudioTrack(BaseModel):
    source_path: Path
    offset_seconds: float = 0.0
    volume_multiplier: float = 1.0


class CompositionSpec(BaseModel):
    version: str = "1"
    title: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    output_size: tuple[int, int] = (1080, 1920)
    scenes: list[SceneSpec]
    audio: AudioTrack
    output_path: Path
