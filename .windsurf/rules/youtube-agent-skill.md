# YouTube Agent Skill (Windsurf Rule)

When the user shares a YouTube video, Shorts, or channel link:
1. Run `python3 scripts/youtube_tool.py --url "<URL>" --json` (or `--channel "@<HANDLE>" --videos 10 --json`).
2. Run `python3 scripts/video_vision.py --url "<URL>" --frames 12 --out ./youtube_analysis --json`.
3. Inspect `storyboard.jpg` and `analysis.json`, then summarize the full video, transcript, stats, chapters, and channel.
