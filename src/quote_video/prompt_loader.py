from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PromptSpec:
    prompt_id: str
    file_name: str
    label: str
    description: str
    placeholders: tuple[str, ...] = ()


PROMPT_SPECS: tuple[PromptSpec, ...] = (
    PromptSpec("deepseek_system", "deepseek_quote_system.txt", "DeepSeek 系统提示词", "控制 DeepSeek 的全局输出要求。"),
    PromptSpec("deepseek_manual", "deepseek_manual_quote_user.txt", "DeepSeek 手动输入提示词", "手动输入诗词时补全注释与出处。", ("{quote}", "{source}", "{topic}")),
    PromptSpec("tts_script_template", "tts_script_template.txt", "固定配音模板", "控制最终朗读文本的固定格式。", ("{quote}", "{source}", "{annotation}")),
    PromptSpec("ark_wallpaper", "ark_background.txt", "ARK 壁纸提示词", "文生图壁纸成品图模板。"),
)


class PromptLoader:
    def __init__(self, template_dir: Path) -> None:
        self.template_dir = template_dir
        self._spec_map = {spec.prompt_id: spec for spec in PROMPT_SPECS}

    def list_prompts(self) -> list[PromptSpec]:
        return list(PROMPT_SPECS)

    def resolve_prompt_path(self, prompt_id: str) -> Path:
        if prompt_id not in self._spec_map:
            raise KeyError(f"未知提示词 ID: {prompt_id}")
        return (self.template_dir / self._spec_map[prompt_id].file_name).resolve()

    def read(self, name: str) -> str:
        return (self.template_dir / name).read_text(encoding="utf-8")

    def read_prompt(self, prompt_id: str) -> str:
        return self.resolve_prompt_path(prompt_id).read_text(encoding="utf-8")

    def validate_prompt(self, prompt_id: str, content: str) -> None:
        spec = self._spec_map[prompt_id]
        for placeholder in spec.placeholders:
            if placeholder not in content:
                raise ValueError(f"缺少必需占位符：{placeholder}")

    def save_prompt(self, prompt_id: str, content: str) -> Path:
        self.validate_prompt(prompt_id, content)
        path = self.resolve_prompt_path(prompt_id)
        text = content.rstrip() + "\n"
        path.write_text(text, encoding="utf-8")
        return path

    def render_prompt_preview(self, prompt_id: str, sample_values: dict[str, str] | None = None) -> str:
        content = self.read_prompt(prompt_id)
        values = sample_values or {
            "quote": "行到水穷处，坐看云起时。",
            "source": "王维《终南别业》",
            "annotation": "走到尽头时先稳住心境，转机常在从容之间。",
            "topic": "手动输入",
        }
        try:
            return content.format(**values)
        except Exception:
            return content

    def dashboard_prompts(self) -> dict[str, str]:
        return {spec.prompt_id: self.read_prompt(spec.prompt_id) for spec in PROMPT_SPECS}
