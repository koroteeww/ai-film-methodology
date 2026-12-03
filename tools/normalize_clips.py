#!/usr/bin/env python3
"""Normalise real (camera/phone) clips for the animatic or edit: same size, frame rate and loudness.

Why: real footage arrives in every format and level. In the rough cut one phone clip that peaks at
0 dBFS jumps out of the AI clips around it and makes viewers flinch. Giving every real clip the same
picture format and the same loudness (default -20 LUFS integrated, -2 dBTP, LRA 11) removes that,
and the final master (master_loudness.py) then sets the delivery level for the whole mix.

Per clip:
  - picture: scale to fill --size, centre-crop the overflow (no letterbox), --fps (default 1280x720 @ 30)
  - sound:   ffmpeg loudnorm (single pass, fine for short clips), AAC 160k at 48 kHz
             (48 kHz stereo for every clip: concatenation needs identical audio parameters on all inputs)
  - no audio track: a silent 48 kHz stereo track is added so every clip concatenates the same way
                    (use --fail-no-audio to stop instead)
Clip spec: PATH, or PATH@START+DUR to cut (seconds), e.g. refs/harbour.mp4@12.5+5
Output: <out-dir>/<stem>_norm.mp4 (via .part.mp4). Originals are never touched. Requires ffmpeg, ffprobe.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path


def parse_spec(spec: str):
    start, dur, path = 0.0, None, spec
    if "@" in spec and not Path(spec).is_file():  # a real file name may contain "@"
        path, cut = spec.rsplit("@", 1)
        s, _, d = cut.partition("+")
        start = float(s or 0)
        dur = float(d) if d else None
    return Path(path), start, dur


def has_audio(ffprobe, p: Path) -> bool:
    r = subprocess.run([ffprobe, "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                        "-of", "json", str(p)], capture_output=True, text=True)
    return bool(json.loads(r.stdout or "{}").get("streams"))


def main():
    ap = argparse.ArgumentParser(
        description="Normalise real clips to one size/frame rate and one loudness (default 720p30, -20 LUFS).",
        epilog="Examples\n"
               "  python tools/normalize_clips.py refs/harbour_walk.mp4@3+5 refs/kitchen_tap.mov --out-dir edit/real_norm\n"
               "  python tools/normalize_clips.py edit/real/harbour.mp4 edit/real/lamp_room.mp4 --size 1920x1080 --fps 25 --lufs -23",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clips", nargs="+", help="clip specs: PATH or PATH@START+DUR")
    ap.add_argument("--out-dir", default="edit/real_norm", help="output folder (default: edit/real_norm)")
    ap.add_argument("--suffix", default="_norm", help="added to each output name (default: _norm)")
    ap.add_argument("--size", default="1280x720", help="output WxH (default: 1280x720)")
    ap.add_argument("--fps", default="30", help="output frame rate (default: 30)")
    ap.add_argument("--lufs", type=float, default=-20.0, help="integrated loudness target (default: -20)")
    ap.add_argument("--true-peak", type=float, default=-2.0, help="true peak limit, dBTP (default: -2)")
    ap.add_argument("--lra", type=float, default=11.0, help="loudness range target (default: 11)")
    ap.add_argument("--crf", default="20", help="libx264 CRF (default: 20, preview quality)")
    ap.add_argument("--fail-no-audio", action="store_true", help="stop on a clip without audio instead of adding silence")
    ap.add_argument("--overwrite", action="store_true", help="replace existing outputs")
    ap.add_argument("--ffmpeg", default="ffmpeg")
    ap.add_argument("--ffprobe", default="ffprobe")
    a = ap.parse_args()

    w, h = (int(v) for v in a.size.lower().split("x"))
    vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1,fps={a.fps}"
    af = f"loudnorm=I={a.lufs}:TP={a.true_peak}:LRA={a.lra},aresample=48000"
    enc = ["-c:v", "libx264", "-preset", "medium", "-crf", a.crf, "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart"]
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    bad = 0
    for spec in a.clips:
        src, start, dur = parse_spec(spec)
        if not src.is_file():
            print("missing", src)
            bad += 1
            continue
        dst = out_dir / f"{src.stem}{a.suffix}.mp4"
        if dst.resolve() == src.resolve():
            sys.exit(f"output would overwrite the input: {src}")
        if dst.exists() and not a.overwrite:
            print("skip (exists)", dst)
            continue
        cut = ["-ss", str(start)] + (["-t", str(dur)] if dur else [])
        cmd = [a.ffmpeg, "-hide_banner", "-v", "error", "-y"] + cut + ["-i", str(src)]
        if has_audio(a.ffprobe, src):
            cmd += ["-vf", vf, "-af", af]
            note = ""
        else:
            if a.fail_no_audio:
                print("NO AUDIO", src)
                bad += 1
                continue
            cmd += ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
                    "-map", "0:v:0", "-map", "1:a:0", "-shortest", "-vf", vf]
            note = " (no audio in source: silence added)"
        part = dst.with_name(dst.stem + ".part.mp4")
        if subprocess.run(cmd + enc + [str(part)]).returncode != 0:
            part.unlink(missing_ok=True)
            print("FAILED", src)
            bad += 1
            continue
        os.replace(part, dst)
        print("ok", dst, note)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
