#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
==============================================================================
YouTube Video Vision & Transcript Pipeline (video_vision.py)
------------------------------------------------------------------------------
Complements `youtube_tool.py` so ANY AI agent can inspect the FULL YouTube
video visually and by speech:

  1) Fetches metadata & transcript (via youtube-transcript-api first)
  2) Downloads video (via yt-dlp) or reads a local MP4/MKV/WEBM file
  3) Inspects technical metadata via ffprobe (duration, resolution, fps, codec)
  4) Extracts evenly spaced keyframes across the full timeline via ffmpeg
  5) Combines keyframes into a timestamped `storyboard.jpg` contact sheet
  6) Falls back to Whisper (`faster-whisper` / `openai-whisper`) if no subtitles
  7) Writes a clean `analysis.json` manifest

Usage:
    python3 scripts/video_vision.py --url "https://youtu.be/..." --frames 12 --json
    python3 scripts/video_vision.py --file ./video.mp4 --frames 12 --json
==============================================================================
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

try:
    from youtube_tool import YouTubeClient, extract_video_id
except ImportError:
    YouTubeClient = None  # type: ignore
    extract_video_id = lambda x: None  # type: ignore


def run_cmd(cmd: List[str], timeout: int = 120) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)


def check_dependencies() -> Dict[str, Any]:
    deps = {
        "yt_dlp": shutil.which("yt-dlp") is not None,
        "ffmpeg": shutil.which("ffmpeg") is not None,
        "ffprobe": shutil.which("ffprobe") is not None,
        "pillow": False,
        "youtube_transcript_api": False,
        "faster_whisper": False,
        "openai_whisper": False,
    }
    for mod, key in [
        ("PIL", "pillow"),
        ("youtube_transcript_api", "youtube_transcript_api"),
        ("faster_whisper", "faster_whisper"),
    ]:
        try:
            __import__(mod)
            deps[key] = True
        except ImportError:
            pass
    if not deps["faster_whisper"]:
        try:
            __import__("whisper")
            deps["openai_whisper"] = True
        except ImportError:
            pass
    return deps


def probe_video(video_path: Path) -> Dict[str, Any]:
    if not shutil.which("ffprobe"):
        return {}
    res = run_cmd(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(video_path)],
        timeout=30,
    )
    if res.returncode != 0 or not res.stdout.strip():
        return {}
    try:
        raw = json.loads(res.stdout)
    except ValueError:
        return {}
    fmt = raw.get("format") or {}
    streams = raw.get("streams") or []
    vs = next((s for s in streams if s.get("codec_type") == "video"), {})
    aus = next((s for s in streams if s.get("codec_type") == "audio"), {})
    fps = 0.0
    rate = vs.get("avg_frame_rate") or ""
    if "/" in rate:
        n, d = rate.split("/", 1)
        try:
            fps = round(float(n) / float(d), 2) if float(d) else 0.0
        except ValueError:
            fps = 0.0
    try:
        duration = round(float(fmt.get("duration") or vs.get("duration") or 0.0), 2)
    except ValueError:
        duration = 0.0
    return {
        "duration_seconds": duration,
        "width": vs.get("width"),
        "height": vs.get("height"),
        "fps": fps,
        "video_codec": vs.get("codec_name"),
        "has_audio": bool(aus),
        "audio_codec": aus.get("codec_name"),
    }


def extract_frames(video_path: Path, frames_dir: Path, num_frames: int, duration: float) -> List[Dict[str, Any]]:
    if not shutil.which("ffmpeg"):
        return []
    frames_dir.mkdir(parents=True, exist_ok=True)
    num_frames = max(1, min(num_frames, 36))
    extracted: List[Dict[str, Any]] = []

    if duration > 0.5:
        step = duration / (num_frames + 1)
        for idx in range(1, num_frames + 1):
            ts = round(step * idx, 2)
            out_file = frames_dir / f"frame_{idx:02d}_{int(ts):04d}s.jpg"
            res = run_cmd(
                ["ffmpeg", "-y", "-ss", str(ts), "-i", str(video_path), "-frames:v", "1", "-q:v", "3", str(out_file)],
                timeout=30,
            )
            if res.returncode == 0 and out_file.exists():
                extracted.append({"index": idx, "timestamp_sec": ts, "path": str(out_file)})
    else:
        run_cmd(
            ["ffmpeg", "-y", "-i", str(video_path), "-vf", "fps=1,scale=720:-2", "-frames:v", str(num_frames), "-q:v", "3", str(frames_dir / "frame_%02d.jpg")],
            timeout=60,
        )
        for idx, p in enumerate(sorted(frames_dir.glob("frame_*.jpg")), start=1):
            extracted.append({"index": idx, "timestamp_sec": None, "path": str(p)})
    return extracted


def build_storyboard(frames: List[Dict[str, Any]], out_path: Path) -> Optional[str]:
    if not frames:
        return None
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return None
    imgs, labels = [], []
    for f in frames:
        p = Path(f["path"])
        if p.exists():
            imgs.append(Image.open(p).convert("RGB"))
            ts = f.get("timestamp_sec")
            labels.append(f"{int(ts // 60):02d}:{int(ts % 60):02d}" if ts is not None else f"#{f['index']}")
    if not imgs:
        return None

    cols = min(4, max(2, math.ceil(math.sqrt(len(imgs)))))
    rows = math.ceil(len(imgs) / cols)
    thumb_w = 360
    ratio = imgs[0].height / max(1, imgs[0].width)
    thumb_h = max(180, min(540, int(thumb_w * ratio)))
    pad = 8
    canvas = Image.new("RGB", (cols * thumb_w + (cols + 1) * pad, rows * thumb_h + (rows + 1) * pad), (12, 12, 16))
    draw = ImageDraw.Draw(canvas)

    for idx, (im, label) in enumerate(zip(imgs, labels)):
        r, c = divmod(idx, cols)
        x = pad + c * (thumb_w + pad)
        y = pad + r * (thumb_h + pad)
        canvas.paste(im.resize((thumb_w, thumb_h), Image.Resampling.LANCZOS), (x, y))
        draw.rectangle([x + 6, y + 6, x + 66, y + 28], fill=(0, 0, 0))
        draw.text((x + 12, y + 10), label, fill=(255, 0, 51))
    canvas.save(out_path, quality=88)
    return str(out_path)


def transcribe_with_whisper(video_path: Path, out_dir: Path, model_size: str) -> Dict[str, Any]:
    if not shutil.which("ffmpeg"):
        return {"status": "missing_ffmpeg", "text": "", "segments": []}
    wav_path = out_dir / "audio.wav"
    res = run_cmd(["ffmpeg", "-y", "-i", str(video_path), "-vn", "-ac", "1", "-ar", "16000", str(wav_path)], timeout=90)
    if res.returncode != 0 or not wav_path.exists():
        return {"status": "no_audio", "text": "", "segments": []}
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel(model_size, device="cpu", compute_type="int8")
        segs_iter, info = model.transcribe(str(wav_path), beam_size=1)
        segs, texts = [], []
        for s in segs_iter:
            t = s.text.strip()
            if t:
                segs.append({"start": round(s.start, 2), "end": round(s.end, 2), "text": t})
                texts.append(t)
        return {"status": "ok", "engine": "faster-whisper", "language": getattr(info, "language", ""), "text": " ".join(texts), "segments": segs}
    except ImportError:
        pass
    except Exception as exc:
        return {"status": "error", "error": str(exc), "text": "", "segments": []}

    try:
        import whisper
        model = whisper.load_model(model_size)
        out = model.transcribe(str(wav_path))
        segs = [{"start": round(float(s["start"]), 2), "end": round(float(s["end"]), 2), "text": str(s["text"]).strip()} for s in (out.get("segments") or [])]
        return {"status": "ok", "engine": "openai-whisper", "language": out.get("language", ""), "text": str(out.get("text") or "").strip(), "segments": segs}
    except ImportError:
        return {"status": "missing_dependency", "text": "", "segments": [], "install_hint": "pip install youtube-transcript-api faster-whisper"}
    except Exception as exc:
        return {"status": "error", "error": str(exc), "text": "", "segments": []}


def run_pipeline(args: argparse.Namespace) -> Dict[str, Any]:
    deps = check_dependencies()
    out_dir = Path(args.out).expanduser().resolve() if args.out else Path(tempfile.mkdtemp(prefix="yt_vision_"))
    out_dir.mkdir(parents=True, exist_ok=True)
    result: Dict[str, Any] = {
        "ok": False,
        "output_dir": str(out_dir),
        "dependencies": deps,
        "video_metadata": None,
        "media_info": {},
        "frames": [],
        "storyboard_path": None,
        "transcript": {"status": "skipped", "text": "", "segments": []},
        "notes": [],
    }

    video_path: Optional[Path] = None
    if args.file:
        p = Path(args.file).expanduser().resolve()
        if not p.exists():
            result["error"] = f"File not found: {p}"
            return result
        video_path = p
    elif args.url:
        if YouTubeClient is None:
            result["error"] = "Could not import youtube_tool.py"
            return result
        client = YouTubeClient()
        info, status = client.get_video_info(args.url, fetch_transcript=not args.no_transcript)
        if info:
            result["video_metadata"] = info.to_dict()
            if info.transcript and info.transcript.get("status") == "ok":
                result["transcript"] = info.transcript
        else:
            result["notes"].append(status)

        if not deps["yt_dlp"]:
            result["notes"].append("Install yt-dlp (pip install yt-dlp) to download the video and extract frames.")
            result["ok"] = bool(info)
            return result

        dl_ok, dl_msg = client.download_media(args.url, out_dir, audio_only=False, quiet=args.json)
        if not dl_ok:
            result["error"] = f"Video download failed: {dl_msg}"
            return result
        video_path = Path(dl_msg)
        result["video_path"] = str(video_path)
    else:
        result["error"] = "Provide either --url or --file."
        return result

    media_info = probe_video(video_path)
    result["media_info"] = media_info
    duration = float(media_info.get("duration_seconds") or 0.0)

    if deps["ffmpeg"]:
        frames = extract_frames(video_path, out_dir / "frames", args.frames, duration)
        result["frames"] = frames
        result["storyboard_path"] = build_storyboard(frames, out_dir / "storyboard.jpg")
        if not args.no_transcript and result["transcript"].get("status") != "ok":
            result["transcript"] = transcribe_with_whisper(video_path, out_dir, args.whisper_model)
    else:
        result["notes"].append("Install ffmpeg to extract keyframes and audio transcript.")

    manifest = out_dir / "analysis.json"
    result["manifest_path"] = str(manifest)
    result["ok"] = True
    manifest.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


def main() -> None:
    p = argparse.ArgumentParser(description="Full YouTube video vision & transcript extractor for AI agents.")
    p.add_argument("--url", help="YouTube video or Shorts URL.")
    p.add_argument("--file", help="Local video file path.")
    p.add_argument("--frames", type=int, default=12, help="Number of evenly spaced keyframes (default: 12).")
    p.add_argument("--out", help="Output directory.")
    p.add_argument("--no-transcript", action="store_true", help="Skip subtitles/transcript.")
    p.add_argument("--whisper-model", default="base", help="Whisper model size (default: base).")
    p.add_argument("--json", action="store_true", help="Print JSON manifest to stdout.")
    args = p.parse_args()
    res = run_pipeline(args)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        if res.get("ok"):
            print(f"[+] Done! Saved to: {res['output_dir']} | Frames: {len(res.get('frames', []))}")
            if res.get("storyboard_path"):
                print(f"    Storyboard: {res['storyboard_path']}")
        else:
            print(f"[!] Error: {res.get('error', 'Unknown error')}", file=sys.stderr)
    sys.exit(0 if res.get("ok") else 1)


if __name__ == "__main__":
    main()
