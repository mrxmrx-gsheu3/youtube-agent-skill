#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
==============================================================================
YouTube All-in-One Analyzer & Downloader (Agent CLI + Termux Edition)
------------------------------------------------------------------------------
Analyzes YouTube videos, Shorts, and channels (@handle or URL), fetches full
metadata, chapters, stats, transcripts, recent channel videos, and downloads
video/audio cleanly as JSON or via an interactive Termux menu.

Requirements:
    pip install requests yt-dlp
    (Optional fast transcripts): pip install youtube-transcript-api

Usage:
    python3 scripts/youtube_tool.py --url "https://youtu.be/..." --json
    python3 scripts/youtube_tool.py --channel "@Google" --videos 5 --json
    python3 scripts/youtube_tool.py --url "https://..." --download-video --out ./out --json
    python3 scripts/youtube_tool.py   # interactive Termux menu
==============================================================================
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

try:
    import requests
except ImportError:
    print("[!] The 'requests' library is not installed. Run: pip install requests", file=sys.stderr)
    sys.exit(1)


DEFAULT_TIMEOUT = 25


# ==============================================================================
# Data Models
# ==============================================================================

@dataclass
class ChannelInfo:
    channel_id: str = ""
    name: str = ""
    handle: str = ""
    url: str = ""
    subscriber_count: Optional[int] = None
    description: str = ""
    verified: bool = False
    source: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class VideoInfo:
    video_id: str = ""
    url: str = ""
    title: str = ""
    description: str = ""
    duration_seconds: int = 0
    upload_date: str = ""
    view_count: int = 0
    like_count: int = 0
    comment_count: int = 0
    thumbnail_url: str = ""
    tags: List[str] = field(default_factory=list)
    categories: List[str] = field(default_factory=list)
    chapters: List[Dict[str, Any]] = field(default_factory=list)
    is_short: bool = False
    is_live: bool = False
    channel: Optional[ChannelInfo] = None
    transcript: Dict[str, Any] = field(default_factory=dict)
    source: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ==============================================================================
# Helpers
# ==============================================================================

def safe_int(value: Any, default: int = 0) -> int:
    try:
        if value is None or value == "":
            return default
        return int(float(value))
    except (ValueError, TypeError):
        return default


def format_number(n: Any) -> str:
    num = safe_int(n, 0)
    if num >= 1_000_000_000:
        return f"{num / 1_000_000_000:.2f}B ({num:,})"
    if num >= 1_000_000:
        return f"{num / 1_000_000:.2f}M ({num:,})"
    if num >= 1_000:
        return f"{num / 1_000:.1f}K ({num:,})"
    return f"{num:,}"


def format_duration(seconds: int) -> str:
    seconds = max(0, safe_int(seconds, 0))
    mins, secs = divmod(seconds, 60)
    hours, mins = divmod(mins, 60)
    if hours > 0:
        return f"{hours:02d}:{mins:02d}:{secs:02d}"
    return f"{mins:02d}:{secs:02d}"


def sanitize_filename(name: str, max_len: int = 80) -> str:
    cleaned = re.sub(r'[\\/*?:"<>|\r\n\t]+', "_", name).strip(" ._")
    cleaned = re.sub(r"_+", "_", cleaned)
    return (cleaned or "youtube_media")[:max_len]


def extract_video_id(url: str) -> Optional[str]:
    text = url.strip()
    if re.match(r"^[A-Za-z0-9_-]{11}$", text):
        return text
    parsed = urlparse(text)
    host = parsed.netloc.lower()
    path = parsed.path

    if "youtu.be" in host:
        vid = path.strip("/").split("/")[0]
        return vid if re.match(r"^[A-Za-z0-9_-]{11}$", vid) else None

    if "youtube.com" in host or "youtube-nocookie.com" in host:
        qs = parse_qs(parsed.query)
        if "v" in qs and qs["v"]:
            return qs["v"][0]
        for prefix in ("/shorts/", "/embed/", "/live/", "/v/"):
            if prefix in path:
                part = path.split(prefix, 1)[1].split("/")[0].split("?")[0]
                if part:
                    return part
    return None


def detect_input_type(raw: str) -> Tuple[str, str]:
    text = raw.strip()
    if not text:
        return ("unknown", "")

    url_match = re.search(r"https?://[^\s\"'<>]+", text)
    if url_match:
        url = url_match.group(0).rstrip(".,;)!؟،]")
        parsed = urlparse(url)
        host = parsed.netloc.lower()
        path = parsed.path
        if "youtube.com" in host or "youtu.be" in host:
            if extract_video_id(url):
                return ("video_url", url)
            if any(seg in path for seg in ("/@", "/channel/", "/c/", "/user/")):
                return ("channel_url", url)
            return ("video_url", url)

    if re.match(r"^[A-Za-z0-9_-]{11}$", text):
        return ("video_url", f"https://www.youtube.com/watch?v={text}")

    candidate = text.lstrip("@").strip().strip("/")
    if re.match(r"^[A-Za-z0-9._-]{2,64}$", candidate):
        return ("handle", f"https://www.youtube.com/@{candidate}")

    return ("unknown", text)


def get_default_output_dir() -> Path:
    termux_dl = Path("/sdcard/Download/YouTubeTool")
    if Path("/sdcard/Download").exists() and os.access("/sdcard/Download", os.W_OK):
        termux_dl.mkdir(parents=True, exist_ok=True)
        return termux_dl
    local_dir = Path.cwd() / "youtube_downloads"
    local_dir.mkdir(parents=True, exist_ok=True)
    return local_dir


# ==============================================================================
# Core Client
# ==============================================================================

class YouTubeClient:
    def __init__(self, timeout: int = DEFAULT_TIMEOUT) -> None:
        self.timeout = timeout
        self.session = requests.Session()
        self.has_ytdlp = shutil.which("yt-dlp") is not None

    def _run_ytdlp_json(self, args: List[str], timeout: int = 60) -> Optional[Dict[str, Any]]:
        if not self.has_ytdlp:
            return None
        cmd = ["yt-dlp", "--dump-single-json", "--no-warnings", *args]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)
            if res.returncode != 0 or not res.stdout.strip():
                return None
            return json.loads(res.stdout)
        except (subprocess.SubprocessError, ValueError, OSError):
            return None

    def get_transcript(self, video_id: str, languages: Optional[List[str]] = None) -> Dict[str, Any]:
        """Fetch timestamped subtitles/transcript via youtube-transcript-api if installed."""
        if not video_id:
            return {"status": "no_video_id", "text": "", "segments": []}
        langs = languages or ["ar", "en", "en-US", "en-GB"]
        try:
            from youtube_transcript_api import YouTubeTranscriptApi
            api = YouTubeTranscriptApi()
            if hasattr(api, "fetch"):
                fetched = api.fetch(video_id, languages=langs)
                raw_items = [
                    {
                        "start": round(float(getattr(item, "start", 0.0)), 2),
                        "duration": round(float(getattr(item, "duration", 0.0)), 2),
                        "text": str(getattr(item, "text", "")).strip(),
                    }
                    for item in fetched
                ]
            else:
                raw = YouTubeTranscriptApi.get_transcript(video_id, languages=langs)
                raw_items = [
                    {
                        "start": round(float(item.get("start", 0.0)), 2),
                        "duration": round(float(item.get("duration", 0.0)), 2),
                        "text": str(item.get("text", "")).strip(),
                    }
                    for item in raw
                ]
            full_text = " ".join(s["text"] for s in raw_items if s["text"])
            return {
                "status": "ok",
                "engine": "youtube-transcript-api",
                "text": full_text,
                "segments": raw_items,
            }
        except ImportError:
            return {
                "status": "missing_dependency",
                "text": "",
                "segments": [],
                "install_hint": "pip install youtube-transcript-api",
            }
        except Exception as exc:
            return {"status": "unavailable", "error": str(exc), "text": "", "segments": []}

    def _get_oembed(self, url: str) -> Optional[Dict[str, Any]]:
        try:
            resp = self.session.get(
                "https://www.youtube.com/oembed",
                params={"url": url, "format": "json"},
                timeout=self.timeout,
            )
            if resp.status_code != 200:
                return None
            return resp.json()
        except (requests.RequestException, ValueError):
            return None

    def get_video_info(self, url: str, fetch_transcript: bool = True) -> Tuple[Optional[VideoInfo], str]:
        vid_id = extract_video_id(url) or ""
        canonical = f"https://www.youtube.com/watch?v={vid_id}" if vid_id else url.strip()
        is_short = "/shorts/" in url.lower()

        raw = self._run_ytdlp_json(["--skip-download", canonical])
        if raw:
            ch_id = str(raw.get("channel_id") or "")
            ch_url = str(raw.get("channel_url") or raw.get("uploader_url") or "")
            channel = ChannelInfo(
                channel_id=ch_id,
                name=str(raw.get("channel") or raw.get("uploader") or ""),
                handle=str(raw.get("uploader_id") or ""),
                url=ch_url,
                subscriber_count=safe_int(raw.get("channel_follower_count"), 0) or None,
                verified=bool(raw.get("channel_is_verified", False)),
                source="yt-dlp",
            )
            chapters_raw = raw.get("chapters") or []
            chapters = [
                {
                    "title": str(c.get("title") or ""),
                    "start_time": round(float(c.get("start_time") or 0.0), 2),
                    "end_time": round(float(c.get("end_time") or 0.0), 2),
                }
                for c in chapters_raw
            ]
            ud = str(raw.get("upload_date") or "")
            if len(ud) == 8 and ud.isdigit():
                ud = f"{ud[:4]}-{ud[4:6]}-{ud[6:8]}"
            info = VideoInfo(
                video_id=str(raw.get("id") or vid_id),
                url=str(raw.get("webpage_url") or canonical),
                title=str(raw.get("title") or ""),
                description=str(raw.get("description") or ""),
                duration_seconds=safe_int(raw.get("duration")),
                upload_date=ud,
                view_count=safe_int(raw.get("view_count")),
                like_count=safe_int(raw.get("like_count")),
                comment_count=safe_int(raw.get("comment_count")),
                thumbnail_url=str(raw.get("thumbnail") or ""),
                tags=[str(t) for t in (raw.get("tags") or [])[:25]],
                categories=[str(c) for c in (raw.get("categories") or [])],
                chapters=chapters,
                is_short=is_short or (raw.get("height", 0) > raw.get("width", 0) and safe_int(raw.get("duration")) <= 61),
                is_live=bool(raw.get("is_live", False)),
                channel=channel,
                source="yt-dlp",
            )
            if fetch_transcript and info.video_id:
                info.transcript = self.get_transcript(info.video_id)
            return info, "OK"

        # Fallback: YouTube oEmbed (works with only `requests`)
        oe = self._get_oembed(canonical)
        if oe:
            info = VideoInfo(
                video_id=vid_id,
                url=canonical,
                title=str(oe.get("title") or ""),
                thumbnail_url=str(oe.get("thumbnail_url") or ""),
                is_short=is_short,
                channel=ChannelInfo(
                    name=str(oe.get("author_name") or ""),
                    url=str(oe.get("author_url") or ""),
                    source="youtube_oembed",
                ),
                source="youtube_oembed",
            )
            if fetch_transcript and vid_id:
                info.transcript = self.get_transcript(vid_id)
            return info, "OK (limited metadata — install yt-dlp for full stats/chapters/description)"

        return None, "Could not fetch YouTube video info. Install yt-dlp (pip install yt-dlp) or verify the URL is public."

    def get_channel_info(self, handle_or_url: str, max_videos: int = 5) -> Tuple[Optional[ChannelInfo], List[Dict[str, Any]], str]:
        if not self.has_ytdlp:
            return None, [], "yt-dlp is required to inspect channels. Run: pip install yt-dlp"
        kind, value = detect_input_type(handle_or_url)
        target_url = value if kind in ("channel_url", "handle") else handle_or_url
        if not target_url.rstrip("/").endswith(("/videos", "/shorts", "/streams")):
            target_url = target_url.rstrip("/") + "/videos"

        count = max(1, min(max_videos, 30))
        raw = self._run_ytdlp_json(["--flat-playlist", "--playlist-end", str(count), target_url], timeout=60)
        if not raw:
            return None, [], f"Could not fetch channel data for: {handle_or_url}"

        channel = ChannelInfo(
            channel_id=str(raw.get("channel_id") or raw.get("id") or ""),
            name=str(raw.get("channel") or raw.get("uploader") or raw.get("title") or ""),
            handle=str(raw.get("uploader_id") or ""),
            url=str(raw.get("channel_url") or raw.get("uploader_url") or value),
            subscriber_count=safe_int(raw.get("channel_follower_count"), 0) or None,
            description=str(raw.get("description") or ""),
            source="yt-dlp",
        )
        videos = []
        for entry in (raw.get("entries") or [])[:count]:
            if not entry:
                continue
            eid = str(entry.get("id") or "")
            videos.append({
                "video_id": eid,
                "title": str(entry.get("title") or ""),
                "url": str(entry.get("url") or (f"https://www.youtube.com/watch?v={eid}" if eid else "")),
                "duration_seconds": safe_int(entry.get("duration")),
                "view_count": safe_int(entry.get("view_count")),
            })
        return channel, videos, "OK"

    def download_media(self, url: str, out_dir: Path, audio_only: bool = False, quiet: bool = False) -> Tuple[bool, str]:
        if not self.has_ytdlp:
            return False, "yt-dlp is not installed. Run: pip install yt-dlp"
        out_dir.mkdir(parents=True, exist_ok=True)
        vid_id = extract_video_id(url) or "%(id)s"
        if audio_only:
            out_tpl = str(out_dir / f"yt_{vid_id}.%(ext)s")
            cmd = ["yt-dlp", "-x", "--audio-format", "mp3", "-o", out_tpl, url]
        else:
            out_tpl = str(out_dir / f"yt_{vid_id}.%(ext)s")
            cmd = ["yt-dlp", "-f", "mp4[height<=720]/best[height<=720]/best", "-o", out_tpl, url]
        try:
            res = subprocess.run(
                cmd,
                check=False,
                stdout=subprocess.DEVNULL if quiet else None,
                stderr=subprocess.DEVNULL if quiet else None,
            )
            if res.returncode == 0:
                matches = sorted(out_dir.glob(f"yt_{vid_id}.*"))
                return True, str(matches[0]) if matches else str(out_dir)
            return False, f"yt-dlp exited with code {res.returncode}"
        except OSError as exc:
            return False, str(exc)


# ==============================================================================
# Display & Interactive Termux UI
# ==============================================================================

def print_video(v: VideoInfo) -> None:
    print("\n┌─── معلومات فيديو يوتيوب " + "─" * 30)
    print(f"│ العنوان       : {v.title or 'غير متوفر'}")
    print(f"│ المعرّف (ID)  : {v.video_id}")
    print(f"│ المدة         : {format_duration(v.duration_seconds)}")
    print(f"│ النوع         : {'Shorts' if v.is_short else ('بث مباشر' if v.is_live else 'فيديو عادي')}")
    if v.upload_date:
        print(f"│ تاريخ النشر   : {v.upload_date}")
    if v.view_count:
        print(f"│ المشاهدات     : {format_number(v.view_count)}")
    if v.like_count:
        print(f"│ الإعجابات     : {format_number(v.like_count)}")
    if v.comment_count:
        print(f"│ التعليقات     : {format_number(v.comment_count)}")
    if v.channel:
        print(f"│ القناة        : {v.channel.name} {v.channel.handle}".strip())
        if v.channel.subscriber_count:
            print(f"│ المشتركون     : {format_number(v.channel.subscriber_count)}")
        if v.channel.url:
            print(f"│ رابط القناة   : {v.channel.url}")
    if v.chapters:
        print(f"│ الفصول        : {len(v.chapters)} فصل")
    tr = v.transcript or {}
    if tr.get("text"):
        print(f"│ الترجمة/النص  : متوفر ({len(tr.get('segments', []))} مقطع)")
    print(f"│ المصدر        : {v.source}")
    print("└" + "─" * 54)


def run_interactive() -> None:
    client = YouTubeClient()
    out_dir = get_default_output_dir()
    print("=" * 60)
    print("   YouTube Analyzer & Downloader - Agent & Termux Edition")
    print("=" * 60)
    print(f" مجلد الحفظ: {out_dir}")
    while True:
        print("\nالقائمة الرئيسية:")
        print("  [1] تحليل فيديو أو Shorts من رابط")
        print("  [2] تحليل قناة (@handle أو رابط)")
        print("  [3] تحميل فيديو (MP4)")
        print("  [4] تحميل الصوت فقط (MP3)")
        print("  [0] خروج")
        choice = input("\nاختر رقماً (أو الصق رابط يوتيوب مباشرة): ").strip()
        if choice == "0":
            break
        elif choice == "2":
            raw = input("أدخل @handle أو رابط القناة: ").strip()
            ch, vids, status = client.get_channel_info(raw, max_videos=10)
            if not ch:
                print(f"[!] {status}")
            else:
                print(f"\nالقناة: {ch.name} ({ch.handle}) | المشتركون: {format_number(ch.subscriber_count or 0)}")
                for i, vid in enumerate(vids, 1):
                    print(f"  [{i:02d}] {vid['title'][:50]} | {format_duration(vid['duration_seconds'])}")
        elif choice in ("3", "4"):
            raw = input("أدخل رابط الفيديو: ").strip()
            ok, msg = client.download_media(raw, out_dir, audio_only=(choice == "4"))
            print(f"[{'+' if ok else '!'}] {msg}")
        else:
            raw = input("الصق رابط الفيديو: ").strip() if choice == "1" else choice
            kind, value = detect_input_type(raw)
            if kind == "video_url":
                v, status = client.get_video_info(value)
                if v:
                    print_video(v)
                else:
                    print(f"[!] {status}")
            elif kind in ("channel_url", "handle"):
                ch, vids, status = client.get_channel_info(value, max_videos=10)
                if ch:
                    print(f"\nالقناة: {ch.name} ({len(vids)} فيديو)")
                else:
                    print(f"[!] {status}")
            else:
                print("[!] مدخل غير معروف.")


def run_cli(args: argparse.Namespace) -> int:
    client = YouTubeClient()
    out_dir = Path(args.out).expanduser().resolve() if args.out else get_default_output_dir()
    result: Dict[str, Any] = {"ok": False, "output_dir": str(out_dir)}

    if args.channel:
        ch, vids, status = client.get_channel_info(args.channel, max_videos=max(1, args.videos or 5))
        if not ch:
            result["error"] = status
            print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else f"[!] {status}")
            return 1
        result.update({"ok": True, "type": "channel", "channel": ch.to_dict(), "recent_videos": vids})
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(f"Channel: {ch.name} | Videos: {len(vids)}")
        return 0

    kind, value = detect_input_type(args.url or "")
    if kind in ("channel_url", "handle"):
        ch, vids, status = client.get_channel_info(value, max_videos=max(1, args.videos or 5))
        if not ch:
            result["error"] = status
            print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else f"[!] {status}")
            return 1
        result.update({"ok": True, "type": "channel", "channel": ch.to_dict(), "recent_videos": vids})
        print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else f"Channel: {ch.name}")
        return 0

    if kind == "video_url":
        info, status = client.get_video_info(value, fetch_transcript=not args.no_transcript)
        if not info:
            result["error"] = status
            print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else f"[!] {status}")
            return 1
        downloads: Dict[str, Any] = {}
        if args.download_video:
            ok, msg = client.download_media(info.url, out_dir, audio_only=False, quiet=args.json)
            downloads["video_path"] = msg if ok else None
            downloads["video_error"] = None if ok else msg
        if args.download_audio:
            ok, msg = client.download_media(info.url, out_dir, audio_only=True, quiet=args.json)
            downloads["audio_path"] = msg if ok else None
            downloads["audio_error"] = None if ok else msg

        result.update({"ok": True, "type": "video", "video": info.to_dict(), "status_note": status})
        if downloads:
            result["downloads"] = downloads
        if args.save_json:
            out_dir.mkdir(parents=True, exist_ok=True)
            jpath = out_dir / f"yt_{sanitize_filename(info.video_id)}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            jpath.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
            result["json_path"] = str(jpath)

        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print_video(info)
        return 0

    result["error"] = f"Unrecognized YouTube input: {args.url}"
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else f"[!] {result['error']}")
    return 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="YouTube Analyzer & Downloader (CLI + Termux UI).")
    p.add_argument("--url", help="YouTube video, Shorts, or channel URL.")
    p.add_argument("--channel", help="YouTube @handle or channel URL.")
    p.add_argument("--videos", type=int, default=5, help="Number of recent videos to fetch for a channel.")
    p.add_argument("--no-transcript", action="store_true", help="Skip fetching subtitles/transcript.")
    p.add_argument("--download-video", action="store_true", help="Download video (MP4).")
    p.add_argument("--download-audio", action="store_true", help="Download audio only (MP3).")
    p.add_argument("--out", help="Output directory for downloads and JSON.")
    p.add_argument("--json", action="store_true", help="Emit clean JSON output.")
    p.add_argument("--save-json", action="store_true", help="Save JSON report to disk.")
    return p


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    if args.url or args.channel:
        sys.exit(run_cli(args))
    try:
        run_interactive()
    except KeyboardInterrupt:
        print("\n[!] تم الإيقاف.")


if __name__ == "__main__":
    main()
