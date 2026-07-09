from __future__ import annotations

import streamlit as st

from quote_video.history import find_duplicate
from quote_video.models import ManualQuoteInput
from quote_video.ui.state import set_active_module, set_selected_run_dir


def render_generate(ctx) -> None:
    st.subheader("新建视频")
    quote = st.text_area("诗词正文", height=180, placeholder="在这里输入你要制作的视频诗词正文")
    source = st.text_input("出处（可选）", placeholder="例如：苏轼《临江仙·送钱穆父》")
    topic = st.text_input("主题（可选）", value="手动输入")

    duplicate = find_duplicate(ctx.history_entries, quote) if quote.strip() else None
    if duplicate:
        st.warning(f"检测到相同诗词已生成过：{duplicate.quote}")

    if st.button("启动生成", type="primary", use_container_width=True):
        if not quote.strip():
            st.error("请先输入诗词正文。")
        else:
            with st.spinner("正在生成视频，请稍候..."):
                try:
                    manifest = ctx.orchestrator.run_from_manual_input(ManualQuoteInput(quote=quote.strip(), source=source.strip(), topic=topic.strip() or "手动输入"))
                except Exception as exc:
                    st.error(str(exc))
                    return
            set_selected_run_dir(str(manifest.run_dir))
            set_active_module("运行看板")
            st.success(f"生成完成：{manifest.run_dir}")
            st.rerun()
