# AGENTS.md — YouTube Agent Skill Instructions

Whenever the user shares a YouTube URL (`youtube.com`, `youtu.be`, `shorts`) or `@handle`:

## Mode 1 — Local Shell & Network Available
1. Run `python3 scripts/youtube_tool.py --url "<URL>" --json` (or `--channel "@<HANDLE>" --videos 10 --json`).
2. Run `python3 scripts/video_vision.py --url "<URL>" --frames 12 --out ./youtube_analysis --json`.
3. Inspect `./youtube_analysis/storyboard.jpg` and `analysis.json` (`transcript.text`), then deliver a complete summary of the video, spoken content, stats, chapters, and channel profile.

## Mode 2 — Cloud / No-Terminal Fallback
If shell execution or `yt-dlp` is unavailable, use built-in web search/browsing to gather verified public details about the URL, video ID, and creator, clearly noting what requires local execution.
