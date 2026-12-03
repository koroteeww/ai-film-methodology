#!/usr/bin/env python3
"""Find the sharpest, steadiest window of a real (handheld) clip and export it cropped to the film's frame.

How it scores:
  - samples about 5 frames per second
  - sharpness = variance of the Laplacian on the crop band (scaled to 480 px wide)
  - motion    = mean absolute difference to the previous sample (shake, pans, people walking through)
  - score     = sharpness / max(sharpness) - 0.5 * motion / max(motion)
  - picks the window of length --dur with the best mean score (after --start-min)
Exports the window as H.264 (no audio unless --audio) plus a 4-frame contact strip <out stem>_strip.jpg
so a human can judge it at a glance.

Crop: a band with the output's aspect ratio (default 16:9), --crop-w of the frame width, centred at
(--crop-x, --crop-y) as fractions of the frame. Phone videos often carry a rotation tag; OpenCV and
ffmpeg do not always agree on applying it, so the crop maths uses ffprobe's displayed size and the
tool rotates decoded frames only if their shape disagrees with it.
Requires: opencv-python, numpy, ffmpeg, ffprobe.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path


def display_size(ffprobe, src):
    r = subprocess.run([ffprobe, "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height:stream_side_data=rotation", "-of", "json", src],
                       capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"ffprobe failed: {r.stderr.strip()}")
    st = json.loads(r.stdout)["streams"][0]
    rot = 0
    for sd in st.get("side_data_list", []) or []:
        rot = int(sd.get("rotation", 0) or 0)
    w, h = st["width"], st["height"]
    return ((h, w) if abs(rot) == 90 else (w, h)), rot


def main():
    ap = argparse.ArgumentParser(
        description="Pick the sharpest/steadiest window of a clip and export it cropped and scaled.",
        epilog="Examples\n"
               "  python tools/best_window.py refs/harbour_walk.mp4 edit/real/SH02_harbour.mp4 --dur 6\n"
               "  python tools/best_window.py refs/phone_portrait.mov edit/real/SH11_hands.mp4 --dur 4 --crop-y 0.6 --audio",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", help="input clip (not modified)")
    ap.add_argument("dst", help="output .mp4")
    ap.add_argument("--dur", type=float, required=True, help="window length, seconds")
    ap.add_argument("--crop-x", type=float, default=0.5, help="band centre, fraction of width (default: 0.5)")
    ap.add_argument("--crop-y", type=float, default=0.5, help="band centre, fraction of height (default: 0.5)")
    ap.add_argument("--crop-w", type=float, default=1.0, help="band width as a fraction of frame width (default: 1.0)")
    ap.add_argument("--start-min", type=float, default=0.0, help="ignore windows starting before this time, s")
    ap.add_argument("--size", default="1920x1080", help="output size WxH; also sets the crop aspect (default: 1920x1080)")
    ap.add_argument("--fps", type=float, default=25, help="output frame rate (default: 25)")
    ap.add_argument("--crf", default="16", help="libx264 CRF (default: 16)")
    ap.add_argument("--audio", action="store_true", help="keep audio (AAC 192k)")
    ap.add_argument("--overwrite", action="store_true", help="replace dst if it exists")
    ap.add_argument("--ffmpeg", default="ffmpeg")
    ap.add_argument("--ffprobe", default="ffprobe")
    a = ap.parse_args()

    os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")  # avoids an OpenMP clash when torch is also installed
    import cv2
    import numpy as np

    src, dst = Path(a.src).resolve(), Path(a.dst).resolve()
    if not src.is_file():
        sys.exit(f"not found: {src}")
    if src == dst:
        sys.exit("dst must differ from src")
    if dst.exists() and not a.overwrite:
        sys.exit(f"{dst} exists; pass --overwrite to replace it")
    ow, oh = (int(v) for v in a.size.lower().split("x"))

    (dw, dh), rot = display_size(a.ffprobe, str(src))
    cw = int(dw * a.crop_w) // 2 * 2
    ch = int(cw * oh / ow) // 2 * 2
    if ch > dh:  # band taller than the frame (e.g. portrait source): fit by height instead
        ch = dh // 2 * 2
        cw = int(ch * ow / oh) // 2 * 2
    cx = int(min(max(a.crop_x * dw - cw / 2, 0), dw - cw))
    cy = int(min(max(a.crop_y * dh - ch / 2, 0), dh - ch))

    cap = cv2.VideoCapture(str(src))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    step = max(1, int(round(fps / 5)))
    rate = fps / step  # samples per second actually used
    scores, prev = [], None
    for i in range(0, n, step):
        cap.set(cv2.CAP_PROP_POS_FRAMES, i)
        ok, f = cap.read()
        if not ok:
            break
        if f.shape[:2] != (dh, dw) and f.shape[:2] == (dw, dh):
            f = cv2.rotate(f, cv2.ROTATE_90_CLOCKWISE if rot in (-90, 270) else cv2.ROTATE_90_COUNTERCLOCKWISE)
        band = cv2.cvtColor(f[cy:cy + ch, cx:cx + cw], cv2.COLOR_BGR2GRAY)
        band = cv2.resize(band, (480, max(2, int(480 * ch / cw))))
        sharp = cv2.Laplacian(band, cv2.CV_64F).var()
        motion = 0.0 if prev is None else float(np.mean(cv2.absdiff(band, prev)))
        prev = band
        scores.append((i / fps, sharp, motion))
    cap.release()
    if not scores:
        sys.exit("could not decode any frame")
    t = np.array([s[0] for s in scores])
    sh = np.array([s[1] for s in scores])
    mo = np.array([s[2] for s in scores])
    score = sh / (sh.max() + 1e-6) - 0.5 * mo / (mo.max() + 1e-6)
    win = max(1, int(round(a.dur * rate)))
    best, bt = None, None
    for k in range(0, len(t) - win + 1):
        if t[k] < a.start_min:
            continue
        m = float(score[k:k + win].mean())
        if best is None or m > best:
            best, bt = m, float(t[k])
    if bt is None:
        print(f"WARNING: the clip ({len(t) / rate:.1f} s) has no full {a.dur} s window after --start-min; "
              "exporting from --start-min to the end (shorter than --dur)")
        bt, best = a.start_min, float(score.mean())
    print(f"{src.name}: {len(t) / rate:.1f}s scanned, best window {bt:.1f}-{bt + a.dur:.1f}s (score {best:.2f}), "
          f"crop {cw}x{ch}+{cx}+{cy} of {dw}x{dh}")

    vf = f"crop={cw}:{ch}:{cx}:{cy},scale={ow}:{oh}:flags=lanczos,setsar=1,fps={a.fps}"
    dst.parent.mkdir(parents=True, exist_ok=True)
    part = dst.with_name(dst.stem + ".part.mp4")
    cmd = [a.ffmpeg, "-hide_banner", "-v", "error", "-y", "-ss", f"{bt:.2f}", "-t", f"{a.dur}", "-i", str(src),
           "-vf", vf, "-c:v", "libx264", "-crf", a.crf, "-pix_fmt", "yuv420p"]
    cmd += (["-c:a", "aac", "-b:a", "192k"] if a.audio else ["-an"]) + ["-movflags", "+faststart", str(part)]
    if subprocess.run(cmd).returncode != 0:
        sys.exit(f"ffmpeg failed; partial file left at {part}")
    os.replace(part, dst)
    strip = dst.with_name(dst.stem + "_strip.jpg")
    subprocess.run([a.ffmpeg, "-hide_banner", "-v", "error", "-y", "-i", str(dst), "-vf",
                    f"fps={4 / a.dur},scale=480:-2,tile=4x1", "-frames:v", "1", str(strip)], check=True)
    print("->", dst, "+", strip)


if __name__ == "__main__":
    main()
