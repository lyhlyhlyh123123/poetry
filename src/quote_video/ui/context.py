from __future__ import annotations

from dataclasses import dataclass

from quote_video.config import load_settings
from quote_video.history import load_history
from quote_video.pipeline.orchestrator import PipelineOrchestrator
from quote_video.prompt_loader import PromptLoader


@dataclass
class UiContext:
    settings: object
    prompt_loader: PromptLoader
    orchestrator: PipelineOrchestrator
    history_entries: list


def build_context() -> UiContext:
    settings = load_settings()
    prompt_loader = PromptLoader(settings.root_dir / "templates" / "prompts")
    orchestrator = PipelineOrchestrator(settings)
    history_entries = load_history(settings.output_root)
    return UiContext(settings=settings, prompt_loader=prompt_loader, orchestrator=orchestrator, history_entries=history_entries)
