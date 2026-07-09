from __future__ import annotations

import json
import re
import shutil
from datetime import datetime
from pathlib import Path

from quote_video.clients.dashscope import DashScopeClient
from quote_video.clients.deepseek import DeepSeekClient
from quote_video.clients.volcengine_ark import VolcengineArkClient
from quote_video.composition import build_quote_composition, load_composition, render_composition, save_composition
from quote_video.config import Settings
from quote_video.history import append_record_line
from quote_video.media.ffmpeg import normalize_voice_clone_audio, probe_duration, verify_video
from quote_video.models import ApprovalRecord, ManualQuoteInput, QuoteBatch, QuoteDraft, RunManifest
from quote_video.render.card_renderer import render_scene_preview
from quote_video.review.artifacts import write_approval, write_draft_bundle, write_review_text, write_selected_draft

STAGES = [
    "content_generation",
    "selection",
    "wallpaper_generation",
    "tts",
    "composition",
    "video",
    "export",
]


class PipelineOrchestrator:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.prompt_dir = settings.root_dir / "templates" / "prompts"
        self.records_file = settings.export_root / "records.jsonl"
        self.deepseek = DeepSeekClient(settings.deepseek_base_url, settings.deepseek_api_key, settings.deepseek_model, self.prompt_dir)
        self.dashscope = DashScopeClient(
            settings.dashscope_base_url,
            settings.dashscope_api_key,
            settings.dashscope_voice_enrollment_model,
            settings.dashscope_tts_model,
            settings.dashscope_voice_clone_target_model,
            settings.dashscope_preferred_voice_name,
            settings.dashscope_voice_id,
        )
        self.ark = VolcengineArkClient(
            settings.volcengine_ark_base_url,
            settings.volcengine_ark_api_key,
            settings.volcengine_ark_image_model,
            settings.volcengine_ark_image_size,
            settings.volcengine_disable_watermark,
        )

    def create_run(self, topic: str) -> RunManifest:
        run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_topic = self._slugify(topic)
        run_dir = self.settings.output_root / f"{run_id}_{safe_topic}"
        run_dir.mkdir(parents=True, exist_ok=True)
        manifest = RunManifest(run_id=run_id, topic=topic, run_dir=run_dir)
        for stage in STAGES:
            manifest.upsert_stage(stage, "pending")
        self._save_manifest(manifest)
        return manifest

    def load_run(self, run_dir: Path) -> RunManifest:
        manifest_path = run_dir / "manifest.json"
        return RunManifest.model_validate_json(manifest_path.read_text(encoding="utf-8"))

    def run_from_manual_input(self, quote_input: ManualQuoteInput) -> RunManifest:
        manifest = self.create_run(quote_input.topic or "手动输入")
        manifest.upsert_stage("content_generation", "running", "Generating annotation and source from manual quote input.")
        self._save_manifest(manifest)
        draft, raw = self.deepseek.enrich_manual_quote(quote_input)
        manual_batch = QuoteBatch(items=[draft])
        write_draft_bundle(manifest.run_dir, manual_batch, raw)
        write_review_text(manifest.run_dir, manual_batch)
        write_selected_draft(manifest.run_dir, draft)
        selection = ApprovalRecord(approved=True, notes="Manual input selected")
        manifest.approval = selection
        write_approval(manifest.run_dir, selection)
        manifest.upsert_stage("content_generation", "done", "DeepSeek enriched the manual quote input.")
        manifest.upsert_stage("selection", "done", "Manual input selected.")
        self._save_manifest(manifest)
        manifest = self._rename_run_for_quote(manifest, draft.quote)
        self._finish_pipeline(manifest, draft)
        return manifest

    def resume(self, run_dir: Path) -> RunManifest:
        manifest = self.load_run(run_dir)
        draft = self._load_selected_draft(run_dir)
        if self._stage_status(manifest, "wallpaper_generation") != "done":
            self._generate_wallpaper(manifest, draft)
        if self._stage_status(manifest, "tts") != "done":
            self._synthesize_audio(manifest, draft)
        if self._stage_status(manifest, "composition") != "done":
            self._build_and_render_composition(manifest, draft)
        if self._stage_status(manifest, "video") != "done":
            self._render_video_from_composition(manifest)
        if self._stage_status(manifest, "export") != "done":
            self._export_outputs(manifest, draft)
        return manifest

    def clone_voice(self, audio_path: Path, preferred_name: str | None = None) -> tuple[str, dict]:
        normalized_path = self.settings.output_root / "voice_clone" / "normalized_source.wav"
        normalize_voice_clone_audio(self.settings.ffmpeg_bin, audio_path, normalized_path)
        return self.dashscope.clone_voice(normalized_path, preferred_name)

    def _finish_pipeline(self, manifest: RunManifest, draft: QuoteDraft) -> None:
        self._generate_wallpaper(manifest, draft)
        self._synthesize_audio(manifest, draft)
        self._build_and_render_composition(manifest, draft)
        self._render_video_from_composition(manifest)
        self._export_outputs(manifest, draft)
        append_record_line(self.records_file, draft, manifest.run_dir)

    def _generate_wallpaper(self, manifest: RunManifest, draft: QuoteDraft) -> Path:
        manifest.upsert_stage("wallpaper_generation", "running")
        self._save_manifest(manifest)
        images_dir = manifest.run_dir / "images"
        images_dir.mkdir(parents=True, exist_ok=True)
        wallpaper_path = images_dir / "wallpaper.png"
        try:
            self.ark.generate_wallpaper(draft.wallpaper_prompt, wallpaper_path)
        except Exception as exc:  # pragma: no cover
            manifest.upsert_stage("wallpaper_generation", "failed", f"ARK 壁纸生成失败：{exc}")
            self._save_manifest(manifest)
            raise RuntimeError(f"ARK 壁纸生成失败：{exc}") from exc
        detail = "Generated complete wallpaper image with ARK."
        manifest.add_asset("wallpaper", wallpaper_path, detail)
        manifest.upsert_stage("wallpaper_generation", "done", detail)
        self._save_manifest(manifest)
        return wallpaper_path

    def _synthesize_audio(self, manifest: RunManifest, draft: QuoteDraft) -> Path:
        manifest.upsert_stage("tts", "running")
        self._save_manifest(manifest)
        audio_path = manifest.run_dir / "audio" / "narration.wav"
        audio_path.parent.mkdir(parents=True, exist_ok=True)
        response = self.dashscope.synthesize(draft.tts_script, audio_path)
        (manifest.run_dir / "audio" / "tts_response.json").write_text(json.dumps(response, ensure_ascii=False, indent=2), encoding="utf-8")
        manifest.add_asset("audio", audio_path, "Synthesized narration.")
        manifest.upsert_stage("tts", "done", "Synthesized narration.")
        self._save_manifest(manifest)
        return audio_path

    def _build_and_render_composition(self, manifest: RunManifest, draft: QuoteDraft) -> Path:
        manifest.upsert_stage("composition", "running")
        self._save_manifest(manifest)
        wallpaper_path = manifest.run_dir / "images" / "wallpaper.png"
        audio_path = manifest.run_dir / "audio" / "narration.wav"
        audio_duration = probe_duration(self.settings.ffprobe_bin, audio_path)
        composition = build_quote_composition(
            draft,
            card_background=self.settings.card_background,
            wallpaper_path=wallpaper_path,
            audio_path=audio_path,
            output_path=manifest.run_dir / "video" / "final.mp4",
            card_duration=max(audio_duration, 8.0),
            wallpaper_duration=3.0,
            narration_volume=self.settings.narration_volume,
        )
        composition_path = manifest.run_dir / "composition" / "composition.json"
        save_composition(composition, composition_path)
        manifest.add_asset("composition", composition_path, "Saved composition specification.")
        for scene in composition.scenes:
            scene_preview = manifest.run_dir / "images" / f"scene_{scene.name}.png"
            render_scene_preview(scene, scene_preview, self.settings.font_sc_path, self.settings.font_sc_bold_path, self.settings.font_mono_path)
            if scene.name == "info-card":
                manifest.add_asset("card", scene_preview, "Rendered info-card scene preview.")
        manifest.upsert_stage("composition", "done", "Built composition and rendered scene previews.")
        self._save_manifest(manifest)
        return composition_path

    def _render_video_from_composition(self, manifest: RunManifest) -> Path:
        manifest.upsert_stage("video", "running")
        self._save_manifest(manifest)
        composition = load_composition(manifest.run_dir / "composition" / "composition.json")
        output_path = render_composition(self.settings.ffmpeg_bin, composition)
        meta = verify_video(self.settings.ffprobe_bin, output_path)
        (manifest.run_dir / "video" / "ffprobe.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        manifest.add_asset("video", output_path, "Rendered final video from composition.")
        manifest.upsert_stage("video", "done", "Rendered final video from composition.")
        self._save_manifest(manifest)
        return output_path

    def _export_outputs(self, manifest: RunManifest, draft: QuoteDraft) -> None:
        manifest.upsert_stage("export", "running")
        self._save_manifest(manifest)
        slug = self._slugify(draft.quote)
        export_root = self.settings.export_root
        targets = {
            "video": export_root / "videos" / slug / f"{slug}.mp4",
            "wallpaper": export_root / "wallpapers" / slug / f"{slug}.png",
            "card": export_root / "cards" / slug / f"{slug}.png",
            "audio": export_root / "audio" / slug / f"{slug}.wav",
            "composition": export_root / "compositions" / slug / f"{slug}.json",
        }
        sources = {
            "video": manifest.run_dir / "video" / "final.mp4",
            "wallpaper": manifest.run_dir / "images" / "wallpaper.png",
            "card": manifest.run_dir / "images" / "scene_info-card.png",
            "audio": manifest.run_dir / "audio" / "narration.wav",
            "composition": manifest.run_dir / "composition" / "composition.json",
        }
        for kind, source in sources.items():
            target = targets[kind]
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            manifest.add_asset(f"export_{kind}", target, f"Exported {kind} by quote name.")
        manifest.upsert_stage("export", "done", "Exported video, wallpaper, card, audio, and composition.")
        self._save_manifest(manifest)

    def _rename_run_for_quote(self, manifest: RunManifest, quote: str) -> RunManifest:
        slug = self._slugify(quote)
        new_run_dir = self.settings.output_root / f"{manifest.run_id}_{slug}"
        if manifest.run_dir == new_run_dir:
            return manifest
        if manifest.run_dir.exists() and not new_run_dir.exists():
            manifest.run_dir.rename(new_run_dir)
        manifest.run_dir = new_run_dir
        self._save_manifest(manifest)
        return manifest

    def _load_selected_draft(self, run_dir: Path) -> QuoteDraft:
        return QuoteDraft.model_validate_json((run_dir / "content" / "selected_draft.json").read_text(encoding="utf-8"))

    def _stage_status(self, manifest: RunManifest, stage_name: str) -> str:
        for stage in manifest.stages:
            if stage.name == stage_name:
                return stage.status
        return "pending"

    def _slugify(self, text: str) -> str:
        cleaned = re.sub(r"[\\/:*?\"<>|]", "", text)
        cleaned = cleaned.replace("\n", "").replace("\r", "").strip()
        cleaned = cleaned.replace("，", "_").replace("。", "").replace("、", "_")
        cleaned = re.sub(r"\s+", "_", cleaned)
        return cleaned[:80] or "quote"

    def _save_manifest(self, manifest: RunManifest) -> None:
        manifest.run_dir.mkdir(parents=True, exist_ok=True)
        (manifest.run_dir / "manifest.json").write_text(manifest.model_dump_json(indent=2), encoding="utf-8")
