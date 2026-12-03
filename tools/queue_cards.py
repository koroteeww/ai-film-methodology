#!/usr/bin/env python3
"""Write cards into the review board queue (review/queue.json, the format tools/review_server.py serves).

Subcommands:
  add-images  one image card per row of a CSV (first frames, face anchors, set plates)
  add-videos  one video card per shot of a motion-spec JSON (first frame + references + motion prompt)
  result      attach a generated file to a card as a new take and hand the card back to the human
  keep        close cards whose recorded decision is keep:<N>: copy that take to its approved path,
              set "approved" and state "done", add a row to gens/LOG.md

Safety rules (the board is the approval gate, so this script never decides for the human):
  - new cards get state "human" and an empty decision; nothing here marks a card "generate" or "keep";
  - re-running add-* never touches a card that has results, is done, or is approved to generate
    (decision "generate"), and skips existing IDs unless --update;
  - with --update it keeps the human's prompt edits (prompt != prompt_agent) and reference changes
    (refs != refs_agent), and answers a "revise" decision by resetting the card to state "human";
  - every reference path must exist under --root (unless --allow-missing);
  - "result" attaches takes only to cards whose decision is "generate" (--force for a run the human delegated);
  - every write keeps a timestamped backup in <queue dir>/backup/ and is written via a .part file.
The board page autosaves what it loaded: ask the human to reload the board after this script writes.

CSV for add-images (header row; only id, model and prompt are required):
  id,round,title,model,prompt,refs,note,est_cost,aspect,resolution,takes,cand_group
  refs = "path|label|role; path|label|role" (label and role optional)

Motion spec for add-videos (JSON): either a list of shots or {"defaults": {...}, "shots": [...]}.
  shot:     {"shot": "SH05", "title": "...", "first_frame": "frames/SH05/SH05_frame_APPROVED.png",
             "refs": [{"path": "refs/mara_face_A.png", "label": "Mara face", "role": "face only"}],
             "prompt": "...", "gen_s": 15, "edit_s": 14, "note": "...", "id": "V-SH05" (optional)}
  defaults: model, round, resolution, aspect, audio, price_per_second (all also settable on the command line)
Standard library only.
"""
import argparse
import copy
import csv
import json
import os
import re
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

EMPTY_QUEUE = {"title": "Review board", "budget": {"unit": "credits", "spent": 0, "total": 0},
               "candidates": {}, "items": []}
VIDEO_EXT = {".mp4", ".mov", ".webm", ".mkv"}
AUDIO_EXT = {".wav", ".mp3", ".m4a", ".flac", ".ogg"}


# ---------- queue file ----------

def load_queue(path: Path) -> dict:
    if not path.is_file():
        return copy.deepcopy(EMPTY_QUEUE)
    q = json.loads(path.read_text(encoding="utf-8"))
    q.setdefault("items", [])
    q.setdefault("candidates", {})
    return q


def save_queue(path: Path, q: dict):
    q["updated"] = time.strftime("%Y-%m-%d %H:%M:%S")
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file():
        backup = path.parent / "backup"
        backup.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, backup / f"{path.stem}_{time.strftime('%Y%m%d_%H%M%S')}_cards.json")
    tmp = path.with_name(path.name + ".part")
    tmp.write_text(json.dumps(q, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def num(v, default=0.0):
    try:
        f = float(v)
        return int(f) if f.is_integer() else f
    except (TypeError, ValueError):
        return default


def check_refs(root: Path, card: dict, allow_missing: bool) -> list:
    return [] if allow_missing else [r["path"] for r in card.get("refs", []) if not (root / r["path"]).is_file()]


def upsert(q: dict, card: dict, update: bool) -> str:
    """Add a new card, or refresh an existing one only while the human has not committed to it."""
    card.setdefault("state", "human")
    card.update(decision="", edits="", results=[], previous=[], approved="")
    card["prompt_agent"] = card.get("prompt", "")
    card["refs_agent"] = copy.deepcopy(card.get("refs", []))
    old = next((i for i in q["items"] if i.get("id") == card["id"]), None)
    if old is None:
        q["items"].append(card)
        return "added"
    if old.get("results") or old.get("previous") or old.get("state") == "done" or old.get("approved"):
        return "kept (has results or is done)"
    if old.get("decision") in ("generate", "drop"):
        return f"kept (human decided '{old['decision']}'; change it on the board first)"
    if not update:
        return "kept (id exists; use --update to refresh it)"
    new = copy.deepcopy(card)
    if "prompt_agent" in old and old.get("prompt") != old.get("prompt_agent"):
        new["prompt"] = old["prompt"]                      # the human edited the prompt on the board
    if "refs_agent" in old and old.get("refs") != old.get("refs_agent"):
        new["refs"] = old["refs"]                          # the human removed or added references
    new["edits"] = old.get("edits", "")
    kept = [w for w, c in (("prompt", new["prompt"] != card["prompt"]), ("refs", new["refs"] != card["refs"])) if c]
    new["state"] = "human" if old.get("decision") == "revise" or old.get("state") != "queue" else old["state"]
    old.clear()
    old.update(new)
    return "updated" + (f" (kept the human's own {' and '.join(kept)})" if kept else "")


def find_input(root: Path, name: str) -> Path:
    """Input files (CSV, spec): as given (relative to cwd), else relative to --root."""
    p = Path(name)
    if p.is_file() or p.is_absolute():
        return p
    if (root / p).is_file():
        return root / p
    sys.exit(f"input not found (tried {p.as_posix()} and --root/{p.as_posix()}): {name}")


def parse_refs(cell: str) -> list:
    refs = []
    for part in (cell or "").split(";"):
        if not part.strip():
            continue
        bits = [b.strip() for b in part.split("|")]
        path = bits[0].replace("\\", "/")
        refs.append({"path": path, "label": bits[1] if len(bits) > 1 and bits[1] else Path(path).name,
                     "role": bits[2] if len(bits) > 2 and bits[2] else "reference"})
    return refs


# ---------- subcommands ----------

def cmd_add_images(a, root, q):
    prices = dict(p.split("=", 1) for p in a.price)
    with open(find_input(root, a.csv), encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if (r.get("id") or "").strip()]
    cards, problems = [], []
    for r in rows:
        if not (r.get("model") and r.get("prompt")):
            problems.append(f"{r['id']}: needs model and prompt")
            continue
        settings = {"aspect": r.get("aspect") or a.aspect}
        if r.get("resolution") or a.resolution:
            settings["resolution"] = r.get("resolution") or a.resolution
        settings["takes"] = int(num(r.get("takes"), 1) or 1)
        card = {"id": r["id"].strip(), "round": r.get("round") or a.round, "title": r.get("title") or r["id"],
                "kind": "image", "model": r["model"].strip(), "settings": settings,
                "est_cost": num(r.get("est_cost") or prices.get(r["model"].strip()), None),
                "note": r.get("note", ""), "refs": parse_refs(r.get("refs", "")), "prompt": r["prompt"].strip()}
        if r.get("cand_group") or a.cand_group:
            card["cand_group"] = r.get("cand_group") or a.cand_group
        miss = check_refs(root, card, a.allow_missing)
        if miss:
            problems.append(f"{card['id']}: missing reference files: {', '.join(miss)}")
        cards.append(card)
    return cards, problems


def cmd_add_videos(a, root, q):
    spec = json.loads(find_input(root, a.spec).read_text(encoding="utf-8"))
    d = spec.get("defaults", {}) if isinstance(spec, dict) else {}
    shots = spec["shots"] if isinstance(spec, dict) else spec
    model = a.model or d.get("model") or "seedance-2.5"
    rnd = a.round or d.get("round") or "video round 1"
    pps = num(a.price_per_second if a.price_per_second is not None else d.get("price_per_second"), 0)
    res = a.resolution or d.get("resolution") or "720p"
    aspect = a.aspect or d.get("aspect") or "16:9"
    audio = a.audio if a.audio is not None else bool(d.get("audio", True))
    cards, problems = [], []
    for k, s in enumerate(shots, 1):
        if not (s.get("shot") and s.get("prompt") and s.get("gen_s")):
            problems.append(f"entry {k}: needs shot, prompt and gen_s")
            continue
        gen = num(s["gen_s"])
        refs = []
        if s.get("first_frame"):
            refs.append({"path": s["first_frame"], "label": "approved first frame", "role": "first frame"})
        for r in s.get("refs", []):
            r = {"path": r} if isinstance(r, str) else dict(r)
            ext = Path(r["path"]).suffix.lower()
            r.setdefault("label", Path(r["path"]).name)
            r.setdefault("role", "voice timbre only" if ext in AUDIO_EXT else "reference")
            refs.append(r)
        edit = f" (in film {num(s['edit_s']):g} s)" if s.get("edit_s") else ""
        card = {"id": s.get("id") or f"V-{s['shot']}", "round": rnd,
                "title": f"{k:02d}/{len(shots)} {s['shot']} {s.get('title', '')} - {gen:g} s{edit}".replace("  ", " "),
                "kind": "video", "model": model,
                "settings": {"resolution": res, "aspect": aspect, "duration_s": gen, "audio": audio, "takes": 1},
                "est_cost": num(gen * pps) if pps else None, "refs": refs, "prompt": s["prompt"].strip(),
                "note": s.get("note") or "Check: the first frame, who speaks and what, the action second by second."}
        if a.cand_group:
            card["cand_group"] = a.cand_group
        miss = check_refs(root, card, a.allow_missing)
        if miss:
            problems.append(f"{card['id']}: missing reference files: {', '.join(miss)}")
        cards.append(card)
    return cards, problems


def shot_of(path: str) -> str:
    return Path(path).parent.name


def log_md_row(root: Path, text_cells: list):
    md = root / "gens" / "LOG.md"
    md.parent.mkdir(parents=True, exist_ok=True)
    if not md.exists() or md.stat().st_size == 0:
        md.write_text("# Generation log\n\n| time | shot | asset | model | job | cost | file | note |\n"
                      "|---|---|---|---|---|---|---|---|\n", encoding="utf-8")
    with open(md, "a", encoding="utf-8") as f:
        f.write("| " + " | ".join(str(c).replace("|", "/") for c in text_cells) + " |\n")


def cmd_result(a, root, q):
    it = next((i for i in q["items"] if i.get("id") == a.card), None)
    if it is None:
        sys.exit(f"no card with id {a.card}")
    f = Path(a.file)
    if f.is_absolute():
        f = f.resolve().relative_to(root)
    rel = f.as_posix()
    if not (root / rel).is_file():
        sys.exit(f"file not found under --root: {rel}")
    if it.get("decision") != "generate" and not a.force:
        sys.exit(f"{a.card}: decision is '{it.get('decision', '')}', not 'generate'; results belong to approved cards "
                 "(use --force only for a run the human delegated in chat)")
    if any(r.get("path") == rel for r in it.get("results", [])):
        sys.exit(f"{rel} is already a result of {a.card}")
    info = a.info
    if not info and (root / a.log).is_file():
        with open(root / a.log, encoding="utf-8") as f:
            for line in f:
                try:
                    rec = json.loads(line)
                except ValueError:
                    continue
                if str(rec.get("file", "")).replace("\\", "/") == rel:
                    info = ", ".join(str(x) for x in (rec.get("model"), rec.get("res"),
                                                      f"{rec.get('cost')} {q.get('budget', {}).get('unit', 'credits')}"
                                                      if rec.get("cost") not in (None, "") else "",
                                                      f"job {str(rec.get('job_id', ''))[:8]}" if rec.get("job_id") else "")
                                     if x)
    it.setdefault("results", []).append({"path": rel, "info": info or ""})
    it["state"], it["decision"] = "human", ""
    if a.note:
        it["note"] = (it.get("note", "") + " | Agent check: " + a.note).strip(" |")
    print(f"{a.card}: take {len(it['results'])} attached; waiting for the human's verdict")


def cmd_keep(a, root, q):
    targets = [i for i in q["items"] if re.fullmatch(r"keep:[0-9]+", str(i.get("decision", "")))
               and i.get("state") != "done" and (a.all or i.get("id") in a.card)]
    if a.card:
        for cid in a.card:
            it = next((i for i in q["items"] if i.get("id") == cid), None)
            if it is None:
                sys.exit(f"no card with id {cid}")
            if it not in targets:
                sys.exit(f"{cid}: no recorded keep:<N> decision (decision is '{it.get('decision', '')}', "
                         f"state '{it.get('state', '')}'); the human decides on the board")
    if not targets:
        print("no open cards with a keep:<N> decision")
        return None
    closed = 0
    for it in targets:
        n = int(it["decision"].split(":")[1])
        results = it.get("results", [])
        if n >= len(results):
            print(f"{it['id']}: keep:{n} but the card has {len(results)} results; skipped", file=sys.stderr)
            continue
        src = root / results[n]["path"]
        if not src.is_file():
            print(f"{it['id']}: kept file missing: {results[n]['path']}; skipped", file=sys.stderr)
            continue
        if a.approved_path and len(targets) > 1:
            sys.exit("--approved-path works with one card only")
        if a.approved_path:
            dst_rel = a.approved_path
        else:
            shot = shot_of(results[n]["path"])
            kind = "clip" if (it.get("kind") == "video" or src.suffix.lower() in VIDEO_EXT) else "frame"
            dst_rel = f"{a.frames}/{shot}/{shot}_{kind}_APPROVED{src.suffix.lower()}"
        dst = root / dst_rel
        if dst.exists() and not a.replace:
            print(f"{it['id']}: {dst_rel} already exists (an earlier approval); use --replace or --approved-path",
                  file=sys.stderr)
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_name(dst.name + ".part")
        shutil.copy2(src, tmp)
        os.replace(tmp, dst)
        it["approved"], it["state"] = Path(dst_rel).as_posix(), "done"
        stem = src.stem.split("__")
        log_md_row(root, [datetime.now().isoformat(timespec="seconds"), shot_of(results[n]["path"]),
                          stem[0], stem[1] if len(stem) > 2 else it.get("model", ""),
                          stem[2] if len(stem) > 2 else "", "", f"`{Path(dst_rel).as_posix()}`",
                          f"APPROVED on the board: card {it['id']}, take {n + 1} of {len(results)}"])
        print(f"{it['id']}: take {n + 1} -> {Path(dst_rel).as_posix()}")
        closed += 1
    return closed


def main():
    ap = argparse.ArgumentParser(
        description="Add draft cards to the review board queue, attach results, and close kept takes.",
        formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__.split("Subcommands:")[1])
    ap.add_argument("--root", default=".", help="project root; other paths are relative to it (default: cwd)")
    ap.add_argument("--queue", default="review/queue.json", help="queue file (default: review/queue.json)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add_common(p):
        p.add_argument("--update", action="store_true", help="refresh existing cards the human has not committed to")
        p.add_argument("--allow-missing", action="store_true", help="accept reference paths that do not exist yet")
        p.add_argument("--cand-group", help="candidates group shown on every card (see the queue format)")
        p.add_argument("--dry-run", action="store_true", help="show what would change, write nothing")

    p = sub.add_parser("add-images", help="image cards from a CSV")
    p.add_argument("csv", help="CSV with id, model, prompt (+ round, title, refs, note, est_cost, ...); "
                               "path as given, else relative to --root")
    p.add_argument("--round", default="images round 1", help="round name for rows without one")
    p.add_argument("--aspect", default="16:9", help="aspect for rows without one (default: 16:9)")
    p.add_argument("--resolution", default="", help="resolution for rows without one (e.g. 2k)")
    p.add_argument("--price", action="append", default=[], metavar="MODEL=COST",
                   help="estimated cost per image for rows without est_cost (repeat per model)")
    add_common(p)

    p = sub.add_parser("add-videos", help="video cards from a motion-spec JSON")
    p.add_argument("spec", help="motion-spec JSON (see the format above); path as given, else relative to --root")
    p.add_argument("--model", help="video model ID (default: spec defaults, else seedance-2.5)")
    p.add_argument("--round", help="round name (default: spec defaults, else 'video round 1')")
    p.add_argument("--resolution", help="default 720p")
    p.add_argument("--aspect", help="default 16:9")
    p.add_argument("--audio", type=lambda s: s.lower() in ("1", "true", "yes", "on"), help="true/false (default true)")
    p.add_argument("--price-per-second", type=float, help="credits per generated second, for est_cost")
    p.add_argument("--one-at-a-time", action="store_true",
                   help="only the first open card waits for the human; later new cards are 'queue' "
                        "(re-run after each verdict to move the next one up)")
    add_common(p)

    p = sub.add_parser("result", help="attach a generated file to a card as a new take")
    p.add_argument("--card", required=True, help="card id")
    p.add_argument("--file", required=True, help="generated file, relative to --root")
    p.add_argument("--info", default="", help="caption (default: model, resolution, cost, job from the log)")
    p.add_argument("--note", default="", help="what the agent's own check found (appended to the card note)")
    p.add_argument("--log", default="gens/log.jsonl", help="generation log for the default caption")
    p.add_argument("--force", action="store_true", help="attach even if the card's decision is not 'generate'")

    p = sub.add_parser("keep", help="close cards with a recorded keep:<N> decision")
    p.add_argument("--card", action="append", default=[], help="card id (repeat); or use --all")
    p.add_argument("--all", action="store_true", help="every open card with a keep:<N> decision")
    p.add_argument("--frames", default="frames", help="approved-files folder (default: frames)")
    p.add_argument("--approved-path", help="explicit approved path for a single card "
                                            "(e.g. frames/MARA-1/MARA-1_APPROVED.png for a face anchor)")
    p.add_argument("--replace", action="store_true", help="overwrite an existing approved file")
    p.add_argument("--dry-run", action="store_true", help="show what would change, write nothing")
    a = ap.parse_args()

    root = Path(a.root).resolve()
    qpath = (root / a.queue).resolve()
    if root not in qpath.parents:
        sys.exit("--queue must be inside --root")
    q = load_queue(qpath)

    if a.cmd in ("add-images", "add-videos"):
        cards, problems = (cmd_add_images if a.cmd == "add-images" else cmd_add_videos)(a, root, q)
        if problems:
            print("\n".join("problem: " + p for p in problems), file=sys.stderr)
            sys.exit("nothing written; fix the problems above (or use --allow-missing for missing files)")
        for c in cards:
            print(f"{c['id']}: {upsert(q, c, a.update)}")
        if a.cmd == "add-videos" and a.one_at_a_time:
            ids = {c["id"] for c in cards}
            first = True
            for it in q["items"]:
                if it.get("id") not in ids or it.get("state") == "done":
                    continue
                if it.get("decision") or it.get("results"):
                    first = False
                    continue
                it["state"] = "human" if first else "queue"
                first = False
        est = sum(num(c.get("est_cost"), 0) or 0 for c in cards)
        print(f"{len(cards)} cards, estimated {est:g} {q.get('budget', {}).get('unit', 'credits')} for one take each")
    elif a.cmd == "result":
        cmd_result(a, root, q)
    else:
        if a.dry_run:
            open_keep = [i["id"] for i in q["items"] if re.fullmatch(r"keep:[0-9]+", str(i.get("decision", "")))
                         and i.get("state") != "done"]
            print("would close:", ", ".join(open_keep) or "(none)")
            return
        closed = cmd_keep(a, root, q)
        if closed is None:
            return
        if closed == 0:
            sys.exit("nothing closed; queue not written")

    if getattr(a, "dry_run", False):
        print("dry run: nothing written")
        return
    save_queue(qpath, q)
    print(f"wrote {qpath.relative_to(root).as_posix()}; ask the human to reload the board")


if __name__ == "__main__":
    main()
