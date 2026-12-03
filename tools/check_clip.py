#!/usr/bin/env python3
"""Check one generated video clip before a human reviews it.

  1. ffprobe: duration, resolution, frame rate.
  2. A contact sheet with one frame per second, each tile labelled with its second
     (shows pace, action and motion at a glance; also useful later for timing music).
  3. Optional: what is said in the clip, transcribed offline with faster-whisper,
     compared with the line you expected (a simple word-match score).

Writes <clip>.sheet.jpg and <clip>.check.json (next to the clip, or into --out-dir) and prints a short report.
Requires ffmpeg/ffprobe on PATH and Pillow; faster-whisper only when transcribing.
"""
import argparse
import difflib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path


def probe(clip: Path) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                          "-show_entries", "stream=width,height,r_frame_rate:format=duration",
                          "-of", "json", str(clip)], capture_output=True, text=True, check=True).stdout
    d = json.loads(out)
    s = d["streams"][0]
    num, den = s["r_frame_rate"].split("/")
    return dict(duration=round(float(d["format"]["duration"]), 2), width=s["width"], height=s["height"],
                fps=round(int(num) / int(den), 2) if int(den) else 0.0)


def load_font(path, size):
    from PIL import ImageFont
    if path:
        return ImageFont.truetype(path, size)
    try:
        return ImageFont.load_default(size=size)   # Pillow >= 10.1
    except TypeError:
        return ImageFont.load_default()


def contact_sheet(clip: Path, dur: float, out: Path, cols: int, tile_w: int, font_path) -> Path:
    from PIL import Image, ImageDraw
    font = load_font(font_path, 22)
    n = int(dur) + (1 if dur % 1 > 0.3 else 0)       # count a last partial second only if it is substantial
    tiles = []
    with tempfile.TemporaryDirectory() as tmp:
        for sec in range(max(n, 1)):
            t = max(0.0, min(sec + 0.5, dur - 0.05))     # middle of each second
            f = Path(tmp) / f"f{sec:03d}.jpg"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(clip), "-frames:v", "1",
                            "-vf", f"scale={tile_w}:-2", str(f)], check=True)
            if f.exists():
                tiles.append((sec, Image.open(f).convert("RGB")))
    if not tiles:
        raise RuntimeError("ffmpeg extracted no frames")
    w, h = tiles[0][1].size
    rows = (len(tiles) + cols - 1) // cols
    gap = 6
    img = Image.new("RGB", (cols * (w + gap), rows * (h + gap)), (20, 22, 24))
    draw = ImageDraw.Draw(img)
    for k, (sec, tile) in enumerate(tiles):
        x, y = (k % cols) * (w + gap), (k // cols) * (h + gap)
        img.paste(tile, (x, y))
        draw.rectangle((x, y, x + 76, y + 28), fill=(0, 0, 0))
        draw.text((x + 6, y + 3), f"{sec}-{sec + 1}s", fill=(255, 220, 90), font=font)
    img.save(out, quality=88)
    return out


def transcribe(clip: Path, a) -> list:
    if a.offline:
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("faster-whisper is not installed: pip install faster-whisper (or use --no-transcribe)")
    model = WhisperModel(a.model, device=a.device, compute_type=a.compute_type, local_files_only=a.offline)
    # A lower VAD threshold than the default 0.5 keeps quiet or off-screen lines from being dropped.
    segs, _ = model.transcribe(str(clip), language=a.language or None, vad_filter=True,
                               vad_parameters=dict(threshold=a.vad_threshold))
    return [dict(start=round(s.start, 1), end=round(s.end, 1), text=s.text.strip()) for s in segs]


def words(text: str) -> list:
    return re.findall(r"[\w']+", text.lower())


def match_score(said: str, expected: str) -> float:
    """0..1 similarity of the word sequences (1.0 = same words in the same order)."""
    return round(difflib.SequenceMatcher(None, words(said), words(expected)).ratio(), 2)


def main():
    ap = argparse.ArgumentParser(
        description="QA one generated clip: ffprobe facts, a 1 fps labelled contact sheet, "
                    "and an optional offline transcript compared with the expected line.",
        epilog='Example: python tools/check_clip.py clips/SH05/SH05-take1__seedance-2.5__demo0012.mp4 --expected "The ferry leaves at six."')
    ap.add_argument("clip", help="video file to check")
    ap.add_argument("--expected", default="", help="the line the character should say (optional)")
    ap.add_argument("--out-dir", help="where to write .sheet.jpg and .check.json (default: next to the clip)")
    ap.add_argument("--cols", type=int, default=4, help="contact sheet columns (default: 4)")
    ap.add_argument("--tile-width", type=int, default=400, help="tile width in pixels (default: 400)")
    ap.add_argument("--font", help="TTF font for labels (default: Pillow's built-in font)")
    ap.add_argument("--no-transcribe", action="store_true", help="skip speech recognition (fast; listen yourself)")
    ap.add_argument("--model", default="large-v3", help="faster-whisper model name or path (default: large-v3)")
    ap.add_argument("--language", default="en", help="spoken language code; empty string = auto-detect (default: en)")
    ap.add_argument("--vad-threshold", type=float, default=0.2,
                    help="voice activity threshold; lower keeps quieter speech (default: 0.2)")
    ap.add_argument("--device", default="cpu", help="cpu or cuda (default: cpu)")
    ap.add_argument("--compute-type", default="int8", help="faster-whisper compute type (default: int8)")
    ap.add_argument("--offline", action="store_true",
                    help="use only cached models (sets HF_HUB_OFFLINE=1 and local_files_only)")
    a = ap.parse_args()

    clip = Path(a.clip)
    if not clip.is_file():
        sys.exit(f"not found: {clip}")
    out_dir = Path(a.out_dir) if a.out_dir else clip.parent
    out_dir.mkdir(parents=True, exist_ok=True)

    info = probe(clip)
    sheet = contact_sheet(clip, info["duration"], out_dir / f"{clip.stem}.sheet.jpg", a.cols, a.tile_width, a.font)
    said = [] if a.no_transcribe else transcribe(clip, a)
    said_text = " ".join(s["text"] for s in said)
    report = dict(clip=clip.name, **info, sheet=sheet.name, transcribed=not a.no_transcribe, speech=said,
                  expected=a.expected)
    if a.expected and said:
        report["match"] = match_score(said_text, a.expected)
    (out_dir / f"{clip.stem}.check.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"{clip.name}: {info['duration']} s, {info['width']}x{info['height']}, {info['fps']} fps")
    print("sheet:", sheet)
    if not a.no_transcribe:
        print("said:", " | ".join(f"{s['start']}-{s['end']}: {s['text']}" for s in said) or "(no speech found)")
    if a.expected:
        print("expected:", a.expected)
        if "match" in report:
            print("word match:", report["match"], "(1.0 = same words, same order)")


if __name__ == "__main__":
    main()
