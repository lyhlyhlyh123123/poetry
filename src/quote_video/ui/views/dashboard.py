from __future__ import annotations

from pathlib import Path

import streamlit as st

from quote_video.ui.run_artifacts import load_json


def _card(title: str, body: str) -> None:
    st.markdown(f"### {title}")
    st.markdown(body)


def render_dashboard(ctx, selected_entry) -> None:
    st.subheader("运行看板")
    if not selected_entry:
        st.info("当前还没有可展示的运行记录。")
        return

    run_dir = selected_entry.run_dir
    selected_draft = load_json(run_dir / "content" / "selected_draft.json") or {}
    raw_deepseek = load_json(run_dir / "content" / "raw_deepseek_response.json")
    tts_response = load_json(run_dir / "audio" / "tts_response.json") or {}
    composition = load_json(run_dir / "composition" / "composition.json") or {}
    manifest = load_json(run_dir / "manifest.json") or {}

    scenes = composition.get("scenes", [])
    total_duration = sum(scene.get("duration_seconds", 0) for scene in scenes)
    top = st.columns(5)
    top[0].metric("运行状态", selected_entry.status)
    top[1].metric("场景数量", str(len(scenes)))
    top[2].metric("总时长", f"{total_duration:.1f}s")
    top[3].metric("诗词", selected_entry.quote or "-")
    top[4].metric("出处", selected_entry.source or "未记录")
    st.caption(f"运行目录：{run_dir}")

    summary_cols = st.columns([1.2, 1])
    with summary_cols[0]:
        st.markdown("### 内容摘要")
        st.markdown(f"**诗句**\n\n{selected_draft.get('quote', '未找到')}\n")
        st.markdown(f"**出自**\n\n{selected_draft.get('source', '未找到')}\n")
        st.markdown(f"**释义**\n\n{selected_draft.get('annotation', '未找到')}\n")
        st.markdown(f"**配音文本**\n\n{selected_draft.get('tts_script', '未找到')}\n")
        st.markdown(f"**风格氛围**\n\n{selected_draft.get('visual_mood', '未找到')}\n")

    with summary_cols[1]:
        st.markdown("### 壁纸生成提示词")
        st.caption("当前这条提示词不再由 DeepSeek 生成，而是由固定壁纸模板结合诗句自动生成。")
        st.text_area("壁纸提示词", selected_draft.get("wallpaper_prompt", "未找到"), height=220, disabled=True)
        scene_rows = [
            {
                "场景": scene.get("name"),
                "时长(秒)": scene.get("duration_seconds"),
                "图层数": len(scene.get("layers", [])),
            }
            for scene in scenes
        ]
        st.markdown("### Composition 摘要")
        if scene_rows:
            st.table(scene_rows)
        else:
            st.info("未找到 composition 场景信息。")

    asset_cols = st.columns(3)
    if selected_entry.wallpaper_path and selected_entry.wallpaper_path.exists():
        asset_cols[0].image(str(selected_entry.wallpaper_path), caption="壁纸成品")
    if selected_entry.card_path and selected_entry.card_path.exists():
        asset_cols[1].image(str(selected_entry.card_path), caption="信息页预览")
    if selected_entry.audio_path and selected_entry.audio_path.exists():
        asset_cols[2].audio(str(selected_entry.audio_path))

    st.markdown("### 成片与产物")
    if selected_entry.video_path and selected_entry.video_path.exists():
        st.video(str(selected_entry.video_path))
        with open(selected_entry.video_path, "rb") as handle:
            st.download_button("下载视频", handle.read(), file_name=selected_entry.video_path.name, mime="video/mp4", key=f"download-{selected_entry.run_id}")

    asset_rows = []
    for asset in manifest.get("assets", []):
        if asset.get("kind") in {"video", "export_video", "wallpaper", "export_wallpaper", "audio", "export_audio", "composition", "export_composition", "card", "export_card"}:
            asset_rows.append(
                {
                    "类型": asset.get("kind"),
                    "说明": asset.get("description"),
                    "路径": asset.get("path"),
                }
            )
    if asset_rows:
        st.table(asset_rows)

    with st.expander("调试信息", expanded=False):
        if tts_response:
            st.markdown("**TTS 响应**")
            st.json(tts_response, expanded=False)
        if raw_deepseek:
            st.markdown("**DeepSeek 原始响应**")
            st.json(raw_deepseek, expanded=False)
        if manifest:
            st.markdown("**Manifest**")
            st.json(manifest, expanded=False)
