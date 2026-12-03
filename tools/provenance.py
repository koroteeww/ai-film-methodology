#!/usr/bin/env python3
"""Rebuild the AI provenance table: which model, job, prompt and references made every approved asset.

How it traces: approved files are usually copies of a generated file (renamed, moved to a frames folder).
This script hashes every file listed in the generation log and every approved file, and matches them by
content, so renaming does not break the trace.

Inputs (all paths relative to --root):
  --log        append-only JSONL generation log, one line per generated file. Fields:
                 file (required), model (required), reported (model the job reports), job_id, time,
                 cost (or credits), prompt (or prompt_file), refs (list; or inputs), note
  --approved   glob for approved files, e.g. "frames/*/*_APPROVED.*"
  --queue      optional review board queue (tools/review_server.py); fills in prompt and refs
               for results whose log line has no prompt
  --names      optional JSON {"model_id": "Display name"}
Outputs (in --out-dir): PROVENANCE.csv (full prompts) and PROVENANCE.md (readable summary table).
Read-only on everything except the two output files. Standard library only.
"""
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path


def digest(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_log(root: Path, log_path: Path) -> dict:
    """content hash -> log record (only records whose file still exists)."""
    by_hash, missing, bad = {}, 0, 0
    with open(log_path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
                p = root / rec["file"]
                rec["model"] = str(rec["model"])
            except (ValueError, KeyError, TypeError):
                bad += 1
                print(f"warning: log line {n} is not valid (needs at least 'file' and 'model')", file=sys.stderr)
                continue
            if p.is_file():
                by_hash[digest(p)] = rec
            else:
                missing += 1
    if missing:
        print(f"note: {missing} logged files no longer exist (skipped)", file=sys.stderr)
    return by_hash


def read_queue(root: Path, queue_path) -> dict:
    """result file name -> (prompt, refs) from the review board queue."""
    if not queue_path:
        return {}
    if not (root / queue_path).is_file():
        sys.exit(f"queue not found: {queue_path}")
    q = json.loads((root / queue_path).read_text(encoding="utf-8"))
    board = {}
    for it in q.get("items", []):
        refs = [r.get("path", "") for r in it.get("refs", [])]
        for r in it.get("results", []) + it.get("previous", []):
            board[Path(r["path"]).name] = (it.get("prompt", ""), refs)
    return board


def main():
    ap = argparse.ArgumentParser(
        description="Trace approved assets back to their generation log lines and write a provenance table.",
        epilog='Example: python tools/provenance.py --root tools/examples/provenance '
               '--log gens/log.jsonl --approved "frames/*/*_APPROVED.*" --out-dir out')
    ap.add_argument("--root", default=".", help="project root; other paths are relative to it (default: cwd)")
    ap.add_argument("--log", default="gens/log.jsonl", help="JSONL generation log (default: gens/log.jsonl)")
    ap.add_argument("--approved", default="frames/*/*_APPROVED.*",
                    help='glob for approved files (default: "frames/*/*_APPROVED.*")')
    ap.add_argument("--shot-from", choices=["parent", "prefix"], default="parent",
                    help="shot ID = parent folder name, or the file name before the first underscore (default: parent)")
    ap.add_argument("--queue", help="optional review board queue JSON, to fill in missing prompts")
    ap.add_argument("--names", help="optional JSON file mapping model IDs to display names")
    ap.add_argument("--out-dir", default="provenance", help="output folder, relative to --root (default: provenance)")
    a = ap.parse_args()

    root = Path(a.root).resolve()
    log_path = root / a.log
    if not log_path.is_file():
        sys.exit(f"log not found: {a.log}")
    names = json.loads((root / a.names).read_text(encoding="utf-8")) if a.names else {}
    by_hash = read_log(root, log_path)
    board = read_queue(root, a.queue)

    rows = []
    for img in sorted(root.glob(a.approved)):
        if not img.is_file():
            continue
        shot = img.parent.name if a.shot_from == "parent" else img.name.split("_")[0]
        row = dict(shot=shot, approved_file=img.relative_to(root).as_posix(), source="", model="", reported="", job="",
                   date="", cost="", refs="", prompt="")
        rec = by_hash.get(digest(img))
        if rec:
            # field aliases: inputs = refs, credits = cost, prompt_file when the prompt lives in a file
            prompt = rec.get("prompt") or rec.get("prompt_file", "")
            refs = rec.get("refs", rec.get("inputs", []))
            if not prompt and Path(rec["file"]).name in board:
                prompt, refs = board[Path(rec["file"]).name]
            row.update(source=rec["file"], model=names.get(rec["model"], rec["model"]),
                       reported=rec.get("reported", ""), job=rec.get("job_id", ""),
                       date=rec.get("time", ""), cost=rec.get("cost", rec.get("credits", "")), refs="; ".join(refs),
                       prompt=prompt or rec.get("note", ""))
        rows.append(row)

    out = root / a.out_dir
    out.mkdir(parents=True, exist_ok=True)
    cols = ["shot", "approved_file", "source", "model", "reported", "job", "date", "cost", "refs", "prompt"]
    with open(out / "PROVENANCE.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    traced = [r for r in rows if r["model"]]
    untraced = [r["approved_file"] for r in rows if not r["model"]]
    md = ["# AI provenance of approved assets", "",
          f"Built by `tools/provenance.py`. {len(rows)} approved files, {len(traced)} traced to a generation log line. "
          "Full prompts and references are in PROVENANCE.csv.", "",
          "| Shot | Model | Job | Date | Approved file |", "|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['shot']} | {r['model'] or '(not traced)'} | {r['job']} | {r['date'][:16]} | `{r['approved_file']}` |")
    if untraced:
        md += ["", "**Not traced to the log** (check where these came from before you submit):", ""]
        md += [f"- `{u}`" for u in untraced]
    (out / "PROVENANCE.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"{len(rows)} approved files, {len(traced)} traced, {len(untraced)} untraced")
    for u in untraced:
        print("  untraced:", u)
    print("wrote", (out / "PROVENANCE.csv").relative_to(root).as_posix(), "and",
          (out / "PROVENANCE.md").relative_to(root).as_posix())


if __name__ == "__main__":
    main()
