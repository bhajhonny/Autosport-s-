# AutoShorts V2

AutoShorts V2 creates **three separate narrated 3D story videos per daily run**:

1. `roblox` — blocky Roblox-inspired characters and cinematic lighting.
2. `cartoon` — more expressive proportions, larger faces and a brighter palette.
3. `stickman` — a lightweight articulated stick-figure rig with facial expressions.

All three styles share the same story/audio/render pipeline, but each style gets its own story-generation prompt, title-history file and render pass. English and Hindi are supported. The daily GitHub Actions run uses the repository variable `DEFAULT_LANGUAGE` (defaults to English); manual runs let you choose `en` or `hi` and all styles or one style.

## Free architecture

- Groq then Gemini free-tier model fallback for story generation.
- Kokoro ONNX TTS and local music/SFX pipeline.
- Three.js, Playwright/Chromium and FFmpeg rendering.
- Public GitHub repository Actions schedule.
- Telegram delivery with an explicit 49 MB preflight check.
- Manual publishing: videos are delivered to you; nothing is automatically posted publicly.

## GitHub setup

1. Keep the repository public if you rely on free standard GitHub-hosted runner minutes.
2. Add repository secrets: `GROQ_API_KEY`, `GEMINI_API_KEY`, `TG_TOKEN`, `TG_CHAT_ID`.
3. Optional repository variable: `DEFAULT_LANGUAGE` = `en` or `hi`.
4. Run **Actions → AutoShorts V2 — 3 visual styles → Run workflow** to test.
5. The daily schedule runs at 04:00 UTC (09:30 India time) and creates one video per style.
6. Each video and its script is retained as an artifact for 3 days.

## Windows

Install Python 3.11, Node.js 20, FFmpeg and the project dependencies. Run `make_video.bat`. It renders styles sequentially and defaults to two render workers to reduce memory pressure on lower-spec PCs. First run downloads Kokoro ONNX model files.

To create only one style, change `VIDEO_STYLE=all` in `make_video.bat` to `roblox`, `cartoon`, or `stickman`. Set `LANGUAGE=hi` for Hindi.

## Output

`videos/` contains three timestamped MP4 files and matching caption/tag text files. Target format is vertical 1080×1920 at 30 FPS. Upload manually to YouTube Shorts and Instagram Reels.

## Notes

- Three parallel Actions jobs target roughly the current per-video render time, rather than rendering all three sequentially.
- Telegram files are compressed to 2200 kbps video + 128 kbps audio and checked against 49 MB; exceptionally long renders may still need a lower bitrate.
- Story history is stored separately per style to reduce cross-style repetition.
- The current scene library remains the eight existing locations; V2 adds style-aware character rigs, reusable story props and additional camera moves. More environments and richer motion can be added incrementally.
