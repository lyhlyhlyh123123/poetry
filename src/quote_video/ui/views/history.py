from __future__ import annotations

from pathlib import Path

import streamlit as st

from quote_video.history import delete_history_entry
from quote_video.ui.state import set_active_module, set_selected_run_dir


def render_history(ctx, selected_run_dir: str | None) -> None:
    st.subheader("历史记录")
    if not ctx.history_entries:
        st.info("当前还没有历史记录。")
        return
    for entry in ctx.history_entries[:50]:
        label = f"{entry.quote or entry.run_id} | {entry.source or '未记录出处'} | {entry.status}"
        with st.expander(label, expanded=False):
            st.caption(f"Run ID：{entry.run_id}")
            st.caption(f"运行目录：{entry.run_dir}")
            actions = st.columns([1, 1, 1])
            if actions[0].button("查看详情", key=f"open-{entry.run_id}"):
                set_selected_run_dir(str(entry.run_dir))
                set_active_module("运行看板")
                st.rerun()
            confirm = actions[1].checkbox("确认删除", key=f"confirm-delete-{entry.run_id}")
            if actions[2].button("删除", key=f"delete-{entry.run_id}"):
                if not confirm:
                    st.warning("请先勾选“确认删除”。")
                else:
                    summary = delete_history_entry(entry, ctx.settings.output_root, ctx.settings.export_root, ctx.settings.export_root / "records.jsonl")
                    if selected_run_dir and Path(selected_run_dir).resolve() == entry.run_dir.resolve():
                        set_selected_run_dir(None)
                    st.success(f"已删除运行目录：{summary.run_dir}")
                    st.rerun()
            media = st.columns(3)
            if entry.wallpaper_path and entry.wallpaper_path.exists():
                media[0].image(str(entry.wallpaper_path), caption="壁纸")
            if entry.card_path and entry.card_path.exists():
                media[1].image(str(entry.card_path), caption="信息页")
            if entry.audio_path and entry.audio_path.exists():
                media[2].audio(str(entry.audio_path))
            if entry.stages:
                stage_rows = [
                    {
                        "阶段": stage.name,
                        "状态": stage.status,
                        "说明": stage.detail,
                    }
                    for stage in entry.stages
                ]
                st.table(stage_rows)
