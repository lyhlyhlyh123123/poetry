from __future__ import annotations

import streamlit as st

from quote_video.ui.context import build_context
from quote_video.ui.state import init_state
from quote_video.ui.views.dashboard import render_dashboard
from quote_video.ui.views.generate import render_generate
from quote_video.ui.views.history import render_history
from quote_video.ui.views.prompt_editor import render_prompt_editor


MODULES = ["新建视频", "运行看板", "历史记录", "提示词编辑"]


def _select_entry(history_entries, selected_run_dir):
    if not history_entries:
        return None
    if selected_run_dir:
        for entry in history_entries:
            if str(entry.run_dir) == selected_run_dir:
                return entry
    return history_entries[0]


def main() -> None:
    st.set_page_config(page_title="Poetry Video Studio", layout="wide")
    init_state()
    if st.session_state.get("pending_module"):
        st.session_state.active_module = st.session_state.pending_module
        st.session_state.pending_module = None
    ctx = build_context()

    with st.sidebar:
        st.title("Poetry Video Studio")
        active = st.radio("工作台", MODULES, key="active_module")
        st.divider()
        if ctx.history_entries:
            st.caption(f"最近诗词：{ctx.history_entries[0].quote}")
            st.caption(f"记录总数：{len(ctx.history_entries)}")

    selected_entry = _select_entry(ctx.history_entries, st.session_state.get("selected_run_dir"))

    if active == "新建视频":
        render_generate(ctx)
    elif active == "运行看板":
        render_dashboard(ctx, selected_entry)
    elif active == "历史记录":
        render_history(ctx, st.session_state.get("selected_run_dir"))
    elif active == "提示词编辑":
        render_prompt_editor(ctx)
