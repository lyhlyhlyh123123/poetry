from __future__ import annotations

import streamlit as st


def init_state() -> None:
    st.session_state.setdefault("active_module", "新建视频")
    st.session_state.setdefault("pending_module", None)
    st.session_state.setdefault("selected_run_dir", None)
    st.session_state.setdefault("selected_prompt_name", "deepseek_system")


def set_selected_run_dir(path: str | None) -> None:
    st.session_state.selected_run_dir = path


def set_active_module(name: str) -> None:
    st.session_state.pending_module = name
