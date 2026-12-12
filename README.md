# 映刻 · 线上影院

[在线体验](https://yingke-cinema.ywu761010.chatgpt.site/)

中文视频网站 WebUI，使用 HTML、CSS 和原生 JavaScript 实现。片库包含 11 部虚构作品，每部提供 12 秒片名预览，展示播放器与浏览体验。

## 本地运行

在仓库根目录执行以下命令，然后打开 [localhost:8000](http://localhost:8000/)。

```sh
python -m http.server 8000 --directory dist
```

Windows 也可将 `python` 换成 `py`。部署到静态托管平台时将发布目录设为 `dist`，无需安装前端依赖。

## 使用说明

- 按片名或类型搜索，或浏览电影、剧集、动漫与纪录片。
- 播放时可切换英语合成配音与纯配乐。配音版附简体中文字幕。
- 收藏、历史记录、音轨偏好与播放进度保存在当前浏览器的 localStorage 中。

## 项目结构

- `dist/index.html` 和 `dist/app.js` 包含界面、模拟片库和播放逻辑。
- `dist/*.webp` 是海报，`*.mp4` 和 `*-score.mp4` 分别是配音和纯配乐预览，`*.vtt` 是同步字幕。
- `studio/scores.py` 是可选的配乐与音效生成脚本。预览文件已包含在仓库中，日常运行无需重新生成。

如需重新混音，请在 Linux 环境中准备 Python、NumPy、SciPy、带 flite 和 rubberband 的 FFmpeg、FluidSynth 和 TimGM6mb 音色库。脚本按 Debian 的库名与路径配置。在项目根目录运行 `python studio/scores.py 0` 可重新生成第一部作品的两版预览和字幕，会覆盖对应文件。
