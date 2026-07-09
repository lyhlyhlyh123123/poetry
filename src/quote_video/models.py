from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field


class ManualQuoteInput(BaseModel):
    quote: str
    source: str = ""
    topic: str = "手动输入"


class QuoteDraft(BaseModel):
    topic: str
    hook: str
    quote: str
    source: str
    annotation: str
    closing: str
    tts_script: str
    wallpaper_prompt: str
    visual_mood: str


class QuoteBatch(BaseModel):
    items: list[QuoteDraft]


class ApprovalRecord(BaseModel):
    approved: bool
    reviewer: str = "local-user"
    reviewed_at: datetime = Field(default_factory=datetime.utcnow)
    notes: str = ""


class StageStatus(BaseModel):
    name: str
    status: Literal["pending", "running", "done", "failed"] = "pending"
    detail: str = ""
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class AssetRecord(BaseModel):
    kind: str
    path: Path
    description: str = ""


class RunManifest(BaseModel):
    run_id: str
    topic: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    run_dir: Path
    approval: ApprovalRecord | None = None
    stages: list[StageStatus] = Field(default_factory=list)
    assets: list[AssetRecord] = Field(default_factory=list)

    def upsert_stage(self, name: str, status: str, detail: str = "") -> None:
        for stage in self.stages:
            if stage.name == name:
                stage.status = status
                stage.detail = detail
                stage.updated_at = datetime.utcnow()
                return
        self.stages.append(StageStatus(name=name, status=status, detail=detail))

    def add_asset(self, kind: str, path: Path, description: str = "") -> None:
        self.assets.append(AssetRecord(kind=kind, path=path, description=description))


class HistoryEntry(BaseModel):
    run_id: str
    quote: str
    source: str
    topic: str
    run_dir: Path
    created_at: datetime | None = None
    status: str = "unknown"
    video_path: Path | None = None
    wallpaper_path: Path | None = None
    card_path: Path | None = None
    audio_path: Path | None = None
    stages: list[StageStatus] = Field(default_factory=list)
