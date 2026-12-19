<div align="center">

<img src="./assets/banner.jpg" alt="youtube-agent-skill banner" width="100%" />

# youtube-agent-skill

**Universal AI agent skill to analyze YouTube videos, Shorts, channels, transcripts, chapters, stats & keyframes — across every AI assistant.**

[English](./README.md) · [العربية](./README.ar.md)

[![GitHub Stars](https://img.shields.io/github/stars/mrxmrx-gsheu3/youtube-agent-skill?style=for-the-badge&color=FF0033&labelColor=09090B)](https://github.com/mrxmrx-gsheu3/youtube-agent-skill/stargazers)
[![GitHub Forks](https://img.shields.io/github/forks/mrxmrx-gsheu3/youtube-agent-skill?style=for-the-badge&color=white&labelColor=09090B)](https://github.com/mrxmrx-gsheu3/youtube-agent-skill/network/members)
[![License: MIT](https://img.shields.io/badge/License-MIT-white?style=for-the-badge&labelColor=09090B)](./LICENSE)
[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-3776AB?style=for-the-badge&logo=python&logoColor=white&labelColor=09090B)](https://www.python.org/)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-FF0033?style=for-the-badge&labelColor=09090B)](https://github.com/mrxmrx-gsheu3/youtube-agent-skill/pulls)

<br/>

![Claude Code](https://img.shields.io/badge/Claude_Code-D97757?style=flat-square&logo=anthropic&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini_CLI-4285F4?style=flat-square&logo=googlegemini&logoColor=white)
![Cursor](https://img.shields.io/badge/Cursor-000000?style=flat-square&logo=cursor&logoColor=white)
![Codex](https://img.shields.io/badge/OpenAI_Codex-10A37F?style=flat-square&logo=openai&logoColor=white)
![Windsurf](https://img.shields.io/badge/Windsurf-09B6A2?style=flat-square)
![GitHub Copilot](https://img.shields.io/badge/GitHub_Copilot-181717?style=flat-square&logo=githubcopilot&logoColor=white)
![Termux](https://img.shields.io/badge/Termux_Android-000000?style=flat-square&logo=android&logoColor=3DDC84)

</div>

---

## Why `youtube-agent-skill`?

- **Complete Metadata & Channel Stats (`youtube_tool.py`)** — Extracts title, description, chapters, tags, upload date, views, likes, comments, transcript/subtitles, and recent channel videos via `yt-dlp` (with YouTube oEmbed fallback).
- **Full Video Vision (`video_vision.py`)** — Extracts evenly spaced keyframes across the timeline, generates a single timestamped `storyboard.jpg` contact sheet, and falls back to local Whisper transcription when subtitles are unavailable.
- **Dual Mode** — Runs non-interactively (`--url ... --json`) for AI agents **plus** an easy `termux_run.sh` launcher and `CHAT_PROMPT.txt` for copy-pasting into any AI chat.

## How It Works

<p align="center">
  <img src="./assets/architecture.jpg" alt="youtube-agent-skill architecture" width="100%" />
</p>

## Live Preview

<p align="center">
  <img src="./assets/preview.jpg" alt="youtube-agent-skill preview" width="100%" />
</p>

---

## Quick Install (Click Copy on Any Block)

### Universal — Skills CLI (`npx`)
```bash
npx skills add mrxmrx-gsheu3/youtube-agent-skill
```

### All AI Agents at Once (Linux / macOS / WSL)
```bash
git clone https://github.com/mrxmrx-gsheu3/youtube-agent-skill.git && cd youtube-agent-skill && bash install.sh --all
```

### Windows (PowerShell)
```powershell
git clone https://github.com/mrxmrx-gsheu3/youtube-agent-skill.git; cd youtube-agent-skill; powershell -ExecutionPolicy Bypass -File .\install.ps1 -Target all
```

---

## Install Per AI Assistant

### Claude Code
```bash
git clone https://github.com/mrxmrx-gsheu3/youtube-agent-skill.git ~/.claude/skills/youtube-agent-skill && pip install -r ~/.claude/skills/youtube-agent-skill/requirements.txt
```

### Gemini CLI
```bash
git clone https://github.com/mrxmrx-gsheu3/youtube-agent-skill.git ~/.gemini/skills/youtube-agent-skill && pip install -r ~/.gemini/skills/youtube-agent-skill/requirements.txt
```

### OpenAI Codex CLI
```bash
git clone https://github.com/mrxmrx-gsheu3/youtube-agent-skill.git ~/.codex/skills/youtube-agent-skill && pip install -r ~/.codex/skills/youtube-agent-skill/requirements.txt
```

### Cursor
```bash
git clone https://github.com/mrxmrx-gsheu3/youtube-agent-skill.git /tmp/youtube-agent-skill && bash /tmp/youtube-agent-skill/install.sh --cursor
```

### Windsurf
```bash
git clone https://github.com/mrxmrx-gsheu3/youtube-agent-skill.git /tmp/youtube-agent-skill && bash /tmp/youtube-agent-skill/install.sh --windsurf
```

### GitHub Copilot
```bash
git clone https://github.com/mrxmrx-gsheu3/youtube-agent-skill.git /tmp/youtube-agent-skill && bash /tmp/youtube-agent-skill/install.sh --copilot
```

### OpenCode
```bash
git clone https://github.com/mrxmrx-gsheu3/youtube-agent-skill.git ~/.config/opencode/skills/youtube-agent-skill && pip install -r ~/.config/opencode/skills/youtube-agent-skill/requirements.txt
```

### Termux (Android)
```bash
pkg update -y && pkg install -y python git ffmpeg && git clone https://github.com/mrxmrx-gsheu3/youtube-agent-skill.git && cd youtube-agent-skill && bash termux_run.sh
```

---

## Direct CLI Usage

Analyze a video + chapters + transcript as JSON:
```bash
python3 scripts/youtube_tool.py --url "https://youtu.be/XXXXXXXXXXX" --json
```

Inspect a channel and its latest 10 videos:
```bash
python3 scripts/youtube_tool.py --channel "@Google" --videos 10 --json
```

Extract 12 keyframes + `storyboard.jpg` + transcript:
```bash
python3 scripts/video_vision.py --url "https://youtu.be/XXXXXXXXXXX" --frames 12 --out ./youtube_analysis --json
```

---

## Cloud Chat Apps (Gemini App / ChatGPT Web)
Cloud chat apps block `git clone` and `pip install` inside their sandbox. Download this repository as a ZIP (or copy `CHAT_PROMPT.txt` / upload `SKILL.md`). When local execution isn't available, the skill automatically switches to **Mode 2 (Web Search Fallback)**.

<div align="center">
  <sub>Made with ❤️ by <a href="https://github.com/mrxmrx-gsheu3">mrxmrx-gsheu3</a> · Licensed under MIT · Star ⭐ if helpful!</sub>
</div>
