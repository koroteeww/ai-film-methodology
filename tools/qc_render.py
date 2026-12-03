#!/usr/bin/env python3
"""Quick QC of a rendered video: ffprobe facts, pass/fail checks, and frame grabs for a human to look at.

Checks (exit code 1 if any fails):
  - resolution at least --min-width x --min-height
  - an audio stream is present (skip with --no-audio-ok)
  - with --source: the duration matches the source within --max-drift seconds
    (a burn-in or re-encode should never change the length)
Frame grabs:
  - with --srt: one frame at the midpoint of evenly spaced subtitle cues, printed with the cue text,
    so you can see each burned line is on screen, readable and correctly timed
  - without --srt: --frames evenly spaced frames
Frames go to --frames-dir as <stem>_NN.jpg (960 px wide). Requires ffmpeg and ffprobe.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

CUE = re.compile(r"(\d+):(\d\d):(\d\d)[,.](\d{3}) --> (\d+):(\d\d):(\d\d)[,.](\d{3})[^\n]*\n(.*?)(?:\n\s*\n|\Z)", re.S)


def probe(ffprobe, p: Path) -> dict:
    r = subprocess.run([ffprobe, "-v", "error", "-show_entries",
                        "format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate,"
                        "color_primaries,color_transfer,color_space",
                        "-of", "json", str(p)], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"ffprobe failed on {p}: {r.stderr.strip()}")
    return json.loads(r.stdout)


def summary(j: dict) -> str:
    parts = []
    for s in j.get("streams", []):
        if s["codec_type"] == "video":
            parts.append(f"video {s['codec_name']} {s.get('width')}x{s.get('height')} @ {s.get('r_frame_rate')} "
                         f"({s.get('color_primaries', '?')}/{s.get('color_transfer', '?')}/{s.get('color_space', '?')})")
        elif s["codec_type"] == "audio":
            parts.append(f"audio {s['codec_name']}")
        else:
            parts.append(s["codec_type"])
    return f"{float(j['format'].get('duration', 0)):.3f} s; " + "; ".join(parts)


def read_cues(path: Path):
    text = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    out = []
    for c in CUE.findall(text + "\n"):
        t0 = int(c[0]) * 3600 + int(c[1]) * 60 + int(c[2]) + int(c[3]) / 1000
        t1 = int(c[4]) * 3600 + int(c[5]) * 60 + int(c[6]) + int(c[7]) / 1000
        out.append((t0, t1, " / ".join(l.strip() for l in c[8].strip().split("\n"))))
    return out


def main():
    ap = argparse.ArgumentParser(
        description="QC a rendered video: probe, pass/fail checks, frame grabs at subtitle cues.",
        epilog="Examples\n"
               "  python tools/qc_render.py delivery/film_en.mp4 --source edit/cut_v3.mp4 --srt edit/cut_v3.en.srt\n"
               "  python tools/qc_render.py delivery/film_720p.mp4 --min-width 1280 --min-height 720 --frames 12",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", help="rendered video to check")
    ap.add_argument("--source", help="the video it was rendered from (enables the duration check)")
    ap.add_argument("--srt", help="SRT with the burned cues; frames are taken at cue midpoints")
    ap.add_argument("--frames", type=int, default=8, help="number of frame grabs (default: 8)")
    ap.add_argument("--frames-dir", default="edit/qc_frames", help="where to write frames (default: edit/qc_frames)")
    ap.add_argument("--min-width", type=int, default=1920, help="minimum width (default: 1920)")
    ap.add_argument("--min-height", type=int, default=1080, help="minimum height (default: 1080)")
    ap.add_argument("--max-drift", type=float, default=0.2, help="allowed duration difference vs --source, s (default: 0.2)")
    ap.add_argument("--no-audio-ok", action="store_true", help="do not fail when there is no audio stream")
    ap.add_argument("--ffmpeg", default="ffmpeg")
    ap.add_argument("--ffprobe", default="ffprobe")
    a = ap.parse_args()

    out = Path(a.video)
    if not out.is_file():
        sys.exit(f"not found: {out}")
    po = probe(a.ffprobe, out)
    print("output:", summary(po))
    fails = []
    vids = [s for s in po["streams"] if s["codec_type"] == "video"]
    if not vids:
        fails.append("no video stream")
    else:
        v = vids[0]
        if (v.get("width") or 0) < a.min_width or (v.get("height") or 0) < a.min_height:
            fails.append(f"resolution {v.get('width')}x{v.get('height')} below {a.min_width}x{a.min_height}")
    if not a.no_audio_ok and not any(s["codec_type"] == "audio" for s in po["streams"]):
        fails.append("no audio stream")
    dur = float(po["format"].get("duration", 0) or 0)
    if a.source:
        ps = probe(a.ffprobe, Path(a.source))
        print("source:", summary(ps))
        d = abs(float(ps["format"].get("duration", 0) or 0) - dur)
        if d >= a.max_drift:
            fails.append(f"duration differs from source by {d:.2f} s")
    for f in fails:
        print("FAIL:", f)
    if not fails:
        print("probe OK")

    fdir = Path(a.frames_dir)
    fdir.mkdir(parents=True, exist_ok=True)
    if a.srt:
        cues = read_cues(Path(a.srt))
        print(len(cues), "cues in SRT")
        if not cues:
            print("WARNING: no cues parsed; check the SRT format")
        step = max(1, len(cues) // max(1, a.frames))
        picks = [((t0 + t1) / 2, txt) for t0, t1, txt in cues[::step][:a.frames]]
    else:
        n = max(1, a.frames)
        picks = [(dur * (k + 0.5) / n, "") for k in range(n)]
    for n, (t, txt) in enumerate(picks):
        f = fdir / f"{out.stem}_{n:02d}.jpg"
        subprocess.run([a.ffmpeg, "-hide_banner", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", str(out),
                        "-frames:v", "1", "-vf", "scale=960:-2", str(f)], check=True)
        print(f"{t:8.2f}s  {f.name}  {txt}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
