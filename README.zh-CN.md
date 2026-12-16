# 日语字幕放映室 · YouTube Subtitle Studio

[English](README.md) | **简体中文**

在 Windows 电脑上把日语 YouTube 视频的对白转成中文字幕。原视频没有字幕也能使用。语音识别和翻译在本机运行，视频播放需要连接 YouTube。

## 第一次安装

1. 准备 Windows x64、支持 Vulkan 的显卡驱动、[uv](https://github.com/astral-sh/uv) 和 [Node.js](https://nodejs.org/) 22 或更新版本。请预留约 18 GB 磁盘空间。处理较长的视频需要充足的内存和显存。
2. 克隆仓库或解压源码。双击 `outputs/安装运行环境.cmd`，让 uv 准备 Python 3.12 环境。安装程序会下载运行库、约 8.8 GB 的模型和 llama.cpp，并对模型和压缩包校验 SHA-256。若下载失败，可以重新运行，已通过校验的文件会复用。
3. 双击 `outputs/启动字幕放映室.cmd`。浏览器会打开 [本地放映室](http://127.0.0.1:18743/)。若端口已被另一份放映室占用，请先在旧页面点击「关闭服务」。
4. 粘贴 YouTube 视频链接，点击「生成字幕」。处理完成后，播放器会显示视频和可点击的对白列表。关闭所有页面且无任务约半小时后，本地服务会退出。

## 直接在 YouTube 上显示中文字幕

首次使用扩展，在本机环境安装完成后执行以下步骤。

1. 双击 `outputs/连接Chrome插件.cmd`，为当前 Windows 用户注册本机字幕连接。它只允许本项目指定的 Chrome 扩展 ID 访问。
2. 打开 `chrome://extensions/`，打开「开发者模式」，选择「加载已解压的扩展程序」，选中 `outputs/YouTube字幕插件` 文件夹。可从 Chrome 的拼图菜单将「放映室 · YouTube AI 中文字幕」固定到工具栏。
3. 打开普通的 YouTube 视频播放页，点击扩展图标。也可以尝试 Alt+Shift+J，在 `chrome://extensions/shortcuts` 可更改。扩展只在点击后读取当前标签页，仅向本地程序发送视频 ID，无需预先启动放映室。
4. 有缓存时直接显示，否则先读取音轨，在本机生成整段字幕，完成后自动显示。等候时可以继续观看，或按暂停。按面板的 × 收起面板不影响生成。再次点击扩展图标调整位置、字号、语言和时间，或选择导入外部 SRT。
5. 切换视频后字幕会移除。重新点击扩展即可连接新视频。刷新页面或切换视频不会取消已提交的本地任务。遇到占用提示，等待上一条任务结束后重试。若同时看到两套字幕，可关掉 YouTube 自带的 CC。

已加载旧版扩展时，需要重新加载扩展并确认新增的本机通信权限。若无法连接，检查扩展 ID 是否为 `jpbedljdkikpigehhlbaekalhgeedlbg`，双击「连接Chrome插件.cmd」并重试。如需取消注册，在项目根目录执行 `work\venv\Scripts\python.exe work\register_bridge.py --remove`。移动项目之前请在原目录取消注册，移动后重新连接。

## 播放与导出

- 在控制栏拖动进度条或点击台词跳转。按 **CC** 切换字幕，打开齿轮调整语言、字号、位置、字幕时间和倍速。全屏时将光标移到画面底部即可显示控制栏。
- 空格或 K 播放与暂停，J / L 跳转 10 秒，M 静音，C 切换字幕，F 全屏，T 剧场模式。快捷键在本地播放器页面获得焦点时生效。
- 字幕保存在 `outputs/Subtitles/`。文件名后缀 `.zh.srt`、`.ja.srt`、`.zh-ja.srt` 分别对应简体中文、日文和中日双语。
- 本地放映室可以独立使用。扩展里的「导入 SRT」只在当前视频覆盖显示，不修改缓存。

## 工作原理与限制

[yt-dlp](https://github.com/yt-dlp/yt-dlp) 获取音轨，优先日语。工具用 [Whisper large-v3](https://huggingface.co/Systran/faster-whisper-large-v3) 结合整段扫描与语音检测转写，再通过 [llama.cpp](https://github.com/ggml-org/llama.cpp) 在本机运行 [Qwen3.5-9B Q4_K_M](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF) 分批翻译。无需在线翻译服务密钥。各依赖和模型适用其各自的许可条款。

仅处理有权使用、音轨公开可读、时长不超过 4 小时的日语录播视频。部分视频可能受登录、地区或嵌入限制。远距离跳转偶尔会触发 YouTube 缓冲或播放错误。背景音乐、多人重叠对白和人名可能导致听写或翻译错误，画面中文字不会自动识别。

## 数据与维护

- 本地服务仅监听 `127.0.0.1:18743`，同一时间处理一个任务。音轨下载和播放需要访问 YouTube。成功识别后删除临时音轨，异常中断可能留下临时文件。
- `work/cache/` 保存影片信息、识别结果、翻译进度和已完成的字幕。再次提交链接会复用结果。迁移片库时，在本机复制对应的 `.meta.json`、`.final.json` 及导出的 SRT 即可。
- Git 仅跟踪源码、说明、安装和启动脚本。模型、虚拟环境、缓存、日志、截图、字幕和影片均未包含在仓库中。新增源文件时请相应更新 `.gitignore`。
- 在仓库根目录执行以下命令可验证模型和运行环境，或运行不依赖影片的单元测试。

```powershell
.\work\venv\Scripts\python.exe -X utf8 work\setup.py --check
.\work\venv\Scripts\python.exe -X utf8 -m unittest discover -s work -p "test_*.py"
```
