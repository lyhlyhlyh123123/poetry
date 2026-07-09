from pathlib import Path

import pytest

from quote_video.prompt_loader import PromptLoader


def test_prompt_loader_lists_prompts(tmp_path: Path) -> None:
    prompt_dir = tmp_path / "prompts"
    prompt_dir.mkdir()
    for name in [
        "deepseek_quote_system.txt",
        "deepseek_manual_quote_user.txt",
        "tts_script_template.txt",
        "ark_background.txt",
    ]:
        (prompt_dir / name).write_text("x\n", encoding="utf-8")
    loader = PromptLoader(prompt_dir)
    assert len(loader.list_prompts()) >= 4


def test_prompt_loader_save_and_validate(tmp_path: Path) -> None:
    prompt_dir = tmp_path / "prompts"
    prompt_dir.mkdir()
    (prompt_dir / "tts_script_template.txt").write_text("{quote}\n出自：{source}\n释义：{annotation}\n", encoding="utf-8")
    for name in [
        "deepseek_quote_system.txt",
        "deepseek_manual_quote_user.txt",
        "ark_background.txt",
    ]:
        (prompt_dir / name).write_text("x\n", encoding="utf-8")
    loader = PromptLoader(prompt_dir)
    saved = loader.save_prompt("tts_script_template", "{quote}\n出自：{source}\n释义：{annotation}\n")
    assert saved.read_text(encoding="utf-8").endswith("\n")
    with pytest.raises(ValueError):
        loader.save_prompt("tts_script_template", "{quote}\n出自：{source}\n")


def test_prompt_loader_preview(tmp_path: Path) -> None:
    prompt_dir = tmp_path / "prompts"
    prompt_dir.mkdir()
    (prompt_dir / "tts_script_template.txt").write_text("{quote}\n出自：{source}\n释义：{annotation}\n", encoding="utf-8")
    for name in [
        "deepseek_quote_system.txt",
        "deepseek_manual_quote_user.txt",
        "ark_background.txt",
    ]:
        (prompt_dir / name).write_text("x\n", encoding="utf-8")
    loader = PromptLoader(prompt_dir)
    preview = loader.render_prompt_preview("tts_script_template")
    assert "行到水穷处" in preview
