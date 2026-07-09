from __future__ import annotations

import json
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

from quote_video.models import HistoryEntry, QuoteDraft, RunManifest


@dataclass
class DeleteSummary:
    run_dir: Path
    deleted_exports: list[Path]
    kept_shared_exports: list[Path]


def normalize_quote(text: str) -> str:
    return re.sub(r"[\s，。、；：！？,.!?;:]", "", text).strip()


def load_history(runs_root: Path) -> list[HistoryEntry]:
    entries: list[HistoryEntry] = []
    if not runs_root.exists():
        return entries
    for run_dir in sorted(runs_root.iterdir(), reverse=True):
        manifest_path = run_dir / "manifest.json"
        if not manifest_path.exists():
            continue
        try:
            manifest = RunManifest.model_validate_json(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            continue
        draft_path = run_dir / "content" / "selected_draft.json"
        quote = ""
        source = ""
        if draft_path.exists():
            try:
                draft = QuoteDraft.model_validate_json(draft_path.read_text(encoding="utf-8"))
                quote = draft.quote
                source = draft.source
            except Exception:
                pass
        asset_map = {asset.kind: asset.path for asset in manifest.assets}
        status = manifest.stages[-1].status if manifest.stages else "unknown"
        entries.append(
            HistoryEntry(
                run_id=manifest.run_id,
                quote=quote,
                source=source,
                topic=manifest.topic,
                run_dir=manifest.run_dir,
                created_at=manifest.created_at,
                status=status,
                video_path=asset_map.get("export_video") or asset_map.get("video"),
                wallpaper_path=asset_map.get("export_wallpaper") or asset_map.get("wallpaper"),
                card_path=asset_map.get("export_card") or asset_map.get("card"),
                audio_path=asset_map.get("export_audio") or asset_map.get("audio"),
                stages=manifest.stages,
            )
        )
    return entries


def find_duplicate(entries: list[HistoryEntry], quote: str) -> HistoryEntry | None:
    needle = normalize_quote(quote)
    for entry in entries:
        if entry.quote and normalize_quote(entry.quote) == needle:
            return entry
    return None


def append_record_line(record_file: Path, draft: QuoteDraft, run_dir: Path) -> None:
    record_file.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "quote": draft.quote,
        "source": draft.source,
        "topic": draft.topic,
        "run_dir": str(run_dir),
    }
    with record_file.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False) + "\n")


def _other_manifest_export_paths(runs_root: Path, excluded_run_dir: Path) -> set[Path]:
    referenced: set[Path] = set()
    for run_dir in runs_root.iterdir() if runs_root.exists() else []:
        if run_dir.resolve() == excluded_run_dir.resolve():
            continue
        manifest_path = run_dir / "manifest.json"
        if not manifest_path.exists():
            continue
        try:
            manifest = RunManifest.model_validate_json(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            continue
        for asset in manifest.assets:
            if asset.kind.startswith("export_"):
                referenced.add(asset.path.resolve())
    return referenced


def _rewrite_records_file(records_file: Path, deleted_run_dir: Path) -> None:
    if not records_file.exists():
        return
    kept_lines: list[str] = []
    for line in records_file.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            payload = json.loads(line)
        except Exception:
            kept_lines.append(line)
            continue
        if Path(payload.get("run_dir", "")).resolve() == deleted_run_dir.resolve():
            continue
        kept_lines.append(json.dumps(payload, ensure_ascii=False))
    records_file.write_text(("\n".join(kept_lines) + "\n") if kept_lines else "", encoding="utf-8")


def delete_history_entry(entry: HistoryEntry, runs_root: Path, export_root: Path, records_file: Path) -> DeleteSummary:
    run_dir = entry.run_dir.resolve()
    if runs_root.resolve() not in run_dir.parents:
        raise ValueError(f"Refusing to delete run outside output root: {run_dir}")
    manifest_path = run_dir / "manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Missing manifest for deletion: {manifest_path}")
    manifest = RunManifest.model_validate_json(manifest_path.read_text(encoding="utf-8"))
    referenced_elsewhere = _other_manifest_export_paths(runs_root.resolve(), run_dir)
    deleted_exports: list[Path] = []
    kept_shared_exports: list[Path] = []
    for asset in manifest.assets:
        if not asset.kind.startswith("export_"):
            continue
        target = asset.path.resolve()
        if target in referenced_elsewhere:
            kept_shared_exports.append(target)
            continue
        if target.exists():
            target.unlink()
            deleted_exports.append(target)
            parent = target.parent
            if parent.exists() and not any(parent.iterdir()):
                parent.rmdir()
    shutil.rmtree(run_dir)
    _rewrite_records_file(records_file, run_dir)
    return DeleteSummary(run_dir=run_dir, deleted_exports=deleted_exports, kept_shared_exports=kept_shared_exports)
