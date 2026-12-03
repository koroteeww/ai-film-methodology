#!/usr/bin/env python3
"""Extract the audio track of one or more videos to WAV, by default 16 kHz mono for speech recognition.

16 kHz mono 16-bit PCM is what Whisper-family models resample to internally, so extracting at that
rate keeps the files small and the transcription input identical. Use --rate 48000 --channels 2
for an editing-quality copy instead.
Output: <out-dir>/<video stem>.wav (written as .part.wav, then renamed). Requires ffmpeg.
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(
        description="Extract audio from videos to WAV (default 16 kHz mono, for Whisper).",
        epilog="Examples\n"
               "  python tools/extract_audio.py clips/SH05/SH05-take2__seedance-2.5__a1b2c3d4.mp4 --out-dir edit/audio\n"
               "  python tools/extract_audio.py edit/cut_v3.mp4 --rate 48000 --channels 2 --out-dir edit/audio",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("videos", nargs="+", help="input video files (not modified)")
    ap.add_argument("--out-dir", default="edit/audio", help="output folder (default: edit/audio)")
    ap.add_argument("--rate", type=int, default=16000, help="sample rate, Hz (default: 16000)")
    ap.add_argument("--channels", type=int, default=1, help="channels (default: 1)")
    ap.add_argument("--overwrite", action="store_true", help="replace existing WAVs")
    ap.add_argument("--ffmpeg", default="ffmpeg")
    a = ap.parse_args()

    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    bad = 0
    for v in map(Path, a.videos):
        dst = out_dir / f"{v.stem}.wav"
        if not v.is_file():
            print("missing", v)
            bad += 1
            continue
        if dst.exists() and not a.overwrite:
            print("skip (exists)", dst)
            continue
        part = dst.with_name(dst.stem + ".part.wav")
        r = subprocess.run([a.ffmpeg, "-hide_banner", "-y", "-v", "error", "-i", str(v), "-vn",
                            "-ac", str(a.channels), "-ar", str(a.rate), "-c:a", "pcm_s16le", str(part)])
        if r.returncode != 0:
            part.unlink(missing_ok=True)
            print("FAILED", v, "(no audio stream?)")
            bad += 1
            continue
        os.replace(part, dst)
        print("ok", dst)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
