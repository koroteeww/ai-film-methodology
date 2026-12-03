#!/usr/bin/env python3
"""Beat map for cutting picture to music: tempo, beats, bar downbeats, energy curve and section changes.

For every audio file it writes, into one JSON:
  {file: {"bpm", "duration", "beats": [s...], "downbeats": [s...], "bar_s",
          "energy": [[t, rms], ...] (0.5 s steps), "sections": [s...] (timbre-change peaks), "loudest_bar": s}}
and prints a one-line summary per track.

Downbeats assume a fixed number of beats per bar (default 4) and pick the beat phase with the strongest
low-frequency onsets (kick/bass). Treat them as suggestions: check by ear before you lock a cut to them.
Requires numpy and librosa (imported only when analysing, so --help works without them).
"""
import argparse
import json
import os
import sys
from pathlib import Path


def analyse(path: Path, beats_per_bar: int) -> dict:
    os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")   # avoids a duplicate OpenMP crash on some installs
    import numpy as np
    import librosa

    sr = 22050
    y, sr = librosa.load(str(path), sr=sr, mono=True)
    tempo, beats = librosa.beat.beat_track(y=y, sr=sr, units="frames")
    bt = librosa.frames_to_time(beats, sr=sr)
    onset = librosa.onset.onset_strength(y=y, sr=sr, fmax=250)       # low end only
    strength = onset[np.clip(beats, 0, len(onset) - 1)] if len(beats) else np.array([])
    n = beats_per_bar
    if len(strength) >= 2 * n:
        phase = int(np.argmax([strength[k::n].mean() if len(strength[k::n]) else 0 for k in range(n)]))
    else:
        phase = 0
    down = bt[phase::n]

    hop = sr // 2                                                     # 0.5 s steps
    rms = librosa.feature.rms(y=y, frame_length=hop * 2, hop_length=hop)[0]
    t = librosa.times_like(rms, sr=sr, hop_length=hop)
    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13, hop_length=hop)
    novelty = np.r_[0, np.linalg.norm(np.diff(mfcc, axis=1), axis=0)]
    peaks = librosa.util.peak_pick(novelty, pre_max=8, post_max=8, pre_avg=8, post_avg=8,
                                   delta=novelty.std() * 0.8, wait=16)

    bpm = float(np.atleast_1d(tempo)[0])
    bar = n * 60 / bpm if bpm else None
    loudest = None
    if len(down) > 1:
        energy = [float(rms[(t >= a) & (t < b)].mean()) if ((t >= a) & (t < b)).any() else 0.0
                  for a, b in zip(down, down[1:])]
        loudest = float(down[int(np.argmax(energy))])
    return {"bpm": round(bpm, 2), "duration": round(len(y) / sr, 2),
            "beats": [round(float(x), 3) for x in bt], "downbeats": [round(float(x), 3) for x in down],
            "bar_s": round(bar, 3) if bar else None,
            "energy": [[round(float(a), 1), round(float(b), 4)] for a, b in zip(t, rms)],
            "sections": [round(float(t[i]), 2) for i in peaks], "loudest_bar": loudest}


def main():
    ap = argparse.ArgumentParser(
        description="Analyse music tracks for editing: BPM, beats, downbeats, energy and section changes.",
        epilog='Example: python tools/beatmap.py music --pattern "*.wav" --pattern "*.mp3" --out music/beatmap.json')
    ap.add_argument("inputs", nargs="*", default=["."], help="audio files or folders (default: current folder)")
    ap.add_argument("--pattern", action="append",
                    help="glob for files inside folders; repeatable (default: *.wav, *.mp3, *.flac, *.m4a)")
    ap.add_argument("--beats-per-bar", type=int, default=4, help="beats per bar for downbeats (default: 4)")
    ap.add_argument("--out", default="beatmap.json", help="output JSON (default: beatmap.json)")
    a = ap.parse_args()

    patterns = a.pattern or ["*.wav", "*.mp3", "*.flac", "*.m4a"]
    files = []
    for item in a.inputs:
        p = Path(item)
        if p.is_dir():
            for pat in patterns:
                files += sorted(p.glob(pat))
        elif p.is_file():
            files.append(p)
    files = list(dict.fromkeys(files))
    if not files:
        sys.exit("no audio files found")

    out = {}
    for f in files:
        r = out[f.name] = analyse(f, a.beats_per_bar)
        first = r["downbeats"][0] if r["downbeats"] else "-"
        print(f"{f.name:32s} {r['bpm']:6.1f} BPM  {r['duration']:6.1f} s  bars {len(r['downbeats']):3d}  "
              f"first downbeat {first} s  sections {r['sections'][:6]}  loudest bar {r['loudest_bar']}")
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print("wrote", a.out)


if __name__ == "__main__":
    main()
