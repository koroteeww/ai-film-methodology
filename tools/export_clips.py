#!/usr/bin/env python3
"""Copy every approved clip from the review board into one folder for editing, named in film order.

Reads the review board queue (tools/review_server.py format): every card with state "done" and an
"approved" video file. The shot of a clip is the approved file's folder name (frames/SH05/SH05_clip_APPROVED.mp4
-> SH05), or the file-name prefix before the first underscore with --shot-from prefix. Film order comes from
the shot list CSV.

Output: <out>/<NN>_<SHOT>_<CARD>.<ext> (NN = position of the shot in the shot list), and <out>/LIST.md with
shot, file, clip length, seconds used in the film (dur_s - insert_s) and title, plus the generated shots that
have no approved clip yet. Originals are never touched; a copy is refreshed only when the source changed.
Safe to re-run. Standard library only (ffprobe, if found, adds the real clip length to LIST.md).
"""
import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

VIDEO_EXT = {".mp4", ".mov", ".webm", ".mkv"}


def clip_length(ffprobe, p: Path) -> str:
    try:
        r = subprocess.run([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        return f"{float(r.stdout.strip()):.1f} s" if r.returncode == 0 and r.stdout.strip() else ""
    except (OSError, ValueError):
        return ""


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def main():
    ap = argparse.ArgumentParser(
        description="Copy approved clips from the review board into an edit folder, numbered in film order.",
        epilog="Example: python tools/export_clips.py --root my-film --queue review/queue.json "
               "--shotlist shots/shot-list.csv --out edit/clips")
    ap.add_argument("--root", default=".", help="project root; other paths are relative to it (default: cwd)")
    ap.add_argument("--queue", default="review/queue.json", help="review board queue (default: review/queue.json)")
    ap.add_argument("--shotlist", default="shots/shot-list.csv", help="shot list CSV (default: shots/shot-list.csv)")
    ap.add_argument("--out", default="edit/clips", help="output folder (default: edit/clips)")
    ap.add_argument("--round", help="only cards of this board round")
    ap.add_argument("--shot-from", choices=["parent", "prefix"], default="parent",
                    help="shot ID = approved file's folder name (default) or file-name prefix before '_'")
    ap.add_argument("--ffprobe", default="ffprobe", help="ffprobe executable, for clip lengths (default: on PATH)")
    a = ap.parse_args()

    root = Path(a.root).resolve()
    q = json.loads((root / a.queue).read_text(encoding="utf-8"))
    with open(root / a.shotlist, encoding="utf-8-sig", newline="") as f:
        shots = [r for r in csv.DictReader(f) if (r.get("shot_id") or "").strip()]
    order = {r["shot_id"].strip(): (k, r) for k, r in enumerate(shots, 1)}
    out = root / a.out
    out.mkdir(parents=True, exist_ok=True)
    if shutil.which(a.ffprobe) is None:
        a.ffprobe = None

    kept = {}
    for it in q.get("items", []):
        if it.get("state") != "done" or not it.get("approved"):
            continue
        if a.round and it.get("round") != a.round:
            continue
        src = root / it["approved"]
        if src.suffix.lower() not in VIDEO_EXT:
            continue
        shot = src.parent.name if a.shot_from == "parent" else src.name.split("_")[0]
        if shot not in order:
            print(f"warning: card {it.get('id')}: shot {shot} is not in the shot list (skipped)", file=sys.stderr)
            continue
        if not src.is_file():
            print(f"warning: card {it.get('id')}: approved file missing: {it['approved']}", file=sys.stderr)
            continue
        kept.setdefault(shot, []).append((it, src))

    rows, copied, missing = [], 0, []
    for shot, (k, r) in sorted(order.items(), key=lambda x: x[1][0]):
        if shot not in kept:
            if r.get("kind", "").strip().upper() in ("AI", "HYB") or num(r.get("gen_s")) > 0:
                missing.append(shot)
            continue
        for it, src in kept[shot]:
            card = re.sub(r"[^\w.\-]", "_", str(it.get("id", "card")))
            dst = out / f"{k:02d}_{shot}_{card}{src.suffix.lower()}"
            s = src.stat()
            if not dst.exists() or dst.stat().st_size != s.st_size or int(dst.stat().st_mtime) != int(s.st_mtime):
                tmp = dst.with_name(dst.name + ".part")
                shutil.copy2(src, tmp)
                os.replace(tmp, dst)
                copied += 1
            length = (clip_length(a.ffprobe, dst) if a.ffprobe else "") or \
                (f"{(it.get('settings') or {}).get('duration_s')} s" if (it.get("settings") or {}).get("duration_s") else "")
            in_film = num(r.get("dur_s")) - num(r.get("insert_s"))
            title = str(r.get("title", "")).replace("|", "/")
            rows.append(f"| {k:02d} | {shot} | `{dst.name}` | {length} | {in_film:g} s | {title} | {it.get('id', '')} |")

    lines = ["# Approved clips, in film order", "",
             f"Source: {a.queue}{' (round ' + a.round + ')' if a.round else ''}. Trim each clip to its length in the "
             "film. The originals and their provenance stay where the board points.", "",
             "| # | Shot | File | Clip | In film | Title | Card |", "|---|---|---|---|---|---|---|"] + rows
    if missing:
        lines += ["", f"**No approved clip yet ({len(missing)}):** " + ", ".join(missing)]
    tmp = out / "LIST.md.part"
    tmp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.replace(tmp, out / "LIST.md")
    print(f"{len(rows)} approved clips in {a.out} ({copied} copied now); {len(missing)} generated shots without one")


if __name__ == "__main__":
    main()
