# GitHub Copilot Instructions — YouTube Agent Skill

When the user asks to analyze or download a YouTube link or `@handle`:
1. Run `python3 scripts/youtube_tool.py --url "<URL>" --json` (or `--channel "@<HANDLE>" --videos 10 --json`).
2. For video links, run `python3 scripts/video_vision.py --url "<URL>" --frames 12 --out ./youtube_analysis --json`.
3. Inspect `storyboard.jpg` and `analysis.json` without inventing missing stats or transcript lines.
