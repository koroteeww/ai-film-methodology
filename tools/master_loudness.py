#!/usr/bin/env python3
"""Final master step: two-pass EBU R128 loudness normalisation, optional upscale/burn-in, then automated QC.

Pass 1 measures the mix with ffmpeg's loudnorm filter; pass 2 applies the measured values in linear mode
(no pumping). Defaults: -14 LUFS integrated, -1.5 dBTP true peak, LRA 11 (a common streaming target;
check your festival's or platform's spec and change --target-i / --true-peak if it differs).

QC on the result (also available alone with --qc-only):
  - integrated loudness and true peak (ebur128)
  - black stretches longer than --black-min seconds (blackdetect)
  - frozen picture longer than --freeze-min seconds (freezedetect)
  - duration and resolution (ffprobe)
Requires ffmpeg and ffprobe on PATH.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

UPSCALE_SHARPEN = "unsharp=5:5:0.35:5:5:0.0"


def measure(src: Path, i, tp, lra) -> dict:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(src), "-vn",
                        "-af", f"loudnorm=I={i}:TP={tp}:LRA={lra}:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if not m:
        sys.exit("loudnorm measurement failed; ffmpeg output follows\n" + r.stderr[-2000:])
    return json.loads(m.group(0))


def loudnorm_filter(m: dict, i, tp, lra, rate) -> str:
    return (f"loudnorm=I={i}:TP={tp}:LRA={lra}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
            f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:"
            f"linear=true,aresample={rate}")


def qc(f: Path, black_min: float, freeze_min: float) -> dict:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(f), "-af", "ebur128=peak=true",
                        "-vf", f"blackdetect=d={black_min}:pix_th=0.05,freezedetect=n=0.001:d={freeze_min}",
                        "-f", "null", "-"], capture_output=True, text=True)
    s = r.stderr
    # the summary block at the end of ebur128 output: "I: -14.0 LUFS" and "Peak: -1.6 dBFS"
    integ = re.findall(r"\bI: +(-?[\d.]+) LUFS", s)
    peak = re.findall(r"\bPeak: +(-?[\d.]+) dBFS", s)
    black = [(float(a), float(b)) for a, b in re.findall(r"black_start: ?([\d.]+) black_end: ?([\d.]+)", s)]
    freeze = [float(x) for x in re.findall(r"freeze_start: ?([\d.]+)", s)]
    p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "format=duration:stream=width,height", "-of", "json", str(f)],
                       capture_output=True, text=True)
    info = json.loads(p.stdout or "{}")
    st = (info.get("streams") or [{}])[0]
    return {"file": f.name, "duration": float(info.get("format", {}).get("duration", 0) or 0),
            "width": st.get("width"), "height": st.get("height"),
            "integrated_lufs": float(integ[-1]) if integ else None,
            "true_peak_dbtp": float(peak[-1]) if peak else None,
            "black": black, "frozen_starts": freeze}


def print_qc(q: dict, target_i, tp):
    print(f"QC {q['file']}: {q['duration']:.2f} s, {q['width']}x{q['height']}")
    print(f"  integrated {q['integrated_lufs']} LUFS (target {target_i}), true peak {q['true_peak_dbtp']} dBTP (max {tp})")
    print(f"  black stretches: {q['black'] or 'none'}")
    print(f"  frozen picture starts: {q['frozen_starts'] or 'none'}")
    warn = []
    if q["integrated_lufs"] is not None and abs(q["integrated_lufs"] - target_i) > 1.0:
        warn.append("integrated loudness is more than 1 LU off target")
    if q["true_peak_dbtp"] is not None and q["true_peak_dbtp"] > tp + 0.5:
        warn.append("true peak above the limit")
    for w in warn:
        print("  WARNING:", w)
    print("  (black or frozen stretches may be intended, e.g. fades and held cards; check each one)")


def main():
    ap = argparse.ArgumentParser(
        description="Two-pass loudness normalisation of a finished cut, optional upscale and subtitle burn-in, then QC.",
        epilog="Examples\n"
               "  python tools/master_loudness.py cut.mp4 --out film_720p.mp4\n"
               "  python tools/master_loudness.py cut.mp4 --out film_1080p.mp4 --height 1080 --vf \"ass=texts.ass\"\n"
               "  python tools/master_loudness.py film_1080p.mp4 --qc-only",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", help="finished cut with the final mix (video + audio)")
    ap.add_argument("--out", help="output file (required unless --qc-only)")
    ap.add_argument("--target-i", type=float, default=-14.0, help="integrated loudness, LUFS (default: -14)")
    ap.add_argument("--true-peak", type=float, default=-1.5, help="true peak limit, dBTP (default: -1.5)")
    ap.add_argument("--lra", type=float, default=11.0, help="loudness range target (default: 11)")
    ap.add_argument("--height", type=int, help="scale to this height (Lanczos + light sharpening), e.g. 1080")
    ap.add_argument("--vf", help="extra video filter applied after scaling, e.g. ass=texts.ass to burn text")
    ap.add_argument("--fps", type=float, help="force an output frame rate, e.g. 30")
    ap.add_argument("--crf", type=int, default=17, help="x264 quality, lower = better (default: 17)")
    ap.add_argument("--preset", default="slow", help="x264 preset (default: slow)")
    ap.add_argument("--audio-bitrate", default="256k", help="AAC bitrate (default: 256k)")
    ap.add_argument("--sample-rate", type=int, default=48000, help="audio sample rate (default: 48000)")
    ap.add_argument("--copy-video", action="store_true",
                    help="copy the video stream untouched and only re-encode audio (no --height/--vf/--fps)")
    ap.add_argument("--black-min", type=float, default=1.0, help="report black stretches longer than this (s)")
    ap.add_argument("--freeze-min", type=float, default=4.0, help="report frozen picture longer than this (s)")
    ap.add_argument("--qc-only", action="store_true", help="only run QC on the input")
    ap.add_argument("--report", help="also write the QC result as JSON to this file")
    a = ap.parse_args()

    src = Path(a.input)
    if not src.is_file():
        sys.exit(f"not found: {src}")
    if a.qc_only:
        target = src
    else:
        if not a.out:
            sys.exit("--out is required (or use --qc-only)")
        if a.copy_video and (a.height or a.vf or a.fps):
            sys.exit("--copy-video cannot be combined with --height, --vf or --fps")
        target = Path(a.out)
        print("pass 1: measuring loudness ...", flush=True)
        m = measure(src, a.target_i, a.true_peak, a.lra)
        print(f"  measured {m['input_i']} LUFS, true peak {m['input_tp']} dBTP, LRA {m['input_lra']}")
        af = loudnorm_filter(m, a.target_i, a.true_peak, a.lra, a.sample_rate)
        cmd = ["ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", str(src)]
        if a.copy_video:
            cmd += ["-c:v", "copy"]
        else:
            vf = []
            if a.height:
                vf += [f"scale=-2:{a.height}:flags=lanczos", UPSCALE_SHARPEN]
            if a.vf:
                vf.append(a.vf)
            if vf:
                cmd += ["-vf", ",".join(vf)]
            cmd += ["-c:v", "libx264", "-preset", a.preset, "-crf", str(a.crf), "-pix_fmt", "yuv420p"]
            if a.fps:
                cmd += ["-r", f"{a.fps:g}"]
        cmd += ["-af", af, "-c:a", "aac", "-b:a", a.audio_bitrate, "-ar", str(a.sample_rate), "-ac", "2",
                "-movflags", "+faststart", str(target)]
        print("pass 2: rendering", target, flush=True)
        subprocess.run(cmd, check=True)

    q = qc(target, a.black_min, a.freeze_min)
    print_qc(q, a.target_i, a.true_peak)
    if a.report:
        Path(a.report).write_text(json.dumps(q, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
