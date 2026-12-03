#!/usr/bin/env python3
"""Burn an .ass (or .srt) subtitle file into a video: libx264 CRF 17, BT.709 tags, audio copied.

The encode goes to <out>.part.mp4 first and is renamed only when ffmpeg succeeds, so a half-written
file never looks finished. The input video is never touched.

Hard-won details kept from the original pipeline:
  - libass filter paths are fragile on Windows: a drive-letter colon or non-ASCII characters in the
    path break the filter argument (the colon is read as an option separator). Instead of escaping,
    this tool copies the subtitle file into a temporary folder under a plain ASCII name and runs ffmpeg
    with that folder as its working directory, so the filter sees only "subs.ass".
  - --test START DUR renders a short excerpt. After an input seek the subtitle clock would start at 0,
    so the filter chain shifts timestamps forward by START before libass and back afterwards:
    setpts=PTS+START/TB,ass=...,setpts=PTS-START/TB.
  - Colour tags (primaries, transfer, matrix = bt709) are written explicitly; an untagged file leaves
    the colour interpretation to each player.
Requires ffmpeg built with libass.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(
        description="Burn subtitles (.ass/.srt) into a video with libx264 and BT.709 colour tags.",
        epilog="Examples\n"
               "  python tools/burn_subs.py edit/cut_v3.mp4 edit/cut_v3.en.ass --out delivery/film_en.mp4\n"
               "  python tools/burn_subs.py edit/cut_v3.mp4 edit/cut_v3.en.ass --out edit/test_burn.mp4 --test 25 20",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", help="source video (not modified)")
    ap.add_argument("subs", help="subtitle file, .ass (styled) or .srt")
    ap.add_argument("--out", required=True, help="output .mp4")
    ap.add_argument("--test", nargs=2, type=float, metavar=("START", "DUR"),
                    help="render only DUR seconds starting at START (quick check of style and timing)")
    ap.add_argument("--crf", default="17", help="libx264 CRF (default: 17, visually lossless for delivery)")
    ap.add_argument("--preset", default="slow", help="libx264 preset (default: slow)")
    ap.add_argument("--threads", default="0", help="encoder threads, 0 = auto (default: 0)")
    ap.add_argument("--overwrite", action="store_true", help="replace --out if it exists")
    ap.add_argument("--ffmpeg", default="ffmpeg", help="ffmpeg executable (default: ffmpeg on PATH)")
    a = ap.parse_args()

    src, subs, final = Path(a.video).resolve(), Path(a.subs).resolve(), Path(a.out).resolve()
    ffmpeg = a.ffmpeg
    if Path(ffmpeg).parent != Path("."):  # a path with a folder: make it absolute, ffmpeg runs in a temp cwd
        ffmpeg = str(Path(ffmpeg).resolve())
    for p in (src, subs):
        if not p.is_file():
            sys.exit(f"not found: {p}")
    if final in (src, subs):
        sys.exit("--out must differ from the inputs")
    if final.exists() and not a.overwrite:
        sys.exit(f"{final} exists; pass --overwrite to replace it")
    ext = subs.suffix.lower()
    if ext not in (".ass", ".ssa", ".srt"):
        sys.exit("subtitle file must be .ass, .ssa or .srt")

    with tempfile.TemporaryDirectory(prefix="burn_") as tmp:
        name = "subs" + ext
        shutil.copyfile(subs, Path(tmp) / name)
        filt = f"ass={name}" if ext in (".ass", ".ssa") else f"subtitles={name}"
        cmd = [ffmpeg, "-hide_banner", "-y", "-v", "error", "-stats"]
        vf = filt
        if a.test:
            start, dur = a.test
            cmd += ["-ss", str(start), "-t", str(dur)]
            vf = f"setpts=PTS+{start}/TB,{filt},setpts=PTS-{start}/TB"  # keep subtitle clock aligned after seek
        cmd += ["-i", str(src), "-vf", vf,
                "-c:v", "libx264", "-crf", a.crf, "-preset", a.preset, "-pix_fmt", "yuv420p",
                "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                "-threads", a.threads, "-c:a", "copy", "-movflags", "+faststart"]
        final.parent.mkdir(parents=True, exist_ok=True)
        part = final.with_name(final.stem + ".part.mp4")
        r = subprocess.run(cmd + [str(part)], cwd=tmp)
    if r.returncode != 0:
        sys.exit(f"ffmpeg failed ({r.returncode}); partial file left at {part}")
    os.replace(part, final)
    print("ok", final)


if __name__ == "__main__":
    main()
