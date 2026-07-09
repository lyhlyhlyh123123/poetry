from __future__ import annotations

import json
from pathlib import Path

import httpx
from pydantic import BaseModel
from tenacity import retry, stop_after_attempt, wait_fixed

from quote_video.models import ManualQuoteInput, QuoteDraft


class ManualQuoteEnrichment(BaseModel):
    source: str = ""
    annotation: str


def _ensure_sentence(text: str) -> str:
    cleaned = text.strip()
    if not cleaned:
        return ""
    if cleaned[-1] not in "。！？!?":
        cleaned += "。"
    return cleaned


def _build_fixed_tts_script(quote: str, source: str, annotation: str, template: str) -> str:
    source_value = source.strip() or "未提供出处"
    rendered = template.format(quote=quote.strip(), source=source_value, annotation=annotation.strip()).strip()
    lines = [line.strip() for line in rendered.splitlines() if line.strip()]
    return "".join(_ensure_sentence(line) for line in lines)


class DeepSeekClient:
    def __init__(self, base_url: str, api_key: str, model: str, template_dir: Path) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.template_dir = template_dir

    def _system_prompt(self) -> str:
        return (self.template_dir / "deepseek_quote_system.txt").read_text(encoding="utf-8")

    def _manual_prompt(self, quote_input: ManualQuoteInput) -> str:
        template = (self.template_dir / "deepseek_manual_quote_user.txt").read_text(encoding="utf-8")
        return template.format(
            quote=quote_input.quote,
            source=quote_input.source or "未提供",
            topic=quote_input.topic or "手动输入",
        )

    def _tts_template(self) -> str:
        return (self.template_dir / "tts_script_template.txt").read_text(encoding="utf-8")

    def _wallpaper_prompt(self, quote: str) -> str:
        template = (self.template_dir / "ark_background.txt").read_text(encoding="utf-8")
        return template.format(quote=quote.strip())

    @retry(stop=stop_after_attempt(2), wait=wait_fixed(1))
    def enrich_manual_quote(self, quote_input: ManualQuoteInput) -> tuple[QuoteDraft, dict]:
        payload = {
            "model": self.model,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": self._system_prompt()},
                {"role": "user", "content": self._manual_prompt(quote_input)},
            ],
            "temperature": 0.5,
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        with httpx.Client(timeout=60.0) as client:
            response = client.post(f"{self.base_url}/chat/completions", headers=headers, json=payload)
            response.raise_for_status()
            raw = response.json()

        content = raw["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        enrichment = ManualQuoteEnrichment.model_validate(parsed)
        source = quote_input.source or enrichment.source
        annotation = enrichment.annotation
        draft = QuoteDraft(
            topic=quote_input.topic or "手动输入",
            hook=quote_input.quote,
            quote=quote_input.quote,
            source=source,
            annotation=annotation,
            closing="",
            tts_script=_build_fixed_tts_script(quote_input.quote, source, annotation, self._tts_template()),
            wallpaper_prompt=self._wallpaper_prompt(quote_input.quote),
            visual_mood="沉静、通透、东方意境",
        )
        return draft, raw
