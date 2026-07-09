from datetime import datetime
from pathlib import Path

from quote_video.history import delete_history_entry, find_duplicate, load_history, normalize_quote
from quote_video.models import ApprovalRecord, QuoteDraft, RunManifest


def test_normalize_quote() -> None:
    assert normalize_quote("人生如逆旅，我亦是行人。") == "人生如逆旅我亦是行人"


def test_find_duplicate() -> None:
    from quote_video.models import HistoryEntry

    entry = HistoryEntry(run_id="1", quote="人生如逆旅，我亦是行人。", source="苏轼", topic="手动输入", run_dir=Path("runs/x"))
    assert find_duplicate([entry], "人生如逆旅 我亦是行人") is entry


def test_load_history(tmp_path: Path) -> None:
    run_dir = tmp_path / "runs" / "20260707_foo"
    (run_dir / "content").mkdir(parents=True)
    manifest = RunManifest(run_id="20260707", topic="手动输入", run_dir=run_dir)
    manifest.approval = ApprovalRecord(approved=True, notes="ok")
    manifest.upsert_stage("video", "done", "done")
    manifest.add_asset("video", run_dir / "video" / "final.mp4", "video")
    (run_dir / "manifest.json").write_text(manifest.model_dump_json(indent=2), encoding="utf-8")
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
    (run_dir / "content" / "selected_draft.json").write_text(draft.model_dump_json(indent=2), encoding="utf-8")
    entries = load_history(tmp_path / "runs")
    assert len(entries) == 1
    assert entries[0].quote == "人生如逆旅，我亦是行人。"


def test_delete_history_entry(tmp_path: Path) -> None:
    runs_root = tmp_path / "runs"
    export_root = tmp_path / "exports"
    run_dir = runs_root / "20260707_foo"
    (run_dir / "content").mkdir(parents=True)
    exported_video = export_root / "videos" / "foo" / "foo.mp4"
    exported_video.parent.mkdir(parents=True)
    exported_video.write_bytes(b"x")
    manifest = RunManifest(run_id="20260707", topic="手动输入", run_dir=run_dir)
    manifest.add_asset("export_video", exported_video, "video")
    (run_dir / "manifest.json").write_text(manifest.model_dump_json(indent=2), encoding="utf-8")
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
    (run_dir / "content" / "selected_draft.json").write_text(draft.model_dump_json(indent=2), encoding="utf-8")
    records = export_root / "records.jsonl"
    records.write_text('{"run_dir":"%s"}\n' % run_dir.as_posix(), encoding="utf-8")
    entry = load_history(runs_root)[0]
    summary = delete_history_entry(entry, runs_root, export_root, records)
    assert summary.run_dir == run_dir.resolve()
    assert not run_dir.exists()
    assert not exported_video.exists()
