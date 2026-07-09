from __future__ import annotations

import streamlit as st


def render_prompt_editor(ctx) -> None:
    st.subheader("提示词编辑")
    prompt_specs = ctx.prompt_loader.list_prompts()
    labels = {spec.prompt_id: spec for spec in prompt_specs}

    left, right = st.columns([0.36, 0.64])
    with left:
        selected_prompt = st.selectbox(
            "选择提示词",
            [spec.prompt_id for spec in prompt_specs],
            format_func=lambda pid: labels[pid].label,
            key="selected_prompt_name",
        )
        spec = labels[selected_prompt]
        st.markdown(f"**用途说明**\n\n{spec.description}")
        if spec.placeholders:
            st.markdown("**必需占位符**")
            for placeholder in spec.placeholders:
                st.code(placeholder)

    with right:
        spec = labels[selected_prompt]
        content = ctx.prompt_loader.read_prompt(selected_prompt)
        edited = st.text_area("编辑正文", value=content, height=360, key=f"edit-{selected_prompt}")
        action_cols = st.columns([1, 1])
        if action_cols[0].button("保存提示词", key=f"save-{selected_prompt}"):
            try:
                path = ctx.prompt_loader.save_prompt(selected_prompt, edited)
                st.success(f"已保存：{path}")
            except Exception as exc:
                st.error(f"保存失败：{exc}")
        preview = ctx.prompt_loader.render_prompt_preview(selected_prompt)
        st.markdown("### 预览")
        st.code(preview, language="text")
