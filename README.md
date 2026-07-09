# Quote Video

一个本地 Python 工具，用来生成古诗词 / 哲思短句竖版视频。

## 功能说明

- 支持手动输入诗句或短句正文
- 使用 DeepSeek 仅补全出处与释义
- 使用固定的 TTS 文案模板生成配音文本
- 使用 DashScope 本地音频复刻音色（`voice-clone`）+ qwen3 TTS 合成旁白
- 使用固定壁纸提示词模板结合诗句正文，通过 ARK 生成壁纸
- 使用 ffmpeg 合成为 1080x1920 竖版 MP4
- 保存运行历史，并按诗句导出视频、音频、卡片、壁纸等产物
- 提供本地 UI，方便查看历史、预览产物和编辑提示词

## 快速开始

1. 安装 Python 3.11+
2. 复制 `.env.example` 为 `.env`，填写 API Key 和本地工具路径
3. 按需修改 `.env` 里的字体路径
4. 运行 `python -m quote_video.cli preflight`
5. 运行 `python -m quote_video.cli voice-clone --audio-path <你的音频文件>`
6. 运行 `python -m quote_video.cli manual-run --quote "..." --source "..."`

## 推荐日常流程

- `python -m quote_video.cli preflight`
- `python -m quote_video.cli voice-clone --audio-path <你的音频文件>`
- `python -m quote_video.cli manual-run --quote "..." --source "..."`

示例：
- `python -m quote_video.cli voice-clone --audio-path E:/vscodeprojects/Poetry/fengyinpeiyin.wav --preferred-name fengyin`
- `python -m quote_video.cli manual-run --quote "行到水穷处，坐看云起时。" --source "王维《终南别业》"`

## 提示词模板

项目运行依赖 `templates/prompts/` 目录下的本地提示词文件，但这些提示词属于私有资产，默认不提交到仓库。

仓库只保留提示词目录说明文件，你需要在本地自行准备以下文件：
- `deepseek_quote_system.txt`
- `deepseek_manual_quote_user.txt`
- `tts_script_template.txt`
- `ark_background.txt`

## CLI 命令

- `python -m quote_video.cli preflight`
- `python -m quote_video.cli voice-clone --audio-path <你的音频文件>`
- `python -m quote_video.cli manual-run --quote "..." --source "..."`
- `python -m quote_video.cli resume --run-dir runs/<id>`
- `python -m quote_video.cli verify-run --run-dir runs/<id>`

## 本地界面

启动方式：

```bash
streamlit run src/quote_video/ui_app.py
```

界面支持：
- 输入诗句并生成新视频
- 预览壁纸、卡片、音频、视频
- 下载最终视频
- 浏览历史记录并避免重复生成
- 查看模型输出与提示词内容
- 安全删除不需要的历史记录
