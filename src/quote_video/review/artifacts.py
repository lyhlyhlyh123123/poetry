from __future__ import annotations

import json
from pathlib import Path

from quote_video.models import ApprovalRecord, QuoteBatch, QuoteDraft
from quote_video.render.card_renderer import render_card


def write_draft_bundle(run_dir: Path, batch: QuoteBatch, raw_response: dict) -> None:
    content_dir = run_dir / "content"
    review_dir = run_dir / "review"
    content_dir.mkdir(parents=True, exist_ok=True)
    review_dir.mkdir(parents=True, exist_ok=True)
    (content_dir / "raw_deepseek_response.json").write_text(json.dumps(raw_response, ensure_ascii=False, indent=2), encoding="utf-8")
    (content_dir / "draft.json").write_text(batch.model_dump_json(indent=2), encoding="utf-8")


def write_review_text(run_dir: Path, batch: QuoteBatch) -> Path:
    review_path = run_dir / "review" / "review.txt"
    parts: list[str] = []
    for index, item in enumerate(batch.items, start=1):
        parts.append(f"[{index}] {item.quote}")
        parts.append(f"hook: {item.hook}")
        parts.append(f"source: {item.source}")
        parts.append(f"annotation: {item.annotation}")
        parts.append(f"tts: {item.tts_script}")
        parts.append(f"mood: {item.visual_mood}")
        parts.append("")
    review_path.write_text("\n".join(parts).strip() + "\n", encoding="utf-8")
    return review_path


def render_previews(
    run_dir: Path,
    batch: QuoteBatch,
    regular_font_path: Path,
    bold_font_path: Path,
    mono_font_path: Path,
    background: str,
) -> list[Path]:
    paths: list[Path] = []
    for index, item in enumerate(batch.items, start=1):
        preview_path = run_dir / "review" / f"card_preview_{index:02d}.png"
        render_card(item, preview_path, regular_font_path, bold_font_path, mono_font_path, background)
        paths.append(preview_path)
    return paths


def write_selected_draft(run_dir: Path, draft: QuoteDraft) -> Path:
    selected_path = run_dir / "content" / "selected_draft.json"
    selected_path.write_text(draft.model_dump_json(indent=2), encoding="utf-8")
    return selected_path


def write_approval(run_dir: Path, approval: ApprovalRecord) -> Path:
    approval_path = run_dir / "review" / "approval.json"
    approval_path.write_text(approval.model_dump_json(indent=2), encoding="utf-8")
    return approval_path
