---
name: youtube-agent-skill
description: Analyze any YouTube video, Shorts, or channel (@handle) end-to-end. Runs youtube_tool.py to fetch metadata, chapters, stats, description, transcript, and channel info, then runs video_vision.py to extract keyframes + a timestamped storyboard.jpg contact sheet + Whisper transcript fallback. Includes an automatic web-search fallback for cloud chat apps without terminal access.
---

# YouTube Agent Skill

Use this skill whenever the user sends a **YouTube video link** (`youtube.com/watch?v=...`, `youtu.be/...`, `youtube.com/shorts/...`), a **channel link**, or a **`@handle`**.

## Mode 1 — Local Agent / Terminal Environment (Full Power)

Run **both scripts** for any YouTube video or Shorts URL:

### Step 1 — Metadata, Channel & Transcript (`youtube_tool.py`)
```bash
python3 scripts/youtube_tool.py --url "<YOUTUBE_URL>" --json
```
For a channel URL or `@handle`:
```bash
python3 scripts/youtube_tool.py --channel "@<HANDLE>" --videos 10 --json
```

### Step 2 — Full Video Visuals & Audio Transcript (`video_vision.py`)
```bash
python3 scripts/video_vision.py --url "<YOUTUBE_URL>" --frames 12 --out ./youtube_analysis --json
```

### Step 3 — Inspect Every Frame & Present a Structured Report
1. Open and visually inspect `./youtube_analysis/storyboard.jpg` (and individual images under `frames/` when needed).
2. Read the full transcript from `analysis.json` (`transcript.text` and `transcript.segments`).
3. Summarize cleanly:
   - **Video Summary**: Hook, chapters/timeline, key visuals, and takeaways.
   - **Transcript / Spoken Content**: Key quotes or full summary in the user's language.
   - **Stats & Metadata**: Title, duration, upload date, views, likes, comments, tags, and chapters.
   - **Channel Info**: Name, handle, subscribers, verified status, link, and recent videos.

## Mode 2 — Cloud / No-Terminal Fallback (Web Search Mode)

If shell execution, `yt-dlp`, or direct downloads are disabled in your environment (e.g., Gemini App or ChatGPT Web):
1. Use built-in web search / browsing tools to search for the YouTube video URL, ID, title, creator `@handle`, description snippets, and public summaries.
2. Clearly separate verified web findings from details that require local execution (`youtube_tool.py` + `video_vision.py`). Never invent stats, quotes, or unseen frames.
