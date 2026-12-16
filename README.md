# YouTube Subtitle Studio

**English** | [简体中文](README.zh-CN.md)

Generate Simplified Chinese subtitles for Japanese YouTube videos on Windows, even when the video has no captions. Watch on YouTube with the Chrome extension, use the built-in web player, or export an SRT file.

Speech recognition and translation run on your computer. YouTube access is still required to retrieve audio and play videos. The app uses a Chinese interface. The instructions below include the labels you will see on screen.

## Quick start

You will need 64-bit Windows, [uv](https://github.com/astral-sh/uv), [Node.js](https://nodejs.org/) 22 or later, and a Vulkan-capable graphics driver. Allow about 18 GB of free disk space for installation. Large models and long videos can use substantial system and GPU memory.

1. Clone the repository or download and extract its ZIP file. Keep the `work` and `outputs` folders together.
2. Double-click `outputs/安装运行环境.cmd` to install the runtime. It creates a Python 3.12 environment, downloads dependencies, llama.cpp and about 8.8 GB of model weights, and checks the SHA-256 hashes of the models and llama.cpp archive. If a download fails, run the installer again.
3. Choose one of the two viewing options below. Both use the same local subtitle library.

### Watch directly on YouTube

1. Double-click `outputs/连接Chrome插件.cmd` to register the native messaging host for your Windows user account.
2. Open `chrome://extensions/`, turn on **Developer mode**, select **Load unpacked**, and choose the `outputs/YouTube字幕插件` folder. Pin **放映室 · YouTube AI 中文字幕** to the toolbar.
3. Open a Japanese video on a standard YouTube watch page. Click the extension's **CC** icon or press **Alt+Shift+J**. You can change the shortcut at `chrome://extensions/shortcuts`.
4. Cached subtitles appear immediately. For a new video, the extension starts the local service, shows progress, and displays subtitles when the full video has been processed. You can pause or keep watching while it works.

Click **×** to hide the panel while subtitles stay on screen. Click the extension again to adjust language, font size, position or timing. Use **导入 SRT** to display an existing subtitle file without changing the cache. If you see duplicate subtitles, turn off YouTube's built-in CC.

Switching videos clears the overlay. Click the extension again on the new video. Reloading a tab or switching videos does not cancel a submitted job.

### Use the built-in player

Double-click `outputs/启动字幕放映室.cmd` to open the [local player](http://127.0.0.1:18743/). Paste a YouTube link and click **生成字幕** (Generate subtitles). Click a line in the transcript to jump to it. The gear menu controls playback speed, language, text size, placement and timing. The Chrome extension is optional.

| Shortcut | Action in the local player |
| --- | --- |
| Space or K | Play or pause |
| J / L | Back or forward 10 seconds |
| M | Toggle mute |
| C | Toggle subtitles |
| F / T | Toggle fullscreen or theater mode |

## Output and privacy

The app saves subtitles in `outputs/Subtitles/`. The filename begins with the video ID.

| Filename ending | Contents |
| --- | --- |
| `.zh.srt` | Simplified Chinese |
| `.ja.srt` | Japanese transcript |
| `.zh-ja.srt` | Chinese and Japanese |

The extension uses temporary access to the active tab when you invoke it. It passes the video ID to the local service through Chrome Native Messaging. The service listens on `127.0.0.1:18743` and processes one job at a time. No cloud translation API key is required.

Video metadata, transcripts, translation checkpoints and completed subtitles stay in `work/cache/`. Temporary audio is removed after successful transcription. Interrupted jobs can leave temporary files behind. Git excludes these files, model weights, local runtimes and generated subtitles by default.

## How it works

[yt-dlp](https://github.com/yt-dlp/yt-dlp) retrieves audio, preferring a Japanese track. [Whisper large-v3](https://huggingface.co/Systran/faster-whisper-large-v3) transcribes the full track and detected speech segments. The app combines both passes, then translates batches of dialogue with [Qwen3.5-9B Q4_K_M](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF) running through [llama.cpp](https://github.com/ggml-org/llama.cpp). Each dependency and model is subject to its own license.

Use videos you have permission to process. The app supports recorded Japanese videos up to four hours long with publicly accessible audio. Sign-in requirements, regional restrictions and embedding settings can prevent processing or playback. Large seeks can cause buffering. Music, overlapping voices and proper names may affect accuracy. The app does not translate text drawn on screen.

## Troubleshooting

- **Extension cannot connect.** Check that the extension ID is `jpbedljdkikpigehhlbaekalhgeedlbg`, then run `outputs/连接Chrome插件.cmd` again. Keep the extension folder in place while it is installed.
- **Another job is running.** Wait for it to finish, then try again. Submitting a previously processed video reuses its cache.
- **Moving or uninstalling.** Click **关闭服务** in the local player. Before moving the project, run `work\venv\Scripts\python.exe work\register_bridge.py --remove` from the old project root to unregister the host. Register it again from the new location if needed. Remove the extension separately in Chrome.

## Verification

Run these commands from the project root after installation. The first checks local assets. The second runs the unit tests without a video.

```powershell
.\work\venv\Scripts\python.exe -X utf8 work\setup.py --check
.\work\venv\Scripts\python.exe -X utf8 -m unittest discover -s work -p "test_*.py"
```
