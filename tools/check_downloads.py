#!/usr/bin/env python3
"""Check every downloaded clip against the shot list and the generation log (the download checker).

For each shot that needs generation (shot-list kind AI or HYB, or gen_s > 0) it looks at clips/<SHOT>/ and
flags, per file:
  - a name that does not follow <SHOT>-take<N>__<MODEL>__<JOB8>.<ext>
  - a file that does not play (ffprobe finds no video stream)
  - a clip shorter than the shot needs (default: dur_s - insert_s from the shot list; --need gen uses gen_s)
  - an aspect ratio more than 0.03 away from --aspect (default 16:9)
  - a height below --min-height (default 720)
  - an audio track that is missing (--audio expect) or present (--audio forbid)
  - a file with no line in gens/log.jsonl (save it with tools/save_generation.py)

Outputs (originals are never touched):
  --out      JSONL, one line per file: shot, file, bytes, checksum (SHA-256), dur, w, h, fps, audio, tool,
             settings, cost, gen_id, when, note. Rewritten on every run; it is a report, not the generation log.
  --status   Markdown table per shot: takes, problems, totals and the spend found in the log.
  --previews folder for one 4-frame strip per take (skip with --no-previews).

Needs ffprobe (and ffmpeg for previews) on PATH, or pass --ffprobe / --ffmpeg.
"""
import argparse
import csv
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

VIDEO_EXT = {".mp4", ".mov", ".webm", ".mkv"}


def probe(ffprobe, p: Path):
    r = subprocess.run([ffprobe, "-v", "error", "-show_entries",
                        "format=duration:stream=codec_type,width,height,r_frame_rate", "-of", "json", str(p)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        return None
    j = json.loads(r.stdout or "{}")
    streams = j.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"), None)
    if not v or not v.get("height"):
        return None
    try:
        num, den = (int(x) for x in v.get("r_frame_rate", "0/1").split("/"))
        fps = round(num / den, 2) if den else 0
    except ValueError:
        fps = 0
    dur = float(j.get("format", {}).get("duration") or 0)
    return {"dur": round(dur, 2), "w": int(v["width"]), "h": int(v["height"]), "fps": fps,
            "audio": any(s.get("codec_type") == "audio" for s in streams)}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def num(v, default=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def read_log(path: Path) -> dict:
    """file (posix, relative to root) -> generation log record."""
    out = {}
    if not path.is_file():
        print(f"note: no generation log at {path.name}; tool, cost and job ID stay empty", file=sys.stderr)
        return out
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
                out[str(rec["file"]).replace("\\", "/")] = rec
            except (ValueError, KeyError, TypeError):
                continue
    return out


def make_preview(ffmpeg, clip: Path, dur: float, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.stem + ".part" + dst.suffix)
    r = subprocess.run([ffmpeg, "-v", "error", "-y", "-i", str(clip), "-vf",
                        f"fps=4/{max(dur, 1):.3f},scale=320:-2,tile=4x1", "-frames:v", "1", str(tmp)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode == 0 and tmp.is_file():
        os.replace(tmp, dst)
    elif tmp.exists():
        tmp.unlink()


def main():
    ap = argparse.ArgumentParser(
        description="Check downloaded clips: naming, playability, length, aspect, resolution, audio, log entry.",
        epilog="Example: python tools/check_downloads.py --root my-film --shotlist shots/shot-list.csv "
               "--audio expect")
    ap.add_argument("--root", default=".", help="project root; other paths are relative to it (default: cwd)")
    ap.add_argument("--shotlist", default="shots/shot-list.csv",
                    help="shot list CSV with shot_id, kind, dur_s, gen_s, insert_s (default: shots/shot-list.csv)")
    ap.add_argument("--clips", default="clips", help="folder with one subfolder per shot (default: clips)")
    ap.add_argument("--log", default="gens/log.jsonl", help="generation log (default: gens/log.jsonl)")
    ap.add_argument("--out", default="review/downloads.jsonl", help="report JSONL (default: review/downloads.jsonl)")
    ap.add_argument("--status", default="review/DOWNLOADS.md", help="status table (default: review/DOWNLOADS.md)")
    ap.add_argument("--previews", default="review/previews", help="preview strip folder (default: review/previews)")
    ap.add_argument("--no-previews", action="store_true", help="do not make preview strips")
    ap.add_argument("--need", choices=["edit", "gen"], default="edit",
                    help="minimum length: edit = dur_s - insert_s (default), gen = gen_s")
    ap.add_argument("--aspect", default="16:9", help="expected aspect W:H (default: 16:9; tolerance 0.03)")
    ap.add_argument("--min-height", type=int, default=720, help="minimum height in pixels (default: 720)")
    ap.add_argument("--audio", choices=["any", "expect", "forbid"], default="any",
                    help="audio track: expect (spoken clips), forbid (silent plan), any (default)")
    ap.add_argument("--ffprobe", default="ffprobe", help="ffprobe executable (default: ffprobe on PATH)")
    ap.add_argument("--ffmpeg", default="ffmpeg", help="ffmpeg executable (default: ffmpeg on PATH)")
    ap.add_argument("--strict", action="store_true", help="exit with code 1 if any problem is found")
    a = ap.parse_args()

    root = Path(a.root).resolve()
    sl = root / a.shotlist
    if not sl.is_file():
        sys.exit(f"shot list not found: {a.shotlist}")
    aw, ah = (float(x) for x in a.aspect.split(":"))
    target_ratio = aw / ah
    with open(sl, encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if (r.get("shot_id") or "").strip()]
    gen_rows = [r for r in rows if (r.get("kind", "").strip().upper() in ("AI", "HYB")) or num(r.get("gen_s")) > 0]
    log = read_log(root / a.log)

    report, status = [], ["# Downloads status", "", f"Checked {datetime.now():%Y-%m-%d %H:%M}. "
                          f"Minimum length: {'gen_s' if a.need == 'gen' else 'dur_s - insert_s'}; aspect {a.aspect}; "
                          f"min height {a.min_height}p; audio: {a.audio}.", "",
                          "| Shot | Kind | Needs | Takes | Problems |", "|---|---|---|---|---|"]
    n_problems, spend, with_takes = 0, 0.0, 0
    for r in gen_rows:
        sid = r["shot_id"].strip()
        need = num(r.get("gen_s")) if a.need == "gen" else num(r.get("dur_s")) - num(r.get("insert_s"))
        d = root / a.clips / sid
        files = sorted(p for p in d.iterdir() if p.suffix.lower() in VIDEO_EXT) if d.is_dir() else []
        files = [p for p in files if ".part" not in p.name]
        with_takes += bool(files)
        probs = []
        for f in files:
            mine = []
            parts = f.stem.split("__")
            if len(parts) != 3 or not re.fullmatch(rf"{re.escape(sid)}-take\d+", parts[0]) or not all(parts):
                mine.append(f"name should be {sid}-take<N>__<MODEL>__<JOB8>{f.suffix}")
            info = probe(a.ffprobe, f)
            if not info:
                mine.append("unplayable (no video stream)")
                info = {}
            else:
                if info["dur"] + 0.05 < need:
                    mine.append(f"{info['dur']} s < {need:g} s needed")
                if abs(info["w"] / info["h"] - target_ratio) > 0.03:
                    mine.append(f"not {a.aspect} ({info['w']}x{info['h']})")
                if info["h"] < a.min_height:
                    mine.append(f"below {a.min_height}p ({info['h']}p)")
                if a.audio == "expect" and not info["audio"]:
                    mine.append("no audio track (expected one)")
                if a.audio == "forbid" and info["audio"]:
                    mine.append("has an audio track (the plan was silent; harmless if the edit drops it)")
            rel = f.relative_to(root).as_posix()
            rec = log.get(rel)
            if rec is None:
                mine.append("no line in the generation log")
                rec = {}
            spend += num(rec.get("cost", rec.get("credits")))
            settings = ", ".join(str(x) for x in (rec.get("res"), f"{rec['dur_s']} s" if rec.get("dur_s") else "",
                                                  rec.get("mode")) if x)
            report.append({"shot": sid, "file": rel, "bytes": f.stat().st_size, "checksum": sha256(f),
                           "dur": info.get("dur", 0), "w": info.get("w", 0), "h": info.get("h", 0),
                           "fps": info.get("fps", 0), "audio": info.get("audio", False),
                           "tool": rec.get("model", ""), "settings": settings,
                           "cost": rec.get("cost", rec.get("credits", "")), "gen_id": rec.get("job_id", ""),
                           "when": rec.get("time", ""), "note": "; ".join(mine)})
            probs += [f"{f.name}: {m}" for m in mine]
            if info and not a.no_previews:
                prev = root / a.previews / sid / f"{f.stem}.jpg"
                if not prev.exists():
                    make_preview(a.ffmpeg, f, info["dur"], prev)
        n_problems += len(probs)
        status.append(f"| {sid} | {r.get('kind', '')} | {need:g} s | {len(files)} | "
                      f"{'; '.join(probs).replace('|', '/') or ('ok' if files else '-')} |")

    status += ["", f"**Shots with at least one take:** {with_takes} / {len(gen_rows)}",
               f"**Files checked:** {len(report)}", f"**Problems:** {n_problems}",
               f"**Spend on these files (from the generation log):** {spend:g}"]
    for path, text in ((root / a.out, "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in report)),
                       (root / a.status, "\n".join(status) + "\n")):
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".part")
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, path)
    print("\n".join(status[-4:]))
    print("wrote", a.out, "and", a.status)
    if a.strict and n_problems:
        sys.exit(1)


if __name__ == "__main__":
    main()
