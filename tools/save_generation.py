#!/usr/bin/env python3
"""Save one or more generated files into the project with full provenance (the generation logger).

For every generation it:
  1. copies the downloaded file (or fetches a URL you give it) into gens/<SHOT>/ or clips/<SHOT>/,
     named <ASSET>__<MODEL>__<JOB8>.<ext> (JOB8 = the first 8 characters of the job ID), bytes unchanged;
  2. writes a sidecar <same name>.txt with the model, job, cost, references and the exact prompt;
  3. appends one line to gens/log.jsonl (the fields tools/provenance.py reads) and one row to gens/LOG.md.

It never calls a vendor API and never records a download URL (platform URLs are often signed and expire;
they do not belong in a log you may share). It never overwrites: if the target name exists with the same
content the job is reported as already saved and not logged twice; with different content it stops.

Single file:
  python tools/save_generation.py --root <project> --src downloads/img.png --shot SH05 --asset F-SH05 \
      --model nano-banana-pro --job-id <platform job id> --cost 2 --prompt-file prompts/SH05_frame.txt \
      --ref refs/mara_face_A.png --ref refs/kitchen_plate.png

Batch (a JSON list; same keys as the long options, with "src" or "url" per item):
  python tools/save_generation.py --root <project> --jobs downloads/jobs.json

Standard library only.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

VIDEO_EXT = {".mp4", ".mov", ".webm", ".mkv"}
AUDIO_EXT = {".wav", ".mp3", ".m4a", ".flac", ".ogg"}
LOG_MD_HEADER = ("# Generation log\n\nOne row per generated file. The full record is in log.jsonl.\n\n"
                 "| time | shot | asset | model | job | cost | file | note |\n|---|---|---|---|---|---|---|---|\n")
EPILOG = """Batch file (--jobs): a JSON list of objects with keys src or url, shot, asset or take, model,
job_id, reported, cost, prompt or prompt_file, refs (list), note, mode, res, dur_s, dest, time.

Example:
  python tools/save_generation.py --root my-film --src downloads/out.png --shot SH05 --asset F-SH05
      --model nano-banana-pro --job-id 3f9a1c22-77b0 --cost 2
      --prompt-file my-film/prompts/SH05.txt --ref refs/mara_face_A.png
"""


def safe_part(s: str) -> str:
    """File-name-safe version of an ID or model name (keeps letters, digits, dot, dash, underscore)."""
    s = re.sub(r"[^\w.\-]", "_", str(s).strip())
    return s.strip("._") or "x"


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def as_number(v):
    if v in (None, ""):
        return ""
    try:
        f = float(v)
        return int(f) if f.is_integer() else f
    except (TypeError, ValueError):
        return str(v)


def md_cell(s) -> str:
    return str(s).replace("|", "/").replace("\n", " ")


def fetch(job: dict, tmp: Path):
    """Copy the local source or download the URL into tmp. Returns the source suffix."""
    if job.get("src"):
        src = Path(job["src"])
        if not src.is_file():
            raise FileNotFoundError(f"source file not found: {src}")
        shutil.copyfile(src, tmp)
        return src.suffix
    url = job["url"]
    with urllib.request.urlopen(url) as r, open(tmp, "wb") as f:
        shutil.copyfileobj(r, f)
    return Path(url.split("?")[0].split("#")[0]).suffix


def save_one(root: Path, job: dict, dry_run: bool) -> str:
    for key in ("model", "shot"):
        if not job.get(key):
            raise ValueError(f"missing '{key}'")
    if not (job.get("src") or job.get("url")):
        raise ValueError("give 'src' (a downloaded file) or 'url'")
    if not (job.get("asset") or job.get("take")):
        raise ValueError("give 'asset' (e.g. F-SH05) or 'take' (a clip take number; asset = <SHOT>-take<N>)")
    shot = safe_part(job["shot"])
    asset = safe_part(job.get("asset") or f"{shot}-take{int(job['take'])}")
    model = safe_part(job["model"])

    src_name = job.get("src") or job["url"].split("?")[0]
    ext = (job.get("ext") or Path(src_name).suffix or ".png").lower()
    if not ext.startswith("."):
        ext = "." + ext
    dest = job.get("dest") or ("clips" if ext in VIDEO_EXT else "gens")
    mode = job.get("mode") or ("video" if ext in VIDEO_EXT else "audio" if ext in AUDIO_EXT else "image")

    prompt = job.get("prompt", "")
    if job.get("prompt_file"):
        prompt = Path(job["prompt_file"]).read_text(encoding="utf-8").strip()
    refs = job.get("refs") or job.get("ref") or []
    if isinstance(refs, str):
        refs = [r.strip() for r in refs.split(";") if r.strip()]
    refs = [str(r) for r in refs]

    folder = root / dest / shot
    tmp = folder / f".incoming_{os.getpid()}.part"
    if dry_run:
        job8 = safe_part(job.get("job_id", ""))[:8] or "<sha8>"
        return f"would save {dest}/{shot}/{asset}__{model}__{job8}{ext}"
    folder.mkdir(parents=True, exist_ok=True)
    try:
        fetch(job, tmp)
        digest = sha256(tmp)
        job_id = str(job.get("job_id", "")).strip()
        job8 = safe_part(job_id)[:8] if job_id else digest[:8]
        target = folder / f"{asset}__{model}__{job8}{ext}"
        rel = target.relative_to(root).as_posix()
        if target.exists():
            if sha256(target) == digest:
                return f"already saved (same content, not logged again): {rel}"
            raise FileExistsError(f"{rel} exists with different content; check the job ID, nothing written")
        os.replace(tmp, target)
    finally:
        if tmp.exists():
            tmp.unlink()

    now = job.get("time") or datetime.now().isoformat(timespec="seconds")
    cost = as_number(job.get("cost", job.get("credits", "")))
    rec = {"file": rel, "model": str(job["model"]), "reported": str(job.get("reported", "")),
           "job_id": job_id, "time": str(now), "cost": cost, "prompt": prompt, "refs": refs,
           "note": str(job.get("note", "")), "id": asset, "shot": shot, "mode": mode,
           "res": str(job.get("res", "")), "dur_s": as_number(job.get("dur_s", "")), "sha256": digest,
           "result": "", "used": False}
    if not job_id:
        rec["note"] = (rec["note"] + " " if rec["note"] else "") + "(no job ID given; JOB8 in the name is the SHA-256 prefix)"

    lines = [f"Model requested: {rec['model']}", f"Model reported by the job: {rec['reported'] or '(not given)'}",
             f"Job ID: {job_id or '(not given)'}", f"Cost: {cost}", f"Asset: {asset}", f"Shot: {shot}",
             f"Mode: {mode}", f"Saved: {now}", f"SHA-256: {digest}", "References:"]
    lines += [f"  - {r}" for r in refs] or ["  (none)"]
    if rec["note"]:
        lines.append(f"Note: {rec['note']}")
    lines += ["Prompt:", prompt or "(none given)"]
    target.with_suffix(".txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    log = root / "gens" / "log.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    md = root / "gens" / "LOG.md"
    if not md.exists() or md.stat().st_size == 0:
        md.write_text(LOG_MD_HEADER, encoding="utf-8")
    with open(md, "a", encoding="utf-8") as f:
        f.write(f"| {md_cell(now)} | {shot} | {asset} | {md_cell(rec['model'])} | {job8} | {cost} | `{rel}` | "
                f"{md_cell(rec['note'])} |\n")
    return f"saved {rel}"


def main():
    ap = argparse.ArgumentParser(
        description="Save generated files as <ASSET>__<MODEL>__<JOB8>.<ext> with a sidecar .txt, "
                    "a gens/log.jsonl line and a gens/LOG.md row.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=EPILOG)
    ap.add_argument("--root", default=".", help="project root (default: cwd)")
    ap.add_argument("--jobs", help="JSON list of jobs (batch mode); the single-file options are then ignored")
    ap.add_argument("--src", help="downloaded file to save (it is copied, never moved or edited)")
    ap.add_argument("--url", help="download from this URL instead of --src (the URL is not recorded)")
    ap.add_argument("--shot", help="shot ID, the folder under gens/ or clips/ (e.g. SH05, or MARA-1 for an anchor)")
    ap.add_argument("--asset", help="asset ID, the first part of the name (e.g. F-SH05)")
    ap.add_argument("--take", type=int, help="clip take number; sets the asset to <SHOT>-take<N> if --asset is not given")
    ap.add_argument("--model", help="model you requested (e.g. seedance-2.5)")
    ap.add_argument("--reported", default="", help="model the job reports, if different or worth recording")
    ap.add_argument("--job-id", default="", help="platform job ID (if missing, JOB8 is the file's SHA-256 prefix)")
    ap.add_argument("--cost", default="", help="credits or money the job cost")
    ap.add_argument("--prompt", default="", help="the exact prompt, or a pointer such as prompts_act1.md#v3")
    ap.add_argument("--prompt-file", help="read the exact prompt from this text file")
    ap.add_argument("--ref", action="append", default=[], help="reference file or ID that was uploaded (repeat)")
    ap.add_argument("--note", default="", help="free text for the log")
    ap.add_argument("--mode", help="image | i2v | t2v | audio ... (default: from the file type)")
    ap.add_argument("--res", default="", help="resolution as generated, e.g. 720p or 2k")
    ap.add_argument("--dur-s", default="", help="clip length requested, in seconds")
    ap.add_argument("--dest", help="top folder: gens or clips (default: clips for videos, gens otherwise)")
    ap.add_argument("--ext", help="file extension if the source has none (e.g. .png)")
    ap.add_argument("--time", help="when the job ran (ISO time; default: now)")
    ap.add_argument("--dry-run", action="store_true", help="print the target names only")
    a = ap.parse_args()

    root = Path(a.root).resolve()
    if a.jobs:
        jobs = json.loads(Path(a.jobs).read_text(encoding="utf-8"))
        if isinstance(jobs, dict):
            jobs = [jobs]
    else:
        jobs = [{"src": a.src, "url": a.url, "shot": a.shot, "asset": a.asset, "take": a.take, "model": a.model,
                 "reported": a.reported, "job_id": a.job_id, "cost": a.cost, "prompt": a.prompt,
                 "prompt_file": a.prompt_file, "refs": a.ref, "note": a.note, "mode": a.mode, "res": a.res,
                 "dur_s": a.dur_s, "dest": a.dest, "ext": a.ext, "time": a.time}]
        jobs = [{k: v for k, v in jobs[0].items() if v not in (None, "", [])}]
    failed = 0
    for n, job in enumerate(jobs, 1):
        try:
            print(save_one(root, job, a.dry_run))
        except (OSError, ValueError, KeyError) as e:
            failed += 1
            print(f"job {n}: ERROR {e}", file=sys.stderr)
    if failed:
        sys.exit(f"{failed} of {len(jobs)} jobs failed")


if __name__ == "__main__":
    main()
